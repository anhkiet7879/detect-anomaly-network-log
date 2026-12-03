"""
evidence.py — [K8] Công cụ khởi tạo, tính độ lệch đặc trưng (Top-K Features) và kiểm định Evidence JSON.
Đề tài N3.10: Phát hiện bất thường trong log và dữ liệu vận hành mạng

Khớp 100% với docs/evidence_schema.md (K8), docs/alert_schema.md (K3) và config/detection.yaml.
Cung cấp:
  1. `build_top_features()`: Tính độ lệch z-score từng đặc trưng so với phân phối tập Train
     để Huy (H8) và các detector đa chiều xuất chuẩn Top-3 đặc trưng gây bất thường.
  2. `build_evidence()`: Đóng gói cấu trúc 4 khối `window`, `features`, `detector_detail`, `context`.
  3. `validate_evidence()`: Kiểm định hợp đồng Evidence JSON (dùng cho unit test và kiểm thử Khang T4/T5).
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from src.alert.alert_factory import epoch_to_iso_utc

# Các cột ground-truth tuyệt đối không được xuất hiện trong evidence["features"] hoặc evidence["window"]
FORBIDDEN_FEATURE_PREFIXES: Tuple[str, ...] = ("gt_",)
FORBIDDEN_FEATURE_NAMES = frozenset({"y", "is_anomaly", "gt_is_alert", "gt_alert_type", "total_alerts_gt"})

REQUIRED_TOP_FEATURE_KEYS: Tuple[str, ...] = (
    "name",
    "value",
    "train_mean",
    "train_std",
    "z",
)


def compute_train_feature_stats(
    train_df: pd.DataFrame,
    feature_cols: Sequence[str],
    *,
    use_log1p: bool = True,
) -> Dict[str, Tuple[float, float]]:
    """
    Tính (mean, std) cho từng cột đặc trưng trên tập Train (chỉ gọi trong pha .fit()
    sau khi đã chia Temporal Split). Mặc định tính trên không gian log1p để đồng bộ với
    IsolationForestDetector và tránh lệch đuôi dài. Loại bỏ giá trị không hữu hạn (NaN/Inf).
    Trả về dict: {feature_name: (train_mean, train_std)}.
    """
    stats: Dict[str, Tuple[float, float]] = {}
    for col in feature_cols:
        if col not in train_df.columns:
            continue
        series = pd.to_numeric(train_df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(series) == 0:
            stats[col] = (0.0, 0.0)
        else:
            if use_log1p:
                series = np.log1p(np.maximum(series.to_numpy(dtype=float), 0.0))
                mean_val = float(np.mean(series))
                std_val = float(np.std(series, ddof=0))
            else:
                mean_val = float(series.mean())
                std_val = float(series.std(ddof=0))
            stats[col] = (mean_val, std_val)
    return stats


def build_top_features(
    window_features: Mapping[str, Any],
    train_stats: Mapping[str, Tuple[float, float]],
    top_k: int = 3,
    min_std: float = 1e-6,
    *,
    use_log1p: bool = True,
) -> List[Dict[str, Any]]:
    """
    Tính độ lệch chuẩn hóa (z-score) cho từng đặc trưng của cửa sổ bất thường so với tập Train
    và trích xuất Top-K đặc trưng lệch mạnh nhất (Hợp đồng K8 cho Huy – H8).

    Quy ước chống nổ z-score:
      - Mặc định tính z trên không gian log1p(x) (đồng bộ với IsolationForest).
      - Nếu train_std < min_std (đặc trưng hằng số trên Train): KHÔNG chia cho 1e-6;
        gán z = 0.0 và đánh dấu `is_constant_break = (|val_s - train_mean| > 1e-12)`.
    """
    if not math.isfinite(min_std) or min_std <= 0:
        raise ValueError(f"min_std phải là số hữu hạn dương, nhận được: {min_std}")
    if top_k <= 0:
        return []

    ranked: List[Tuple[float, Dict[str, Any]]] = []
    for name, (mean_val, std_val) in train_stats.items():
        if name not in window_features:
            continue
        if name in FORBIDDEN_FEATURE_NAMES or name.startswith(FORBIDDEN_FEATURE_PREFIXES):
            continue
        try:
            raw_val = float(window_features[name])
            mean_f = float(mean_val)
            std_f = float(std_val)
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(raw_val) and math.isfinite(mean_f) and math.isfinite(std_f)):
            continue

        val_s = math.log1p(max(raw_val, 0.0)) if use_log1p else raw_val
        std_f = max(0.0, std_f)
        diff = val_s - mean_f
        is_constant_break = False
        if std_f < min_std:
            z_val = 0.0
            if abs(diff) > 1e-12:
                is_constant_break = True
        else:
            z_val = diff / std_f

        if not math.isfinite(z_val):
            continue

        item: Dict[str, Any] = {
            "name": str(name),
            "value": round(raw_val, 4),
            "train_mean": round(mean_f, 4),
            "train_std": round(std_f, 4),
            "z": round(float(z_val), 4),
        }
        if is_constant_break:
            item["is_constant_break"] = True

        ranked.append((float(z_val), item))

    # Sắp xếp giảm dần theo độ lớn độ lệch |z| (đầy đủ độ chính xác), hòa thì theo tên cột
    ranked.sort(key=lambda pair: (-abs(pair[0]), pair[1]["name"]))
    return [item for _, item in ranked[:top_k]]


def build_evidence(
    ts_epoch: int,
    features: Mapping[str, Any],
    method: str,
    detector_version: str,
    score: float,
    threshold: float,
    duration_sec: int = 300,
    total_alerts_gt: Optional[int] = None,
    severity_rule: Optional[str] = None,
    top_features: Optional[Sequence[Mapping[str, Any]]] = None,
    extra_detector_detail: Optional[Mapping[str, Any]] = None,
    context: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Đóng gói khối Evidence JSON chuẩn 4 phần theo docs/evidence_schema.md (K8).
    Tự động lọc bỏ các trường nhãn đáp án nếu vô tình truyền vào `features`.
    """
    ts_int = int(ts_epoch)
    clean_features: Dict[str, Any] = {}
    for k, v in features.items():
        ks = str(k)
        if ks in FORBIDDEN_FEATURE_NAMES or ks.startswith(FORBIDDEN_FEATURE_PREFIXES):
            continue
        if isinstance(v, bool):
            clean_features[ks] = v
        elif isinstance(v, (int, np.integer)):
            clean_features[ks] = int(v)
        elif isinstance(v, (float, np.floating)):
            fv = float(v)
            clean_features[ks] = 0.0 if not math.isfinite(fv) else fv
        else:
            clean_features[ks] = v

    window_block: Dict[str, Any] = {
        "ts_epoch": ts_int,
        "ts_utc": epoch_to_iso_utc(ts_int),
        "duration_sec": int(duration_sec),
        "total_logs": int(clean_features.get("f_n_logs", 0)),
    }

    detail_block: Dict[str, Any] = {
        "method": str(method),
        "detector_version": str(detector_version),
        "score": float(score),
        "threshold": float(threshold),
    }
    if severity_rule:
        detail_block["severity_rule"] = str(severity_rule)
    if top_features is not None:
        clean_top: List[Dict[str, Any]] = []
        for item in top_features:
            item_name = str(item.get("name", ""))
            if item_name in FORBIDDEN_FEATURE_NAMES or item_name.startswith(FORBIDDEN_FEATURE_PREFIXES):
                continue
            clean_top.append(dict(item))
        detail_block["top_features"] = clean_top
    if extra_detector_detail:
        reserved_keys = {"method", "detector_version", "score", "threshold", "severity_rule", "top_features"}
        for ek, ev_val in extra_detector_detail.items():
            eks = str(ek)
            if eks in reserved_keys:
                continue
            if eks in FORBIDDEN_FEATURE_NAMES or eks.startswith(FORBIDDEN_FEATURE_PREFIXES):
                continue
            detail_block[eks] = ev_val

    return {
        "window": window_block,
        "features": clean_features,
        "detector_detail": detail_block,
        "context": dict(context) if context else {},
    }


def validate_evidence(evidence: Mapping[str, Any]) -> Tuple[bool, List[str]]:
    """
    Kiểm định tính hợp lệ của một khối Evidence JSON theo chuẩn K8.
    Trả về: (is_valid, errors).
    """
    errors: List[str] = []
    if not isinstance(evidence, Mapping):
        return False, ["Evidence phải là dict/object JSON"]

    # 1. Kiểm tra 3 khối bắt buộc
    for block in ("window", "features", "detector_detail"):
        if block not in evidence or not isinstance(evidence[block], Mapping):
            errors.append(f"Thiếu hoặc sai kiểu khối bắt buộc '{block}'")

    if errors:
        return False, errors

    # 2. Kiểm tra khối window
    win = evidence["window"]
    for key in ("ts_epoch", "ts_utc", "duration_sec", "total_logs"):
        if key not in win:
            errors.append(f"window thiếu trường bắt buộc '{key}'")
    if "ts_utc" in win:
        ts_utc = win["ts_utc"]
        if not isinstance(ts_utc, str) or not ts_utc.endswith("Z"):
            errors.append("window.ts_utc phải là chuỗi ISO 8601 UTC kết thúc bằng 'Z'")
        else:
            try:
                datetime.fromisoformat(ts_utc[:-1] + "+00:00")
            except ValueError:
                errors.append("window.ts_utc không đúng định dạng ISO 8601 UTC")
    if "ts_epoch" in win and (not isinstance(win["ts_epoch"], int) or isinstance(win["ts_epoch"], bool) or win["ts_epoch"] < 0):
        errors.append("window.ts_epoch phải là số nguyên không âm")
    if "total_logs" in win and (not isinstance(win["total_logs"], int) or isinstance(win["total_logs"], bool) or win["total_logs"] < 0):
        errors.append("window.total_logs phải là số nguyên không âm")
    if "duration_sec" in win and (not isinstance(win["duration_sec"], int) or isinstance(win["duration_sec"], bool) or win["duration_sec"] <= 0):
        errors.append("window.duration_sec phải là số nguyên dương")

    # 3. Kiểm tra khối features (Zero Data Leakage & không chứa NaN/Inf cho PostgreSQL JSONB)
    feats = evidence["features"]
    for k, v in feats.items():
        ks = str(k)
        if ks in FORBIDDEN_FEATURE_NAMES or ks.startswith(FORBIDDEN_FEATURE_PREFIXES):
            errors.append(f"Rò rỉ nhãn đáp án trong evidence.features: '{ks}'")
        elif isinstance(v, (float, np.floating)) and not math.isfinite(float(v)):
            errors.append(f"evidence.features['{ks}'] chứa giá trị không hữu hạn (NaN/Inf)")
    if "total_alerts_gt" in win:
        errors.append("Rò rỉ nhãn đáp án trong evidence.window: 'total_alerts_gt'")

    # 4. Kiểm tra khối detector_detail
    det = evidence["detector_detail"]
    for key in ("method", "detector_version", "score", "threshold"):
        if key not in det:
            errors.append(f"detector_detail thiếu trường bắt buộc '{key}'")
    for skey in ("method", "detector_version"):
        if skey in det and (not isinstance(det[skey], str) or not det[skey].strip()):
            errors.append(f"detector_detail.{skey} phải là chuỗi khác rỗng")
    for nkey in ("score", "threshold"):
        if nkey in det:
            nval = det[nkey]
            if isinstance(nval, bool) or not isinstance(nval, (int, float)) or not math.isfinite(float(nval)):
                errors.append(f"detector_detail.{nkey} phải là số hữu hạn")
    for dk in det.keys():
        dks = str(dk)
        if dks in FORBIDDEN_FEATURE_NAMES or dks.startswith(FORBIDDEN_FEATURE_PREFIXES):
            errors.append(f"Rò rỉ nhãn đáp án trong detector_detail: '{dks}'")

    if det.get("method") == "isolation_forest" and not det.get("top_features"):
        errors.append("detector_detail.top_features bắt buộc đối với isolation_forest")

    if "top_features" in det:
        tf = det["top_features"]
        if not isinstance(tf, list):
            errors.append("detector_detail.top_features phải là list")
        else:
            for idx, item in enumerate(tf):
                if not isinstance(item, Mapping):
                    errors.append(f"detector_detail.top_features[{idx}] phải là dict")
                    continue
                for rk in REQUIRED_TOP_FEATURE_KEYS:
                    if rk not in item:
                        errors.append(f"detector_detail.top_features[{idx}] thiếu khóa '{rk}'")
                item_name = str(item.get("name", ""))
                if item_name in FORBIDDEN_FEATURE_NAMES or item_name.startswith(FORBIDDEN_FEATURE_PREFIXES):
                    errors.append(f"Rò rỉ nhãn đáp án trong top_features[{idx}]: '{item_name}'")
                for num_k in ("value", "train_mean", "train_std", "z"):
                    if num_k in item:
                        nv = item[num_k]
                        if isinstance(nv, bool) or not isinstance(nv, (int, float)) or not math.isfinite(float(nv)):
                            errors.append(f"detector_detail.top_features[{idx}].{num_k} phải là số hữu hạn")

    # 5. Kiểm tra khối context (nếu có)
    if "context" in evidence and not isinstance(evidence["context"], Mapping):
        errors.append("evidence.context phải là dict")

    # 6. Kiểm tra khối deduplication (nếu có)
    if "deduplication" in evidence:
        dd = evidence["deduplication"]
        if not isinstance(dd, Mapping):
            errors.append("evidence.deduplication phải là dict")
        else:
            for rk in ("occurrence_count", "first_ts_epoch", "last_ts_epoch", "duration_sec"):
                if rk not in dd:
                    errors.append(f"evidence.deduplication thiếu trường '{rk}'")

    return len(errors) == 0, errors
