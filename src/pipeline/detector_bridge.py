"""
detector_bridge.py — Cầu nối 3 tầng Detector -> AlertFactory -> AlertDeduplicator (Task K11–K13).

Kết hợp 5 detector đã kiểm thử trên main:
  - Tầng 1 (Rule): `Rule_FATAL` (PB-001), `Rule_NewTemplate` (PB-003), `Rule_RareTemplate` (PB-003)
  - Tầng 2 (Baseline): `Baseline_ZScore` (PB-002)
  - Tầng 3 (ML): `Isolation_Forest` (`IF_TEMPLATE_DRIFT` / `IF_MULTIVARIATE`, PB-004)
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import logging
import os
import threading
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np
import pandas as pd
import yaml

from src.alert.alert_factory import AlertFactory, AlertRecord, validate_alert
from src.alert.dedup import AlertDeduplicator, DedupStats
from src.alert.evidence import validate_evidence
from src.evaluation.runner import (
    RuleFatalDetector,
    RuleNewTemplateDetector,
    RuleRareTemplateDetector,
    _DetectionConfigLoader,
)
from src.pipeline.model_bundle import (
    _MAX_EXACT_COUNT_DEC,
    _RULE_DEFAULTS,
    DEFAULT_DETECTION_CONFIG,
    MAX_EXACT_COUNT,
    BGLModelBundle,
    _decimal_is_exact_int,
    _is_disallowed_dtype,
    _parse_exact_decimal,
    _read_detection_config,
    _require_int,
    _rule_threshold,
    _validate_feature_col_name,
    _validate_rule_thresholds,
    resolve_config_path,
    validate_epoch_series,
)

DETECTOR_NAMES: tuple[str, ...] = (
    "Rule_FATAL",
    "Rule_NewTemplate",
    "Rule_RareTemplate",
    "Baseline_ZScore",
    "Isolation_Forest",
)
TEMPLATE_DRIFT_FEATURES = frozenset({"f_n_new_tpl_lines", "f_n_rare_tpl_lines"})


def _is_template_feature_name(name: str) -> bool:
    return name.startswith("f_tpl_") or name in TEMPLATE_DRIFT_FEATURES


def classify_if_alert_type(detail: Optional[Mapping[str, Any]]) -> str:
    """Phân loại IF_TEMPLATE_DRIFT vs IF_MULTIVARIATE theo đặc trưng lệch nhất (docs/architecture.md)."""
    if not detail:
        return "IF_MULTIVARIATE"
    top_items = detail.get("top_features") or ()
    if top_items:
        first_item = top_items[0]
        feat_name = str(first_item.get("name", "")) if isinstance(first_item, Mapping) else ""
        return "IF_TEMPLATE_DRIFT" if _is_template_feature_name(feat_name) else "IF_MULTIVARIATE"
    const_breaks = detail.get("constant_break_features") or ()
    if any(
        isinstance(item, Mapping) and _is_template_feature_name(str(item.get("name", "")))
        for item in const_breaks
    ):
        return "IF_TEMPLATE_DRIFT"
    return "IF_MULTIVARIATE"


def _resolve_zscore_alert_type(feature_col: str) -> str:
    """Ánh xạ zscore.feature_col sang alert_type chuẩn (K12 chỉ hỗ trợ f_n_logs -> ZSCORE_LOG_VOLUME)."""
    if feature_col == "f_n_logs":
        return "ZSCORE_LOG_VOLUME"
    raise ValueError(
        f"zscore.feature_col '{feature_col}' chưa được hỗ trợ trong DetectorAlertPipeline "
        "(chỉ hỗ trợ 'f_n_logs' -> 'ZSCORE_LOG_VOLUME'; ZSCORE_SEVERITY_SPIKE trên tổng FATAL+ERROR "
        "theo docs/alert_schema.md:51 & PB-002 nằm ngoài phạm vi 1 cột của ZScoreBaselineDetector)."
    )


def _validate_numeric_column(series: pd.Series, col_name: str) -> np.ndarray:
    """Chặn kiểu bool/datetime/timedelta/complex/NaN/Inf (kể cả trong category hỗn hợp)."""
    if _is_disallowed_dtype(series):
        raise ValueError(f"Cột '{col_name}' phải là kiểu số hữu hạn (không nhận bool/datetime/timedelta/complex).")
    if isinstance(series.dtype, pd.CategoricalDtype) and _is_disallowed_dtype(series.cat.categories):
        raise ValueError(f"Cột '{col_name}' chứa category không phải số (bool/datetime/timedelta/complex).")
    if not pd.api.types.is_numeric_dtype(series) and any(
        isinstance(v, (bool, np.bool_, complex, np.complexfloating)) for v in series
    ):
        raise ValueError(f"Cột '{col_name}' không được chứa giá trị boolean hoặc số phức.")
    numeric = pd.to_numeric(series, errors="coerce")
    if _is_disallowed_dtype(numeric):
        raise ValueError(f"Cột '{col_name}' phải là kiểu số thực hữu hạn (không nhận bool/datetime/timedelta/complex).")
    vals = numeric.to_numpy(dtype=float)
    if not np.isfinite(vals).all():
        raise ValueError(f"Cột '{col_name}' chứa giá trị NaN/Inf hoặc không phải số.")
    return vals


def _validate_count_column(series: pd.Series, col_name: str) -> np.ndarray:
    """Xác thực cột đếm f_* là số nguyên không âm <= MAX_EXACT_COUNT (không làm tròn float64)."""
    if _is_disallowed_dtype(series):
        raise ValueError(f"Cột '{col_name}' phải là số nguyên không âm (không nhận bool/datetime/timedelta/complex).")
    if isinstance(series.dtype, pd.CategoricalDtype) and _is_disallowed_dtype(series.cat.categories):
        raise ValueError(f"Cột '{col_name}' chứa category không phải số nguyên không âm.")
    if len(series) == 0:
        return np.array([], dtype=np.int64)

    if isinstance(series.dtype, np.dtype) and series.dtype.kind in ("i", "u"):
        if (series < 0).any() or (series > MAX_EXACT_COUNT).any():
            raise ValueError(f"Cột '{col_name}' phải nằm trong khoảng [0, {MAX_EXACT_COUNT}].")
        return series.to_numpy(dtype=np.int64)

    if pd.api.types.is_integer_dtype(series):
        if series.isna().any() or (series < 0).any() or (series > MAX_EXACT_COUNT).any():
            raise ValueError(f"Cột '{col_name}' phải là số nguyên không thiếu trong [0, {MAX_EXACT_COUNT}].")
        return series.to_numpy(dtype=np.int64)

    if isinstance(series.dtype, np.dtype) and series.dtype.kind == "f":
        vals = series.to_numpy(dtype=np.float64)
        if not np.isfinite(vals).all() or (vals < 0).any() or (vals > MAX_EXACT_COUNT).any():
            raise ValueError(f"Cột '{col_name}' phải hữu hạn trong khoảng [0, {MAX_EXACT_COUNT}].")
        if (vals != np.floor(vals)).any():
            raise ValueError(f"Cột '{col_name}' phải là số nguyên không âm (không nhận phần thập phân).")
        return vals.astype(np.int64)

    out: List[int] = []
    for v in series.tolist():
        d = _parse_exact_decimal(v, col_name)
        if d < 0 or d > _MAX_EXACT_COUNT_DEC or not _decimal_is_exact_int(d):
            raise ValueError(f"Cột '{col_name}' phải là số nguyên không âm trong [0, {MAX_EXACT_COUNT}].")
        out.append(int(d))
    return np.array(out, dtype=np.int64)


def _validate_alert_records(records: Sequence[AlertRecord], *, stage: str) -> None:
    for rec in records:
        ok_alert, err_alert = validate_alert(rec)
        if not ok_alert:
            raise ValueError(f"Alert {rec.alert_id} ({stage}) vi phạm Alert Schema: {err_alert}")
        ok_ev, err_ev = validate_evidence(rec.evidence)
        if not ok_ev:
            raise ValueError(f"Alert {rec.alert_id} ({stage}) vi phạm Evidence Schema: {err_ev}")


def _build_adjacent_window_contexts(
    ts_epochs: np.ndarray,
    y_pred: Sequence[int] | np.ndarray,
    win_sec: int,
) -> List[Optional[Dict[str, bool]]]:
    """Tính prev_window_alert / next_window_alert theo mốc thời gian ±win_sec thay vì vị trí dòng."""
    y_arr = np.asarray(y_pred)
    flagged_ts = {int(ts_epochs[int(p)]) for p in np.flatnonzero(y_arr == 1)}
    contexts: List[Optional[Dict[str, bool]]] = [None] * len(y_arr)
    for pos in np.flatnonzero(y_arr == 1):
        idx = int(pos)
        ts = int(ts_epochs[idx])
        contexts[idx] = {
            "prev_window_alert": (ts - win_sec) in flagged_ts,
            "next_window_alert": (ts + win_sec) in flagged_ts,
        }
    return contexts


@dataclass
class DetectionBatchResult:
    """Kết quả phát hiện và gộp cảnh báo cho một lô cửa sổ."""

    raw_alerts: List[AlertRecord]
    deduped_alerts: List[AlertRecord]
    dedup_stats: DedupStats
    counts_by_detector: Dict[str, int]
    flagged_window_epochs: frozenset[int]


class ConfigDriftError(ValueError):
    """Strict inference cannot verify the configuration frozen at fit time."""


@dataclass(frozen=True)
class _ResolvedDetectionConfig:
    fatal_min_count: int
    new_template_min_lines: int
    rare_template_burst_min: int
    dedup_window_minutes: int
    versions: Dict[str, str]


def _resolve_detection_config(
    bundle: BGLModelBundle,
    *,
    detection_config_path: Optional[str | os.PathLike[str]] = None,
    strict_config: bool = False,
) -> _ResolvedDetectionConfig:
    """Resolve one configuration snapshot before parsing input or constructing detectors."""
    if type(strict_config) is not bool:
        raise ValueError("strict_config must be a bool")
    resolved_det_cfg = resolve_config_path(detection_config_path, DEFAULT_DETECTION_CONFIG)
    config_bytes, fingerprint = _read_detection_config(resolved_det_cfg)
    bundle_rule = getattr(bundle, "rule_thresholds", None)
    bundle_dedup = getattr(bundle, "dedup_window_minutes", None)
    bundle_win_sec = getattr(bundle, "win_sec", None)
    bundle_sha256 = getattr(bundle, "detection_config_sha256", None)
    bundle_versions = getattr(bundle, "versions", None) or {}
    bundle_rare_max = getattr(bundle, "rare_max", None)
    logger = logging.getLogger(__name__)

    if strict_config:
        missing_meta = [key for key, value in (
            ("rule_thresholds", bundle_rule),
            ("dedup_window_minutes", bundle_dedup),
            ("window_sec", bundle_win_sec),
            ("detection_config_sha256", bundle_sha256),
        ) if value is None]
        if missing_meta:
            raise ConfigDriftError(f"Bundle missing freeze metadata: {', '.join(missing_meta)}")
        if fingerprint != bundle_sha256:
            raise ConfigDriftError(f"{resolved_det_cfg}: detection.yaml SHA-256 differs from fit")
        frozen = True
    else:
        frozen = detection_config_path is None and bundle_rule is not None
        if bundle_sha256 is not None and fingerprint != bundle_sha256:
            logger.warning(
                "detection.yaml SHA-256 differs from fit (%s). Using %s.",
                resolved_det_cfg, "frozen bundle rule_thresholds" if frozen else "external YAML rules",
            )

    config_error = ConfigDriftError if strict_config else ValueError
    det_cfg = {}
    if strict_config or not frozen or bundle_dedup is None or not bundle_versions:
        raw = yaml.load(config_bytes, Loader=_DetectionConfigLoader)
        if raw is not None and not isinstance(raw, dict):
            raise config_error(f"{resolved_det_cfg}: expected a detection config mapping")
        det_cfg = {} if raw is None else raw

    rule = bundle_rule
    if strict_config or not frozen:
        yaml_rule = det_cfg.get("rule")
        if not isinstance(yaml_rule, dict):
            raise config_error(f"{resolved_det_cfg}: thiếu mục cấu hình 'rule'")
        for key in ("new_template_min_lines", "rare_template_burst_min"):
            if key not in yaml_rule:
                raise config_error(f"{resolved_det_cfg}: missing rule.{key}")
        if strict_config:
            try:
                resolved_yaml_rule = _validate_rule_thresholds({**_RULE_DEFAULTS, **yaml_rule})
            except ValueError as exc:
                raise ConfigDriftError(f"{resolved_det_cfg}: {exc}") from exc
            if resolved_yaml_rule != dict(bundle_rule):
                raise ConfigDriftError(f"{resolved_det_cfg}: rule thresholds differ from bundle metadata")
        else:
            rule = yaml_rule

    if (not frozen and detection_config_path is not None and bundle_rare_max is not None
            and rule.get("rare_template_train_max", bundle_rare_max) != bundle_rare_max):
        logger.warning(
            "Override rule.rare_template_train_max=%s differs from bundle.rare_max=%s used for features.",
            rule["rare_template_train_max"], bundle_rare_max,
        )

    dedup_window_minutes = bundle_dedup
    if strict_config or not frozen or bundle_dedup is None:
        alert_engine = det_cfg.get("alert_engine")
        if alert_engine is not None and not isinstance(alert_engine, dict):
            raise config_error(f"{resolved_det_cfg}: expected an alert_engine mapping")
        try:
            dedup_window_minutes = _require_int(
                (alert_engine or {}).get("dedup_window_minutes", 15), "alert_engine.dedup_window_minutes", min_value=0,
            )
            if strict_config:
                yaml_win_sec = _require_int(
                    (alert_engine or {}).get("window_duration_sec", 300), "alert_engine.window_duration_sec", min_value=1,
                )
        except ValueError as exc:
            if strict_config:
                raise ConfigDriftError(f"{resolved_det_cfg}: {exc}") from exc
            raise
        if strict_config and dedup_window_minutes != bundle_dedup:
            raise ConfigDriftError(f"{resolved_det_cfg}: alert_engine.dedup_window_minutes differs from bundle metadata")
        if strict_config and yaml_win_sec != bundle_win_sec:
            raise ConfigDriftError(f"{resolved_det_cfg}: alert_engine.window_duration_sec differs from bundle metadata")

    versions = det_cfg.get("versions")
    if versions is not None and not isinstance(versions, dict):
        raise config_error(f"{resolved_det_cfg}: expected a versions mapping")
    if frozen and bundle_versions and not strict_config:
        resolved_versions = dict(bundle_versions)
    else:
        yaml_versions = {str(k): str(v) for k, v in (versions or {}).items()}
        if strict_config:
            expected_versions = {**yaml_versions, "if_version": yaml_versions.get("if_version", "if_bgl_v1.0")}
            if dict(bundle_versions) != expected_versions:
                raise ConfigDriftError(f"{resolved_det_cfg}: versions differ from bundle metadata")
        resolved_versions = {**yaml_versions, **bundle_versions}

    return _ResolvedDetectionConfig(
        fatal_min_count=_rule_threshold(rule.get("fatal_min_count", 1), "rule.fatal_min_count"),
        new_template_min_lines=_rule_threshold(rule["new_template_min_lines"], "rule.new_template_min_lines"),
        rare_template_burst_min=_rule_threshold(rule["rare_template_burst_min"], "rule.rare_template_burst_min"),
        dedup_window_minutes=dedup_window_minutes,
        versions=resolved_versions,
    )


class DetectorAlertPipeline:
    """Chạy cả 5 detector trên windows_df, chuẩn hóa AlertRecord 16 trường và dedup K7."""

    def __init__(
        self,
        bundle: BGLModelBundle,
        *,
        factory: Optional[AlertFactory] = None,
        deduplicator: Optional[AlertDeduplicator] = None,
        enable_template_rules: bool = True,
        detection_config_path: Optional[str | os.PathLike[str]] = None,
        strict_config: bool = False,
        _resolved_config: Optional[_ResolvedDetectionConfig] = None,
        if_top_k: int = 3,
    ) -> None:
        if type(strict_config) is not bool:
            raise ValueError("strict_config must be a bool")
        if_top_k_i = _require_int(if_top_k, "if_top_k", min_value=1)
        _resolve_zscore_alert_type(bundle.zscore_detector.feature_col)

        cfg = _resolved_config
        if cfg is None:
            cfg = _resolve_detection_config(
                bundle, detection_config_path=detection_config_path, strict_config=strict_config,
            )

        self.bundle = bundle
        self.enable_template_rules = bool(enable_template_rules)
        self.if_top_k = if_top_k_i
        self.fatal_min_count = cfg.fatal_min_count
        self._versions = cfg.versions
        self._dedup_lock = threading.Lock()
        self.rule_fatal = RuleFatalDetector(fatal_col="f_sev_FATAL")
        self.rule_new_tpl = RuleNewTemplateDetector(threshold=cfg.new_template_min_lines)
        self.rule_rare_tpl = RuleRareTemplateDetector(threshold=cfg.rare_template_burst_min)
        self.factory = factory if factory is not None else AlertFactory(
            window_duration_sec=bundle.win_sec,
            detection_config_path="",
            detector_versions=cfg.versions,
        )
        self.deduplicator = deduplicator if deduplicator is not None else AlertDeduplicator(
            window_mins=cfg.dedup_window_minutes,
            window_duration_sec=bundle.win_sec,
            detection_config_path=None,
        )

    def _alerts_for_predictions(
        self,
        windows_df: pd.DataFrame,
        ts_epochs: np.ndarray,
        y_pred: Sequence[int] | np.ndarray,
        scores: Sequence[float] | np.ndarray,
        *,
        detector: str,
        alert_type: str,
        threshold: float,
        source: str,
        detail_template: Mapping[str, Any],
    ) -> List[AlertRecord]:
        """Dựng danh sách AlertRecord từ vector (y_pred, scores) kèm detector_detail đồng nhất."""
        details = [dict(detail_template) if int(flag) == 1 else None for flag in y_pred]
        contexts = _build_adjacent_window_contexts(ts_epochs, y_pred, self.bundle.win_sec)
        return self.factory.from_detector_predictions(
            windows_df,
            y_pred,
            scores,
            detector=detector,
            alert_type=alert_type,
            threshold=threshold,
            source=source,
            extra_details_per_row=details,
            extra_context_per_row=contexts,
        )

    def _detect_isolation_forest(
        self,
        windows_df: pd.DataFrame,
        ts_epochs: np.ndarray,
        source: str,
        validated_cols: Optional[set[str]] = None,
    ) -> List[AlertRecord]:
        if_model = self.bundle.if_model
        _validate_feature_col_name(if_model.empty_col, context="DetectorAlertPipeline.detect (if_model.empty_col)")
        for feat in if_model.features:
            _validate_feature_col_name(feat, context="DetectorAlertPipeline.detect (if_model.features)")
        missing = [c for c in if_model.features if c not in windows_df.columns]
        if missing:
            raise KeyError(f"Thiếu cột đặc trưng cho IsolationForest: {missing}")
        checked = validated_cols if validated_cols is not None else set()
        for col in if_model.features:
            if col not in checked:
                vals = _validate_numeric_column(windows_df[col], col)
                if not (isinstance(windows_df[col].dtype, np.dtype) and windows_df[col].dtype.kind in ("i", "u", "f")):
                    windows_df = windows_df.copy()
                    windows_df[col] = vals
                checked.add(col)
        if if_model.skip_empty and if_model.empty_col in windows_df.columns and if_model.empty_col not in checked:
            vals = _validate_numeric_column(windows_df[if_model.empty_col], if_model.empty_col)
            if not (
                isinstance(windows_df[if_model.empty_col].dtype, np.dtype)
                and windows_df[if_model.empty_col].dtype.kind in ("i", "u", "f")
            ):
                windows_df = windows_df.copy()
                windows_df[if_model.empty_col] = vals
            checked.add(if_model.empty_col)

        y_pred, scores = if_model.predict(windows_df)
        details = if_model.explain(windows_df, y_pred, top_k=self.if_top_k)
        contexts = _build_adjacent_window_contexts(ts_epochs, y_pred, self.bundle.win_sec)
        alerts: List[AlertRecord] = []
        threshold = float(if_model.threshold_)

        for pos in np.flatnonzero(y_pred == 1):
            idx = int(pos)
            row_dict = {col: windows_df.iat[idx, j] for j, col in enumerate(windows_df.columns)}
            detail = details[idx] or {}
            atype = classify_if_alert_type(detail)
            ctx = contexts[idx] or {"prev_window_alert": False, "next_window_alert": False}
            alerts.append(
                self.factory.create_alert(
                    ts_epoch=int(ts_epochs[idx]),
                    source=source,
                    detector="Isolation_Forest",
                    alert_type=atype,
                    score=float(scores[idx]),
                    threshold=threshold,
                    features=self.factory.extract_feature_snapshot(row_dict),
                    detector_detail=detail,
                    context=ctx,
                )
            )
        return alerts

    def detect(self, windows_df: pd.DataFrame, *, source: Optional[str] = None) -> DetectionBatchResult:
        """Chạy tuần tự 5 detector -> gộp dedup K7 -> kiểm định hợp đồng Alert & Evidence."""
        if windows_df.columns.has_duplicates:
            raise ValueError("windows_df chứa tên cột trùng lặp.")
        if "ts_epoch" not in windows_df.columns:
            raise KeyError("Thiếu cột 'ts_epoch' trong windows_df")
        ts_epochs = validate_epoch_series(
            windows_df["ts_epoch"],
            "ts_epoch",
            allow_fractional=False,
            allow_datetime=False,
        )
        copied = False
        if windows_df["ts_epoch"].dtype != np.dtype("int64"):
            windows_df = windows_df.copy()
            copied = True
            windows_df["ts_epoch"] = ts_epochs
        validated_cols: set[str] = {"ts_epoch"}
        for col in windows_df.columns:
            col_name = str(col)
            if col_name.startswith("f_"):
                clean_counts = _validate_count_column(windows_df[col], col_name)
                if windows_df[col].dtype != np.dtype("int64"):
                    if not copied:
                        windows_df = windows_df.copy()
                        copied = True
                    windows_df[col] = clean_counts
                validated_cols.add(col_name)

        raw_source = self.bundle.source if source is None else source
        if not isinstance(raw_source, str) or not raw_source.strip():
            raise ValueError("source phải là chuỗi không rỗng")
        resolved_source = raw_source.strip().lower()

        z_det = self.bundle.zscore_detector
        _validate_feature_col_name(z_det.feature_col, context="DetectorAlertPipeline.detect (zscore.feature_col)")
        z_alert_type = _resolve_zscore_alert_type(z_det.feature_col)
        if_model = self.bundle.if_model
        _validate_feature_col_name(if_model.empty_col, context="DetectorAlertPipeline.detect (if_model.empty_col)")
        for feat in if_model.features:
            _validate_feature_col_name(feat, context="DetectorAlertPipeline.detect (if_model.features)")

        versions = self._versions
        rule_ver = versions.get("rule_version") or "rule_v1.0"
        drain3_ver = versions.get("drain3_version") or rule_ver
        zscore_ver = versions.get("zscore_version") or "zscore_v1.0"

        raw_alerts: List[AlertRecord] = []
        counts: Dict[str, int] = {name: 0 for name in DETECTOR_NAMES}

        # 1. Tầng Rule — FATAL (PB-001)
        _, fatal_scores = self.rule_fatal.predict(windows_df)
        fatal_pred = (fatal_scores >= float(self.fatal_min_count)).astype(int)
        fatal_alerts = self._alerts_for_predictions(
            windows_df,
            ts_epochs,
            fatal_pred,
            fatal_scores,
            detector="Rule_FATAL",
            alert_type="RULE_FATAL_LOG",
            threshold=float(self.fatal_min_count),
            source=resolved_source,
            detail_template={
                "method": "rule_fatal",
                "feature_col": "f_sev_FATAL",
                "detector_version": rule_ver,
            },
        )
        raw_alerts.extend(fatal_alerts)
        counts["Rule_FATAL"] = len(fatal_alerts)

        # 2. Tầng Rule — New Template (PB-003, hỗ trợ fallback Bộ A nếu thiếu cột template)
        if self.enable_template_rules and "f_n_new_tpl_lines" in windows_df.columns:
            new_pred, new_scores = self.rule_new_tpl.predict(windows_df)
            new_alerts = self._alerts_for_predictions(
                windows_df,
                ts_epochs,
                new_pred,
                new_scores,
                detector="Rule_NewTemplate",
                alert_type="NEW_TEMPLATE",
                threshold=float(self.rule_new_tpl.threshold),
                source=resolved_source,
                detail_template={
                    "method": "rule_new_template",
                    "feature_col": "f_n_new_tpl_lines",
                    "detector_version": drain3_ver,
                },
            )
            raw_alerts.extend(new_alerts)
            counts["Rule_NewTemplate"] = len(new_alerts)

        # 3. Tầng Rule — Rare Template Burst (PB-003)
        if self.enable_template_rules and "f_n_rare_tpl_lines" in windows_df.columns:
            rare_pred, rare_scores = self.rule_rare_tpl.predict(windows_df)
            rare_alerts = self._alerts_for_predictions(
                windows_df,
                ts_epochs,
                rare_pred,
                rare_scores,
                detector="Rule_RareTemplate",
                alert_type="RARE_TEMPLATE_BURST",
                threshold=float(self.rule_rare_tpl.threshold),
                source=resolved_source,
                detail_template={
                    "method": "rule_rare_template",
                    "feature_col": "f_n_rare_tpl_lines",
                    "rare_template_train_max": self.bundle.rare_max,
                    "detector_version": drain3_ver,
                },
            )
            raw_alerts.extend(rare_alerts)
            counts["Rule_RareTemplate"] = len(rare_alerts)

        # 4. Tầng Baseline — Z-score / MAD (PB-002)
        if z_det.feature_col not in windows_df.columns:
            raise KeyError(f"Thiếu cột cho Baseline_ZScore: '{z_det.feature_col}'")
        if z_det.feature_col not in validated_cols:
            clean_z = _validate_numeric_column(windows_df[z_det.feature_col], z_det.feature_col)
            if not (
                isinstance(windows_df[z_det.feature_col].dtype, np.dtype)
                and windows_df[z_det.feature_col].dtype.kind in ("i", "u", "f")
            ):
                if not copied:
                    windows_df = windows_df.copy()
                    copied = True
                windows_df[z_det.feature_col] = clean_z
            validated_cols.add(z_det.feature_col)
        z_pred, z_scores = z_det.predict(windows_df)
        z_alerts = self._alerts_for_predictions(
            windows_df,
            ts_epochs,
            z_pred,
            z_scores,
            detector="Baseline_ZScore",
            alert_type=z_alert_type,
            threshold=float(z_det.threshold),
            source=resolved_source,
            detail_template={
                "method": "zscore_mad",
                "feature_col": z_det.feature_col,
                "train_median_log1p": round(float(z_det.median_), 6),
                "train_mad_log1p": round(float(z_det.mad_), 6),
                "detector_version": zscore_ver,
            },
        )
        raw_alerts.extend(z_alerts)
        counts["Baseline_ZScore"] = len(z_alerts)

        # 5. Tầng ML — Isolation Forest (PB-004)
        if_alerts = self._detect_isolation_forest(
            windows_df,
            ts_epochs,
            resolved_source,
            validated_cols=validated_cols,
        )
        raw_alerts.extend(if_alerts)
        counts["Isolation_Forest"] = len(if_alerts)

        # 6. Chống bão cảnh báo & tương quan đa tầng K7 (khóa luồng vì deduplicator giữ state nội bộ)
        _validate_alert_records(raw_alerts, stage="raw")
        with self._dedup_lock:
            deduped = self.deduplicator.deduplicate(raw_alerts)
            dedup_stats = replace(self.deduplicator.get_stats())

        _validate_alert_records(deduped, stage="deduped")

        flagged_epochs = frozenset(int(a.ts_epoch) for a in raw_alerts)
        return DetectionBatchResult(
            raw_alerts=raw_alerts,
            deduped_alerts=deduped,
            dedup_stats=dedup_stats,
            counts_by_detector=counts,
            flagged_window_epochs=flagged_epochs,
        )
