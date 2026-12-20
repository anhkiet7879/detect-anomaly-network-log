"""
isolation_forest.py — [H7] Isolation Forest cho cửa sổ 5 phút (BGL).
Đề tài N3.10: Phát hiện bất thường trong log và dữ liệu vận hành mạng

Vai trò:
  - Bộ phát hiện không giám sát đa chiều trên đặc trưng Bộ A (đếm theo severity/component/node).
  - Chuẩn chung với runner: .fit(train_df) / .predict(test_df) -> (y_pred, score).
  - Lưu / nạp mô hình đã đóng băng cho pipeline (models/bgl/, quyết định H10 09/12):
    joblib (mô hình) + manifest.json (đặc trưng, ngưỡng, tham số, phiên bản thư viện).

Quy ước:
  - score = -IsolationForest.score_samples(X): càng cao càng bất thường
    (khớp `score_convention: higher_is_more_anomalous` trong config/detection.yaml).
  - Không gian đặc trưng: log1p(max(x, 0)) — cùng phép biến đổi với K8 compute_train_feature_stats.
  - Ngưỡng = phân vị `score_quantile` của điểm trên chính tập Train (đã lọc sạch alert bởi splitter).
    Vì Train sạch, ngưỡng 0.99 nghĩa là chấp nhận khoảng 1% cửa sổ bình thường bị gắn cờ.
    `contamination` của sklearn KHÔNG ảnh hưởng score_samples, chỉ dùng khi score_quantile=None.
  - Cửa sổ rỗng (f_n_logs == 0, có do fill_empty=True; BGL ~76% cửa sổ): bỏ khi fit, khi chấm trả
    score = 0 và y_pred = 0. Mất dữ liệu / im lặng là việc của luật riêng, không phải của IF.
  - KHÔNG BAO GIỜ dùng cột nhãn (y, gt_*) làm đặc trưng.

Giải thích cảnh báo (H8):
  - explain_row()/explain(): top-K đặc trưng lệch mạnh nhất so với Train (z trên log1p, dùng K8
    build_feature_deviation_details với train_stats_), kèm đặc trưng gần hằng số bị phá vỡ.
  - to_alerts(): predict + explain + AlertFactory -> AlertRecord có evidence đúng docs/evidence_schema.md.
  - z-score chỉ cho biết đặc trưng nào khác Train nhiều nhất; nó KHÔNG phải phân rã đóng góp của
    từng đặc trưng vào điểm IF (IF không cộng tuyến tính). Đây là bằng chứng để kỹ sư kiểm tra.
"""

from __future__ import annotations

import json
import math
import os
import warnings
from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import joblib
import numpy as np
import pandas as pd
import sklearn
import yaml
from sklearn.ensemble import IsolationForest

from src.alert.evidence import build_feature_deviation_details

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DEFAULT_DETECTION_CONFIG = os.path.join(PROJECT_ROOT, "config", "detection.yaml")
DEFAULT_EXPERIMENT_CONFIG = os.path.join(PROJECT_ROOT, "config", "experiment.yaml")

MODEL_FILE = "isolation_forest.joblib"
MANIFEST_FILE = "manifest.json"
FORBIDDEN_PREFIXES = ("gt_", "ts_")
FORBIDDEN_NAMES = frozenset({"y", "label", "is_anomaly", "ts_epoch", "ts_utc", "source"})


def load_feature_list(experiment_config: str = DEFAULT_EXPERIMENT_CONFIG) -> List[str]:
    """Danh sách đặc trưng Bộ A khai báo trong config/experiment.yaml (data.features)."""
    with open(experiment_config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    feats = (cfg.get("data") or {}).get("features") or []
    if not feats:
        raise ValueError(f"Không tìm thấy data.features trong {experiment_config}")
    return [str(c) for c in feats]


def _log_space(values: np.ndarray) -> np.ndarray:
    return np.log1p(np.maximum(values, 0.0))


def _require_int(value: Any, name: str, *, min_value: int) -> int:
    if isinstance(value, (bool, np.bool_, np.timedelta64)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} phải là số nguyên >= {min_value}, nhận {value!r}")
    out = int(value)
    if out < min_value:
        raise ValueError(f"{name} phải là số nguyên >= {min_value}, nhận {value!r}")
    return out


def _require_finite_float(value: Any, name: str) -> float:
    if isinstance(value, (bool, np.bool_, np.timedelta64)) or not isinstance(
        value, (int, float, np.integer, np.floating)
    ):
        raise ValueError(f"{name} phải là số thực hữu hạn, nhận {value!r}")
    try:
        out = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} phải là số thực hữu hạn, nhận {value!r}") from exc
    if not math.isfinite(out):
        raise ValueError(f"{name} phải là số thực hữu hạn, nhận {value!r}")
    return out


class IsolationForestModel:
    """Isolation Forest + ngưỡng phân vị + chính sách cửa sổ rỗng + lưu/nạp mô hình."""

    def __init__(
        self,
        features: Sequence[str],
        n_estimators: int = 100,
        contamination: float = 0.01,
        score_quantile: Optional[float] = 0.99,
        max_samples: Any = "auto",
        random_state: int = 42,
        skip_empty: bool = True,
        empty_col: str = "f_n_logs",
        version: str = "if_bgl_v1.0",
        min_train_rows: int = 50,
        window_sec: int = 300,
    ):
        features = [str(c) for c in features]
        if not features:
            raise ValueError("features không được rỗng")
        bad = [c for c in features if c in FORBIDDEN_NAMES or c.startswith(FORBIDDEN_PREFIXES)]
        if bad:
            raise ValueError(f"Không được dùng cột nhãn/định danh làm đặc trưng: {bad}")
        if len(set(features)) != len(features):
            raise ValueError("features bị trùng tên")
        score_quantile_f = None if score_quantile is None else _require_finite_float(score_quantile, "score_quantile")
        if score_quantile_f is not None and not (0.0 < score_quantile_f < 1.0):
            raise ValueError("score_quantile phải nằm trong (0, 1)")
        contamination_f = _require_finite_float(contamination, "contamination")
        if not (0.0 < contamination_f <= 0.5):
            raise ValueError("contamination phải nằm trong (0, 0.5]")

        self.features: List[str] = features
        self.n_estimators = _require_int(n_estimators, "n_estimators", min_value=1)
        self.contamination = contamination_f
        self.score_quantile = score_quantile_f
        self.max_samples = max_samples
        self.random_state = _require_int(random_state, "random_state", min_value=0)
        self.skip_empty = bool(skip_empty)
        self.empty_col = str(empty_col)
        self.version = str(version)
        self.min_train_rows = _require_int(min_train_rows, "min_train_rows", min_value=1)
        self.window_sec = _require_int(window_sec, "window_sec", min_value=1)
        self._reset()

    # ------------------------------------------------------------------ cấu hình
    @classmethod
    def from_config(
        cls,
        features: Optional[Sequence[str]] = None,
        detection_config: str = DEFAULT_DETECTION_CONFIG,
        experiment_config: str = DEFAULT_EXPERIMENT_CONFIG,
        **overrides: Any,
    ) -> "IsolationForestModel":
        """Đọc tham số từ config/detection.yaml (isolation_forest, alert_engine và versions.if_version)."""
        with open(detection_config, "r", encoding="utf-8") as f:
            raw_det = yaml.safe_load(f)
        det = {} if raw_det is None else raw_det
        if not isinstance(det, dict):
            raise ValueError(f"File cấu hình detection không hợp lệ: {detection_config}")
        raw_ifc = det.get("isolation_forest")
        ifc = {} if raw_ifc is None else raw_ifc
        if not isinstance(ifc, dict):
            raise ValueError(f"Mục isolation_forest trong {detection_config} phải là mapping, nhận {raw_ifc!r}")
        raw_ver = det.get("versions")
        ver = {} if raw_ver is None else raw_ver
        if not isinstance(ver, dict):
            raise ValueError(f"Mục versions trong {detection_config} phải là mapping, nhận {raw_ver!r}")
        raw_ae = det.get("alert_engine")
        ae = {} if raw_ae is None else raw_ae
        if not isinstance(ae, dict):
            raise ValueError(f"Mục alert_engine trong {detection_config} phải là mapping, nhận {raw_ae!r}")
        params: Dict[str, Any] = {
            "n_estimators": ifc.get("n_estimators", 100),
            "contamination": ifc.get("contamination", 0.01),
            "score_quantile": ifc.get("score_quantile", 0.99),
            "random_state": ifc.get("random_state", 42),
            "version": ver.get("if_version", "if_bgl_v1.0"),
            "window_sec": ae.get("window_duration_sec", 300),
        }
        params.update(overrides)
        feats = list(features) if features is not None else load_feature_list(experiment_config)
        return cls(feats, **params)

    def get_params(self) -> Dict[str, Any]:
        return {
            "n_estimators": self.n_estimators,
            "contamination": self.contamination,
            "score_quantile": self.score_quantile,
            "max_samples": self.max_samples,
            "random_state": self.random_state,
            "skip_empty": self.skip_empty,
            "empty_col": self.empty_col,
            "version": self.version,
            "window_sec": _require_int(self.window_sec, "window_sec", min_value=1),
        }

    def _reset(self) -> None:
        self.model_: Optional[IsolationForest] = None
        self.threshold_: Optional[float] = None
        self.train_stats_: Dict[str, Tuple[float, float]] = {}
        self.n_train_: int = 0
        self.n_train_skipped_empty_: int = 0
        self.train_range_: Optional[Tuple[float, float]] = None

    @property
    def is_fitted(self) -> bool:
        return self.model_ is not None and self.threshold_ is not None

    # ------------------------------------------------------------------ dữ liệu
    @staticmethod
    def _to_finite(df: pd.DataFrame, cols: Sequence[str], stage: str) -> np.ndarray:
        """Ép kiểu số; chuỗi không phải số, NaN, +/-Inf -> ValueError (không âm thầm coi là 0/rỗng)."""
        X = df[list(cols)].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(X).all():
            bad = [c for i, c in enumerate(cols) if not np.isfinite(X[:, i]).all()]
            raise ValueError(f"{stage} chứa NaN/Inf hoặc giá trị không phải số ở cột: {bad}")
        return X

    def _prepare(self, df: pd.DataFrame, stage: str) -> Tuple[np.ndarray, np.ndarray]:
        """Kiểm tra dữ liệu TRƯỚC mọi bước lọc (đồng bộ _validate_dataframe của runner #95).

        - Thiếu cột đặc trưng -> KeyError, kể cả khi df rỗng hoặc toàn cửa sổ rỗng.
        - NaN/Inf/không phải số ở MỌI dòng (kể cả dòng f_n_logs == 0) -> ValueError.
        - Cột empty_col (khi skip_empty và cột tồn tại) cũng phải hữu hạn.
        Trả (X_log1p cho toàn bộ dòng, mask cửa sổ rỗng).
        """
        missing = [c for c in self.features if c not in df.columns]
        if missing:
            raise KeyError(f"Thiếu cột đặc trưng: {missing}")
        X = self._to_finite(df, self.features, stage)
        empty = np.zeros(len(df), dtype=bool)
        if self.skip_empty and self.empty_col in df.columns:
            n_logs = self._to_finite(df, [self.empty_col], stage)[:, 0]
            empty = n_logs <= 0
        return _log_space(X), empty

    # ------------------------------------------------------------------ học / chấm
    def fit(self, train_df: pd.DataFrame) -> "IsolationForestModel":
        """Học trên tập Train ĐÃ LỌC SẠCH (splitter clean_train_only). Reset trạng thái cũ."""
        self._reset()
        X_all, empty = self._prepare(train_df, "train_df")
        fit_df = train_df.loc[~empty]
        if len(fit_df) < self.min_train_rows:
            raise ValueError(
                f"Chỉ có {len(fit_df)} cửa sổ có log để học (cần >= {self.min_train_rows})"
            )
        X = X_all[~empty]
        model = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            max_samples=self.max_samples,
            random_state=self.random_state,
            n_jobs=-1,
        )
        model.fit(X)
        train_scores = -model.score_samples(X)
        q = self.score_quantile if self.score_quantile is not None else 1.0 - self.contamination
        self.model_ = model
        self.threshold_ = float(np.quantile(train_scores, q))
        # Thống kê Train (mean/std trên log1p) cho H8 — cùng định nghĩa với K8 build_top_features
        self.train_stats_ = {
            c: (float(X[:, i].mean()), float(X[:, i].std(ddof=0))) for i, c in enumerate(self.features)
        }
        self.n_train_ = int(len(fit_df))
        self.n_train_skipped_empty_ = int(empty.sum())
        if "ts_epoch" in fit_df.columns and len(fit_df):
            ts = pd.to_numeric(fit_df["ts_epoch"], errors="coerce")
            self.train_range_ = (float(ts.min()), float(ts.max()))
        return self

    def _score_with_mask(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        if not self.is_fitted:
            raise RuntimeError("Mô hình chưa được fit/nạp")
        X, empty = self._prepare(df, "df")  # kiểm tra cả khi df rỗng
        scores = np.zeros(len(df), dtype=float)
        if (~empty).any():
            scores[~empty] = -self.model_.score_samples(X[~empty])
        return scores, empty

    def score(self, df: pd.DataFrame) -> np.ndarray:
        """Điểm bất thường (cao = lạ). Cửa sổ rỗng = 0.0 khi skip_empty."""
        return self._score_with_mask(df)[0]

    def predict(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Trả (y_pred, score) giống BaseDetector của runner.

        y_pred = score > ngưỡng (bất đẳng thức CHẶT, khớp quy ước sklearn decision_function < 0):
        nếu Train toàn cửa sổ giống hệt nhau thì ngưỡng = điểm chung đó và cửa sổ bình thường
        giống hệt KHÔNG bị gắn cờ. Cửa sổ rỗng luôn 0.
        """
        scores, empty = self._score_with_mask(df)
        y_pred = (scores > self.threshold_).astype(int)
        y_pred[empty] = 0
        return y_pred, scores

    # ------------------------------------------------------------------ giải thích (H8)
    def _check_explainable(self) -> None:
        """Điều kiện chung để sinh bằng chứng: đã fit và có thống kê Train."""
        if not self.is_fitted:
            raise RuntimeError("Mô hình chưa được fit/nạp")
        if not self.train_stats_:
            raise RuntimeError("Thiếu train_stats_ (mô hình nạp từ manifest cũ?) — cần fit lại")

    def explain_row(self, window_features: Mapping[str, Any], top_k: int = 3) -> Dict[str, Any]:
        """
        Bằng chứng cho MỘT cửa sổ: phần detector_detail bổ sung theo docs/evidence_schema.md.
        Trả {method, detector_version, score_quantile, contamination, top_features, constant_break_features}.
        Không tính score/threshold ở đây (AlertFactory nhận riêng) để không chấm lại từng dòng.
        """
        if isinstance(top_k, bool) or not isinstance(top_k, (int, np.integer)) or top_k < 1:
            raise ValueError(f"top_k phải là số nguyên >= 1, nhận {top_k!r}")
        self._check_explainable()
        details = build_feature_deviation_details(window_features, self.train_stats_, top_k=top_k, use_log1p=True)
        return {
            "method": "isolation_forest",
            "detector_version": self.version,
            "score_quantile": self.score_quantile,
            "contamination": self.contamination,
            **details,
        }

    def explain(
        self, df: pd.DataFrame, y_pred: Optional[Sequence[int]] = None, top_k: int = 3
    ) -> List[Optional[Dict[str, Any]]]:
        """
        Bằng chứng cho từng dòng của df (cùng thứ tự). Dòng không bị gắn cờ -> None.
        Dùng trực tiếp làm extra_details_per_row của AlertFactory.from_detector_predictions().
        """
        # Kiểm tra trước, kể cả khi y_pred truyền vào toàn 0: lỗi phải giống predict()/explain_row().
        self._check_explainable()
        missing = [c for c in self.features if c not in df.columns]
        if missing:
            raise KeyError(f"df thiếu cột đặc trưng: {missing}")
        if y_pred is None:
            y_pred = self.predict(df)[0]
        y_arr = np.asarray(y_pred)
        if y_arr.ndim != 1:
            raise ValueError(f"y_pred phải là mảng 1 chiều, nhận ndim={y_arr.ndim}")
        y_arr = y_arr.astype(int)
        if len(y_arr) != len(df):
            raise ValueError(f"Độ dài y_pred ({len(y_arr)}) khác số dòng df ({len(df)})")
        out: List[Optional[Dict[str, Any]]] = [None] * len(df)
        flagged = np.flatnonzero(y_arr == 1)
        if len(flagged) == 0:
            return out
        # Chỉ đổi các dòng bị gắn cờ sang dict (vd 58 dòng thay vì 18.541 dòng Test).
        flagged_rows = df.iloc[flagged][self.features].to_dict(orient="records")
        for pos, row in zip(flagged, flagged_rows):
            out[int(pos)] = self.explain_row(row, top_k=top_k)
        return out

    def to_alerts(
        self,
        df: pd.DataFrame,
        factory: Any = None,
        source: str = "bgl",
        alert_type: str = "IF_MULTIVARIATE",
        detector: str = "Isolation_Forest",
        top_k: int = 3,
    ) -> List[Any]:
        """predict -> explain -> AlertFactory: danh sách AlertRecord cho các cửa sổ bị gắn cờ."""
        from src.alert.alert_factory import AlertFactory  # nạp muộn: chỉ cần khi sinh alert

        y_pred, scores = self.predict(df)
        details = self.explain(df, y_pred, top_k=top_k)
        factory = factory or AlertFactory()
        return factory.from_detector_predictions(
            df, y_pred, scores, detector=detector, alert_type=alert_type,
            threshold=float(self.threshold_), source=source, extra_details_per_row=details,
        )

    # ------------------------------------------------------------------ lưu / nạp
    def manifest(self) -> Dict[str, Any]:
        if not self.is_fitted:
            raise RuntimeError("Mô hình chưa được fit")
        params = self.get_params()
        return {
            "detector": "Isolation_Forest",
            "if_version": self.version,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sklearn_version": sklearn.__version__,
            "feature_names": self.features,
            "feature_space": "log1p(max(x,0))",
            "score_convention": "higher_is_more_anomalous",
            "threshold": self.threshold_,
            "window_sec": params["window_sec"],
            "params": params,
            "n_train_windows": self.n_train_,
            "n_train_skipped_empty": self.n_train_skipped_empty_,
            "train_range_epoch": list(self.train_range_) if self.train_range_ else None,
            "train_stats_log1p": {k: list(v) for k, v in self.train_stats_.items()},
        }

    def save(self, out_dir: str) -> Dict[str, str]:
        """Lưu model + manifest. Kiểm tra is_fitted TRƯỚC khi chạm đĩa; ghi file tạm rồi os.replace
        để lỗi giữa chừng không làm hỏng artifact cũ."""
        manifest_data = self.manifest()  # RuntimeError nếu chưa fit -> chưa ghi gì
        os.makedirs(out_dir, exist_ok=True)
        model_path = os.path.join(out_dir, MODEL_FILE)
        manifest_path = os.path.join(out_dir, MANIFEST_FILE)
        tmp_model, tmp_manifest = model_path + ".tmp", manifest_path + ".tmp"
        try:
            joblib.dump(self.model_, tmp_model)
            with open(tmp_manifest, "w", encoding="utf-8") as f:
                json.dump(manifest_data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_model, model_path)
            os.replace(tmp_manifest, manifest_path)
        finally:
            for t in (tmp_model, tmp_manifest):
                if os.path.exists(t):
                    try:
                        os.remove(t)
                    except OSError:
                        pass
        return {"model": model_path, "manifest": manifest_path}

    @classmethod
    def load(cls, in_dir: str) -> "IsolationForestModel":
        with open(os.path.join(in_dir, MANIFEST_FILE), "r", encoding="utf-8") as f:
            man = json.load(f)
        if man.get("sklearn_version") != sklearn.__version__:
            warnings.warn(
                f"Mô hình lưu bằng scikit-learn {man.get('sklearn_version')}, đang chạy "
                f"{sklearn.__version__}: kết quả có thể lệch, nên train lại.",
                RuntimeWarning,
            )
        params = dict(man["params"])
        if "window_sec" in man:
            top_win = _require_int(man["window_sec"], "window_sec", min_value=1)
            if "window_sec" in params:
                param_win = _require_int(params["window_sec"], "params.window_sec", min_value=1)
                if top_win != param_win:
                    raise ValueError(f"window_sec ({top_win}) không khớp params.window_sec ({param_win}).")
            params["window_sec"] = top_win
        obj = cls(man["feature_names"], **params)
        threshold = _require_finite_float(man["threshold"], "threshold")
        obj.model_ = joblib.load(os.path.join(in_dir, MODEL_FILE))
        obj.threshold_ = threshold
        obj.train_stats_ = {k: (float(v[0]), float(v[1])) for k, v in man["train_stats_log1p"].items()}
        obj.n_train_ = int(man.get("n_train_windows", 0))
        obj.n_train_skipped_empty_ = int(man.get("n_train_skipped_empty", 0))
        tr = man.get("train_range_epoch")
        obj.train_range_ = (float(tr[0]), float(tr[1])) if tr else None
        return obj
