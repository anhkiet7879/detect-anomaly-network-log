"""
runner.py — Khung thực thi đánh giá đa kịch bản (Scenario Runner)
Thuộc Task K1: Đề tài N3.10 AIOps / Observability

Nhiệm vụ cốt lõi:
1. Đọc kịch bản từ config/experiment.yaml (Holdout 80/20, 75/25, 70/30, 60/40; expanding_cv; rolling_cv).
2. Gọi splitter.py để sinh các fold (train_df, test_df) với nguyên tắc Zero Data Leakage:
   - buffer_gap_mins >= 60 phút
   - clean_train_only = True (loại trừ log lỗi khỏi tập Train)
3. Quy tắc Độc lập trạng thái (Reset State):
   - Ở mỗi fold/scenario, mô hình (Rule, Z-score, Isolation Forest, ...) được khởi tạo mới hoàn toàn từ đầu trên train_df.
   - Tuyệt đối không lưu lại trạng thái hay rò rỉ thông tin sang test_df.
4. Tính toán các chỉ số phân loại: Precision, Recall, F1-score, Accuracy, MCC cho từng fold.
5. Tổng hợp bảng so sánh đa kịch bản dạng Mean ± Std.
6. Xuất báo cáo ra định dạng Markdown, CSV và file dự đoán chi tiết.
"""

import argparse
import os
import sys
from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation
from numbers import Real
from typing import Any, Callable, Dict, List, Optional, Tuple, Type

import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
)

# Thêm đường dẫn gốc vào sys.path để import dễ dàng
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.evaluation.splitter import SplitFold, TimeSeriesDataSplitter, normalize_timestamp_series
from src.features.window_features import build_fold_features, feature_columns, load_windows

BASELINE_PREDICTION_COLUMNS = ["scenario", "fold", "detector", "ts_epoch", "y_true", "y_pred", "score"]
DEFAULT_PREDICTION_DETECTORS = frozenset({"Rule_FATAL", "Baseline_ZScore"})
EVALUATION_RESULT_COLUMNS = [
    "scenario", "fold", "detector", "train_size", "test_size", "gap_size",
    "TP", "FP", "FN", "TN", "Precision", "Recall", "F1", "Accuracy", "MCC",
]
EVALUATION_SUMMARY_COLUMNS = [
    "scenario", "detector", "folds",
    "Precision_mean", "Precision_std", "Precision (Mean±Std)",
    "Recall_mean", "Recall_std", "Recall (Mean±Std)",
    "F1_mean", "F1_std", "F1 (Mean±Std)",
    "Accuracy_mean", "Accuracy_std", "Accuracy (Mean±Std)",
    "MCC_mean", "MCC_std", "MCC (Mean±Std)",
]


def _safe_log1p(arr: np.ndarray) -> np.ndarray:
    """log1p giữ dấu giúp tránh NaN khi gặp metric có giá trị âm (vd: TelecomTS)."""
    return np.sign(arr) * np.log1p(np.abs(arr))


# ==============================================================================
# 1. GIAO DIỆN CHUẨN DETECTOR (INTERFACE CONTRACT 4)
# ==============================================================================
class BaseDetector(ABC):
    """
    Interface Contract bắt buộc cho mọi detector trong đề tài N3.10.
    Tất cả các mô hình của Huy (IF) và Phước (Rule, Z-score) đều phải kế thừa
    hoặc tuân theo chuẩn fit(train_df) và predict(test_df).
    """

    @abstractmethod
    def fit(self, train_df: pd.DataFrame) -> "BaseDetector":
        """Khởi tạo và huấn luyện lại toàn bộ trạng thái từ đầu trên train_df."""
        pass

    @abstractmethod
    def predict(self, test_df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Dự đoán trên test_df.
        :return: (y_pred (0/1), scores (float độ bất thường))
        """
        pass

    def reset(self):
        """Reset trạng thái bên trong về ban đầu."""
        pass


# ==============================================================================
# 2. CÁC MÔ HÌNH THỰC THI CHUẨN INTERFACE
# ==============================================================================
class RuleFatalDetector(BaseDetector):
    """Bộ phát hiện luật: Cảnh báo nếu cửa sổ có log FATAL."""

    def __init__(self, fatal_col: str = "f_sev_FATAL"):
        self.fatal_col = fatal_col

    def fit(self, train_df: pd.DataFrame) -> "RuleFatalDetector":
        return self

    def predict(self, test_df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        if self.fatal_col not in test_df.columns:
            raise KeyError(f"Missing FATAL count column: {self.fatal_col}")

        scores = _count_scores(test_df[self.fatal_col], self.fatal_col)
        return (scores > 0).astype(int), scores


def _count_scores(counts: pd.Series | pd.DataFrame, feature_col: str) -> np.ndarray:
    """Validate line counts before converting them to float64 scores."""
    error = f"{feature_col} must contain finite non-negative integer counts"
    if not isinstance(counts, pd.Series):
        raise ValueError(error)

    if isinstance(counts.dtype, np.dtype) and counts.dtype.kind in ("i", "u"):
        if (counts < 0).any():
            raise ValueError(error)
        # Above 2**53, only some integers are exactly representable as float64.
        if (counts <= 2**53).all():
            return counts.to_numpy(dtype=float)

    precision_error = f"{feature_col} contains a count not exactly representable as float"
    scores = np.empty(len(counts), dtype=float)
    for index, value in enumerate(counts):
        if isinstance(value, (bool, np.bool_, np.timedelta64)):
            raise ValueError(error)
        if isinstance(value, (int, np.integer)):
            count = int(value)
        elif isinstance(value, (float, np.floating, Decimal)):
            try:
                count, denominator = value.as_integer_ratio()
            except (ValueError, OverflowError) as exc:
                raise ValueError(error) from exc
            if denominator != 1:
                raise ValueError(error)
        else:
            raise ValueError(error)
        if count < 0:
            raise ValueError(error)

        try:
            score = float(count)
        except OverflowError as exc:
            raise ValueError(precision_error) from exc
        if int(score) != count:
            raise ValueError(precision_error)
        scores[index] = score

    return scores


class _DetectionConfigLoader(yaml.SafeLoader):
    """Reject repeated string keys before YAML merges are applied."""

    def compose_mapping_node(self, anchor):
        node = super().compose_mapping_node(anchor)
        keys = set()
        for key, _ in node.value:
            if key.tag != "tag:yaml.org,2002:str":
                continue
            if key.value in keys:
                raise yaml.composer.ComposerError(
                    "while reading detection config",
                    node.start_mark,
                    f"duplicate key {key.value!r}",
                    key.start_mark,
                )
            keys.add(key.value)
        return node


class TemplateCountRuleDetector(BaseDetector):
    """Use one fold-local template count as both feature and anomaly score."""

    feature_col: str
    alert_type: str
    threshold_key: str

    def __init__(self, threshold: int):
        error = f"{self.threshold_key} must be a positive integer exactly representable as float64"
        if (
            isinstance(threshold, (bool, np.bool_, np.timedelta64))
            or not isinstance(threshold, (int, np.integer))
            or threshold < 1
        ):
            raise ValueError(error)

        threshold_count = int(threshold)
        try:
            self.threshold = float(threshold_count)
        except OverflowError as exc:
            raise ValueError(error) from exc
        if int(self.threshold) != threshold_count:
            raise ValueError(error)

    @classmethod
    def from_yaml(cls, config_path=os.path.join(PROJECT_ROOT, "config", "detection.yaml")):
        with open(config_path, encoding="utf-8") as config_file:
            config = yaml.load(config_file, Loader=_DetectionConfigLoader)
        if not isinstance(config, dict) or not isinstance(config.get("rule"), dict):
            raise ValueError(f"{config_path}: expected a 'rule' mapping")
        rule_config = config["rule"]
        if cls.threshold_key not in rule_config:
            raise ValueError(f"{config_path}: missing rule.{cls.threshold_key}")
        return cls(threshold=rule_config[cls.threshold_key])

    def fit(self, train_df: pd.DataFrame) -> "TemplateCountRuleDetector":
        return self

    def predict(self, test_df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        if self.feature_col not in test_df.columns:
            raise KeyError(f"Missing template count column: {self.feature_col}")
        scores = _count_scores(test_df[self.feature_col], self.feature_col)
        return (scores >= self.threshold).astype(int), scores


class RuleNewTemplateDetector(TemplateCountRuleDetector):
    """Flag windows containing new template lines."""

    feature_col = "f_n_new_tpl_lines"
    alert_type = "NEW_TEMPLATE"
    threshold_key = "new_template_min_lines"

    def __init__(self, threshold: int = 1):
        super().__init__(threshold)


class RuleRareTemplateDetector(TemplateCountRuleDetector):
    """Flag windows containing a burst of templates that were rare in Train."""

    feature_col = "f_n_rare_tpl_lines"
    alert_type = "RARE_TEMPLATE_BURST"
    threshold_key = "rare_template_burst_min"

    def __init__(self, threshold: int = 10):
        super().__init__(threshold)


class ZScoreBaselineDetector(BaseDetector):
    """
    Bộ phát hiện Baseline thống kê Z-score trên số lượng log / 5 phút.
    Tính mean và std (hoặc Median & MAD) chỉ trên tập Train.
    """

    def __init__(self, feature_col: str = "f_n_logs", threshold: float = 3.0):
        self._validate_threshold(threshold)
        self.feature_col = feature_col
        self.threshold = threshold
        self.reset()

    def reset(self) -> None:
        self.median_ = 0.0
        self.mad_ = 1.0

    @staticmethod
    def _validate_threshold(threshold: float) -> None:
        error = "Z-score threshold must be a finite non-negative real number"
        if isinstance(threshold, (bool, np.bool_, np.timedelta64)) or not isinstance(threshold, (Real, Decimal)):
            raise ValueError(error)
        try:
            valid = np.isfinite(float(threshold)) and threshold >= 0
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(error) from exc
        if not valid:
            raise ValueError(error)

    def _validated_values(self, df: pd.DataFrame, *, stage: str) -> np.ndarray:
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"{stage} must be a pandas DataFrame")
        if df.columns.has_duplicates:
            raise ValueError(f"{stage} contains duplicate column names")
        if self.feature_col not in df.columns:
            raise KeyError(f"{stage} missing Z-score feature column: {self.feature_col}")
        column = df[self.feature_col]
        if not isinstance(column, pd.Series):
            raise ValueError(f"{stage} must contain a single column for {self.feature_col}")

        error = f"{stage}.{self.feature_col} must contain finite non-negative real numbers"
        if column.dtype.kind in ("b", "c", "m", "M"):
            raise ValueError(error)
        if column.dtype.kind not in ("i", "u", "f") and any(
            isinstance(value, (bool, np.bool_, complex, np.complexfloating, np.datetime64, np.timedelta64,
                               bytes, bytearray, memoryview))
            for value in column
        ):
            raise ValueError(error)
        try:
            values = column.to_numpy(dtype=float, na_value=np.nan)
        except (TypeError, ValueError, OverflowError, InvalidOperation) as exc:
            raise ValueError(error) from exc
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(error)
        # Check the original values when conversion may have rounded a negative to zero.
        if column.dtype.kind in ("i", "u", "f"):
            if (column < 0).any():
                raise ValueError(error)
        else:
            for value in column[values == 0]:
                if isinstance(value, str):
                    try:
                        value = Decimal(value)
                    except InvalidOperation as exc:
                        raise ValueError(error) from exc
                    if not value.is_finite():
                        raise ValueError(error)
                if isinstance(value, (Real, Decimal)) and value < 0:
                    raise ValueError(error)
        return values

    def fit(self, train_df: pd.DataFrame) -> "ZScoreBaselineDetector":
        vals = _safe_log1p(self._validated_values(train_df, stage="train_df"))
        # Chỉ tính trên các window có log > 0
        vals_nonzero = vals[vals > 0]
        if len(vals_nonzero) > 0:
            self.median_ = float(np.median(vals_nonzero))
            self.mad_ = float(np.median(np.abs(vals_nonzero - self.median_)))
            if self.mad_ < 1e-6:
                self.mad_ = float(np.std(vals_nonzero)) or 1.0
        else:
            self.median_ = 0.0
            self.mad_ = 1.0
        return self

    def predict(self, test_df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        self._validate_threshold(self.threshold)
        vals = _safe_log1p(self._validated_values(test_df, stage="test_df"))
        scale = 1.4826 * self.mad_ if self.mad_ > 1e-6 else 1.0
        scores = (vals - self.median_) / scale
        scores = np.maximum(scores, 0.0)
        y_pred = (scores > self.threshold).astype(int)
        return y_pred, scores


class IsolationForestDetector(BaseDetector):
    """
    Isolation Forest Detector chuẩn fit(train_df) & predict(test_df).
    Khởi tạo lại độc lập ở từng fold để chống rò rỉ.
    """

    def __init__(
        self,
        features: List[str],
        contamination: float = 0.01,
        random_state: int = 42,
        n_estimators: int = 100,
        score_quantile: Optional[float] = None,
        ignore_empty_windows: bool = True,
    ):
        self.features = features
        self.contamination = contamination
        self.random_state = random_state
        self.n_estimators = int(n_estimators)
        self.score_quantile = score_quantile
        self.ignore_empty_windows = bool(ignore_empty_windows)
        self.model: Optional[IsolationForest] = None
        self.threshold_: float = 0.0
        self._is_fitted: bool = False
        self._all_empty_train: bool = False

    def reset(self) -> None:
        self.model = None
        self.threshold_ = 0.0
        self._is_fitted = False
        self._all_empty_train = False

    def _validate_dataframe(
        self, df: pd.DataFrame, *, stage: str
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Kiểm tra đủ cột đặc trưng và không có NaN/Inf trước khi lọc hay chấm điểm."""
        missing_cols = [col for col in self.features if col not in df.columns]
        if missing_cols:
            raise KeyError(f"Thiếu cột đặc trưng cho IsolationForestDetector: {missing_cols}")

        X = df[self.features].to_numpy(dtype=float, na_value=np.nan)
        if not np.isfinite(X).all():
            raise ValueError(f"{stage} chứa giá trị NaN hoặc Inf trong các cột đặc trưng.")

        f_n_logs: Optional[np.ndarray] = None
        if self.ignore_empty_windows and "f_n_logs" in df.columns:
            f_n_logs = df["f_n_logs"].to_numpy(dtype=float, na_value=np.nan)
            if not np.isfinite(f_n_logs).all():
                raise ValueError(f"{stage} chứa giá trị NaN hoặc Inf trong cột 'f_n_logs'.")

        return X, f_n_logs

    def fit(self, train_df: pd.DataFrame) -> "IsolationForestDetector":
        if train_df.empty:
            raise ValueError("train_df rỗng, không thể fit IsolationForestDetector.")
        self.reset()

        X, f_n_logs = self._validate_dataframe(train_df, stage="train_df")
        if f_n_logs is not None:
            non_empty_mask = f_n_logs > 0
            if not non_empty_mask.any():
                # Toàn bộ tập huấn luyện chỉ có cửa sổ rỗng (f_n_logs <= 0) -> dự đoán 0, không fit trên toàn số 0
                self._all_empty_train = True
                self._is_fitted = True
                self.threshold_ = float("inf")
                return self
            X_fit = X[non_empty_mask]
        else:
            X_fit = X

        # Khởi tạo mô hình mới hoàn toàn
        self.model = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            random_state=self.random_state,
            n_jobs=-1,
        )
        X_train = _safe_log1p(X_fit)
        self.model.fit(X_train)

        # Tính ngưỡng phân vị dựa trên chính dữ liệu học
        train_raw_scores = -self.model.score_samples(X_train)
        quantile = (
            float(self.score_quantile)
            if self.score_quantile is not None
            else (1.0 - self.contamination)
        )
        self.threshold_ = float(np.percentile(train_raw_scores, 100 * quantile))
        self._is_fitted = True
        return self

    def predict(self, test_df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        if not self._is_fitted:
            raise RuntimeError("Mô hình chưa được fit trước khi predict.")
        X, f_n_logs = self._validate_dataframe(test_df, stage="test_df")
        if test_df.empty:
            return np.array([], dtype=int), np.array([], dtype=float)
        if self._all_empty_train:
            n_rows = len(test_df)
            return np.zeros(n_rows, dtype=int), np.zeros(n_rows, dtype=float)

        if f_n_logs is not None:
            non_empty_mask = f_n_logs > 0
            y_pred = np.zeros(len(test_df), dtype=int)
            raw_scores = np.zeros(len(test_df), dtype=float)
            if non_empty_mask.any():
                X_non_empty = _safe_log1p(X[non_empty_mask])
                non_empty_scores = -self.model.score_samples(X_non_empty)
                raw_scores[non_empty_mask] = non_empty_scores
                y_pred[non_empty_mask] = (non_empty_scores > self.threshold_).astype(int)
            return y_pred, raw_scores

        X_test = _safe_log1p(X)
        raw_scores = -self.model.score_samples(X_test)
        y_pred = (raw_scores > self.threshold_).astype(int)
        return y_pred, raw_scores


# ==============================================================================
# 3. CLASS THỰC THI RUNNER
# ==============================================================================
class EvaluationRunner:
    def __init__(
        self,
        config_path: str = "config/experiment.yaml",
        detection_config_path: Optional[str] = None,
    ):
        self.config_path = config_path
        with open(config_path, "r", encoding="utf-8") as f:
            self.cfg = yaml.safe_load(f)

        det_cfg_path = detection_config_path or os.path.join(PROJECT_ROOT, "config", "detection.yaml")
        if os.path.exists(det_cfg_path):
            with open(det_cfg_path, "r", encoding="utf-8") as f:
                self.detection_cfg = yaml.safe_load(f) or {}
        else:
            self.detection_cfg = {}

        self.reports_dir = os.path.join(
            PROJECT_ROOT, self.cfg.get("output", {}).get("reports_dir", "reports/evaluation")
        )
        os.makedirs(self.reports_dir, exist_ok=True)

        # Đọc danh sách đợt sự cố nếu có
        eps_path = os.path.join(
            PROJECT_ROOT, self.cfg.get("data", {}).get("episodes_path", "data/processed/bgl_episodes.csv")
        )
        if not os.path.exists(eps_path):
            eps_path = os.path.join(PROJECT_ROOT, "data/processed/bgl_episodes.csv")

        self.episodes_df = pd.read_csv(eps_path) if os.path.exists(eps_path) else None

        self.splitter = TimeSeriesDataSplitter.from_yaml(config_path, episodes_df=self.episodes_df)
        self.features = self.cfg.get("data", {}).get("features", [])
        self.target_col = self.cfg.get("data", {}).get("target_column", "y")

    def _calc_metrics(self, y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        """Tính toán toàn diện các metrics phân loại theo quy ước."""
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        p = precision_score(y_true, y_pred, zero_division=0)
        r = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        acc = accuracy_score(y_true, y_pred)
        mcc = matthews_corrcoef(y_true, y_pred) if len(np.unique(y_true)) > 1 else 0.0

        return {
            "TP": int(tp),
            "FP": int(fp),
            "FN": int(fn),
            "TN": int(tn),
            "Precision": float(p),
            "Recall": float(r),
            "F1": float(f1),
            "Accuracy": float(acc),
            "MCC": float(mcc),
        }

    def get_registered_detectors(self) -> Dict[str, BaseDetector]:
        """Danh sách các detector tham gia đánh giá đối sánh."""
        z_cfg = self.detection_cfg.get("zscore", {})
        if_cfg = self.detection_cfg.get("isolation_forest", {})
        default_seed = self.cfg.get("experiment", {}).get("random_seed", 42)
        return {
            "Rule_FATAL": RuleFatalDetector(fatal_col="f_sev_FATAL"),
            "Baseline_ZScore": ZScoreBaselineDetector(
                feature_col=str(z_cfg.get("feature_col", "f_n_logs")),
                threshold=z_cfg.get("threshold_medium", 3.0),
            ),
            "Isolation_Forest": IsolationForestDetector(
                features=self.features,
                contamination=float(if_cfg.get("contamination", 0.01)),
                random_state=int(if_cfg.get("random_state", default_seed)),
                n_estimators=int(if_cfg.get("n_estimators", 100)),
                score_quantile=if_cfg.get("score_quantile"),
            ),
        }

    def make_drain3_fold_builder(
        self,
        extractor_factory: Optional[Callable[[], Any]] = None,
        rare_max: Optional[int] = None,
        win_sec: Optional[int] = None,
        fill_empty: bool = True,
    ) -> Callable[[pd.DataFrame, pd.DataFrame], Tuple[pd.DataFrame, pd.DataFrame]]:
        """Tạo hàm trích xuất Bộ A + Bộ B (Drain3 Reset State) độc lập cho từng fold."""
        from src.templates.log_template_extractor import LogTemplateExtractor

        resolved_rare = int(
            rare_max
            if rare_max is not None
            else self.detection_cfg.get("rule", {}).get("rare_template_train_max", 10)
        )
        resolved_win = int(
            win_sec
            if win_sec is not None
            else self.detection_cfg.get("alert_engine", {}).get("window_duration_sec", 300)
        )
        drain_ini = os.path.join(PROJECT_ROOT, "config", "drain3.ini")

        def _norm_lines(df_lines: pd.DataFrame) -> pd.DataFrame:
            out = df_lines.copy()
            if "ts_epoch" not in out.columns and self.splitter.timestamp_col in out.columns:
                out["ts_epoch"] = out[self.splitter.timestamp_col]
            if not out.empty and "ts_epoch" in out.columns:
                out["ts_epoch"] = normalize_timestamp_series(out["ts_epoch"], "ts_epoch")
            if "gt_is_alert" not in out.columns:
                out["gt_is_alert"] = out[self.target_col] if self.target_col in out.columns else 0
            if "gt_alert_type" not in out.columns:
                out["gt_alert_type"] = "-"
            return out

        def _build(train_lines: pd.DataFrame, test_lines: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
            clean_train = _norm_lines(train_lines)
            norm_test = _norm_lines(test_lines)
            bad_wins: set = set()
            if self.splitter.clean_train_only and not clean_train.empty:
                wins = (clean_train["ts_epoch"].to_numpy(dtype=float) // resolved_win) * resolved_win
                bad_wins = set(wins[clean_train["gt_is_alert"].to_numpy() != 0].tolist())
                if bad_wins:
                    clean_train = clean_train[~np.isin(wins, list(bad_wins))].copy()
            if clean_train.empty or norm_test.empty:
                return pd.DataFrame(), pd.DataFrame()

            extractor = extractor_factory() if extractor_factory is not None else LogTemplateExtractor(drain_ini)
            w_train, w_test = build_fold_features(
                clean_train,
                norm_test,
                extractor,
                rare_max=resolved_rare,
                win_sec=resolved_win,
                fill_empty=fill_empty,
            )
            if self.splitter.clean_train_only and not w_train.empty:
                if bad_wins:
                    w_train = w_train[~w_train["ts_epoch"].isin(bad_wins)]
                if self.target_col in w_train.columns:
                    w_train = w_train[w_train[self.target_col] == 0]
                w_train = w_train.copy()
            return w_train, w_test

        _build.win_sec = resolved_win  # type: ignore[attr-defined]
        return _build

    def run_scenario(
        self,
        df: pd.DataFrame,
        scenario_name: str,
        scenario_cfg: Dict,
        detectors: Optional[Dict[str, BaseDetector]] = None,
        *,
        baseline_predictions: Optional[List[pd.DataFrame]] = None,
        prediction_detectors: frozenset[str] = DEFAULT_PREDICTION_DETECTORS,
        fold_feature_builder: Optional[Callable[[pd.DataFrame, pd.DataFrame], Tuple[pd.DataFrame, pd.DataFrame]]] = None,
        feature_sets: Tuple[str, ...] = ("A", "B"),
    ) -> pd.DataFrame:
        """Thực thi một kịch bản chia cụ thể trên toàn bộ detectors."""
        use_default_detectors = detectors is None
        bad_ts = np.array([], dtype=float)
        if fold_feature_builder is not None and self.splitter.clean_train_only and not df.empty:
            ts_col = self.splitter.timestamp_col
            label_col = (
                "gt_is_alert"
                if "gt_is_alert" in df.columns
                else (self.target_col if self.target_col in df.columns else None)
            )
            if ts_col in df.columns and label_col is not None:
                norm_ts = normalize_timestamp_series(df[ts_col], ts_col).to_numpy(dtype=float)
                bad_ts = norm_ts[df[label_col].to_numpy() != 0]

        results = []
        orig_win_sec = self.splitter.window_duration_sec
        if fold_feature_builder is not None and getattr(fold_feature_builder, "win_sec", None) is not None:
            self.splitter.window_duration_sec = float(fold_feature_builder.win_sec)
        try:
            for fold in self.splitter.split_by_scenario(df, scenario_name, scenario_cfg):
                train_df = fold.train_df
                test_df = fold.test_df
                if train_df.empty or test_df.empty:
                    continue
                if fold_feature_builder is not None:
                    train_df, test_df = fold_feature_builder(train_df, test_df)
                    if len(bad_ts) > 0 and not train_df.empty and "ts_epoch" in train_df.columns:
                        fold_bad = bad_ts
                        if fold.train_start_ts is not None:
                            fold_bad = fold_bad[fold_bad >= float(fold.train_start_ts)]
                        if fold.train_end_ts is not None:
                            fold_bad = fold_bad[fold_bad <= float(fold.train_end_ts)]
                        if len(fold_bad) > 0:
                            win_step = float(
                                getattr(
                                    fold_feature_builder,
                                    "win_sec",
                                    self.detection_cfg.get("alert_engine", {}).get("window_duration_sec", 300),
                                )
                            )
                            bad_wins = (fold_bad // win_step) * win_step
                            train_df = train_df[~train_df["ts_epoch"].isin(bad_wins)].copy()
                    if train_df.empty or test_df.empty:
                        continue
                    fold_features: Optional[List[str]] = feature_columns(train_df, sets=feature_sets)
                else:
                    fold_features = None

                y_test = test_df[self.target_col].to_numpy(int)

                # Khởi tạo detector mới cho mỗi fold để tránh giữ trạng thái cũ.
                fold_detectors = (
                    self.get_registered_detectors()
                    if use_default_detectors
                    else detectors
                )

                for det_name, det_model in fold_detectors.items():
                    if fold_features is not None and isinstance(det_model, IsolationForestDetector):
                        det_model.features = fold_features
                    # RESET STATE HOÀN TOÀN: fit trên train_df đã được clean
                    det_model.fit(train_df)
                    y_pred, scores = det_model.predict(test_df)

                    if baseline_predictions is not None and det_name in prediction_detectors:
                        ts_col = self.splitter.timestamp_col if self.splitter.timestamp_col in test_df.columns else "ts_epoch"
                        baseline_predictions.append(
                            pd.DataFrame(
                                {
                                    "scenario": scenario_name,
                                    "fold": fold.fold_idx,
                                    "detector": det_name,
                                    "ts_epoch": test_df[ts_col].to_numpy(),
                                    "y_true": y_test,
                                    "y_pred": y_pred,
                                    "score": scores,
                                }
                            )
                        )

                    m = self._calc_metrics(y_test, y_pred)
                    record = {
                        "scenario": scenario_name,
                        "fold": fold.fold_idx,
                        "detector": det_name,
                        "train_size": len(train_df),
                        "test_size": len(test_df),
                        "gap_size": len(fold.gap_df) if fold.gap_df is not None else 0,
                        **m,
                    }
                    results.append(record)
        finally:
            self.splitter.window_duration_sec = orig_win_sec

        return pd.DataFrame(results) if results else pd.DataFrame(columns=EVALUATION_RESULT_COLUMNS)

    def run_all(self, df: Optional[pd.DataFrame] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Chạy toàn bộ các kịch bản trong experiment.yaml.
        Trả về: (df_raw_folds, df_aggregated_mean_std)
        """
        if df is None:
            features_path = os.path.join(
                PROJECT_ROOT, self.cfg.get("data", {}).get("features_path", "data/features/bgl_windows_A.parquet")
            )
            if not os.path.exists(features_path):
                raise FileNotFoundError(f"Không tìm thấy file đặc trưng tại {features_path}")
            df = load_windows(features_path)

        all_fold_results = []
        output_cfg = self.cfg.get("output", {})
        baseline_predictions = [] if output_cfg.get("save_predictions", False) else None
        prediction_detectors = DEFAULT_PREDICTION_DETECTORS
        if baseline_predictions is not None and "prediction_detectors" in output_cfg:
            configured_detectors = output_cfg["prediction_detectors"]
            if not isinstance(configured_detectors, list) or not all(
                isinstance(name, str) and name for name in configured_detectors
            ):
                raise ValueError("output.prediction_detectors must be a list of detector names")
            prediction_detectors = frozenset(configured_detectors)
        scenarios = self.cfg.get("scenarios", {})

        print(f"=== BẮT ĐẦU CHẠY ĐÁNH GIÁ ĐA KỊCH BẢN (TỔNG {len(scenarios)} SCENARIOS) ===")
        for sc_name, sc_cfg in scenarios.items():
            print(f"-> Đang thực thi kịch bản: {sc_name}...")
            df_sc = self.run_scenario(
                df, sc_name, sc_cfg,
                baseline_predictions=baseline_predictions,
                prediction_detectors=prediction_detectors,
            )
            all_fold_results.append(df_sc)

        df_all = (
            pd.concat(all_fold_results, ignore_index=True)
            if all_fold_results
            else pd.DataFrame(columns=EVALUATION_RESULT_COLUMNS)
        )
        if baseline_predictions is not None and not df_all.empty:
            unknown_detectors = prediction_detectors.difference(df_all["detector"])
            if unknown_detectors:
                raise ValueError(f"Unknown output.prediction_detectors: {', '.join(sorted(unknown_detectors))}")

        # Tính tổng hợp Mean ± Std cho từng detector qua các kịch bản
        summary_rows = []
        metric_cols = ["Precision", "Recall", "F1", "Accuracy", "MCC"]

        if not df_all.empty:
            for (sc_name, det_name), g in df_all.groupby(["scenario", "detector"]):
                row = {"scenario": sc_name, "detector": det_name, "folds": len(g)}
                for m in metric_cols:
                    mean_val = g[m].mean()
                    std_val = g[m].std(ddof=0) if len(g) > 1 else 0.0
                    row[f"{m}_mean"] = mean_val
                    row[f"{m}_std"] = std_val
                    row[f"{m} (Mean±Std)"] = f"{mean_val:.4f} ± {std_val:.4f}"
                summary_rows.append(row)

        df_summary = (
            pd.DataFrame(summary_rows)
            if summary_rows
            else pd.DataFrame(columns=EVALUATION_SUMMARY_COLUMNS)
        )

        # Lưu kết quả
        raw_csv_path = os.path.join(self.reports_dir, "evaluation_folds_raw.csv")
        summary_csv_path = os.path.join(self.reports_dir, "evaluation_mean_std_summary.csv")
        df_all.to_csv(raw_csv_path, index=False)
        df_summary.to_csv(summary_csv_path, index=False)

        if baseline_predictions is not None:
            predictions = (
                pd.concat(baseline_predictions, ignore_index=True)
                if baseline_predictions
                else pd.DataFrame(columns=BASELINE_PREDICTION_COLUMNS)
            )
            predictions.to_csv(os.path.join(self.reports_dir, "baseline_predictions.csv"), index=False)

        print(f" Đã lưu kết quả chi tiết từng fold tại: {raw_csv_path}")
        print(f" Đã lưu kết quả tổng hợp Mean ± Std tại: {summary_csv_path}")

        return df_all, df_summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy khung đánh giá K1 (Zero Data Leakage)")
    parser.add_argument("--config", default="config/experiment.yaml", help="Đường dẫn file cấu hình YAML")
    args = parser.parse_args()

    runner = EvaluationRunner(config_path=args.config)
    df_raw, df_sum = runner.run_all()
    print("\n--- BẢNG KẾT QUẢ TỔNG HỢP (MEAN ± STD) ---")
    if df_sum.empty:
        print("(Không có fold hợp lệ nào được đánh giá)")
    else:
        cols_show = ["scenario", "detector", "F1 (Mean±Std)", "Precision (Mean±Std)", "Recall (Mean±Std)", "MCC (Mean±Std)"]
        print(df_sum[cols_show].to_string(index=False))
