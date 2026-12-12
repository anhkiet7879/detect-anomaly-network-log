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

from src.alert.alert_factory import (
    FORBIDDEN_FEATURE_NAMES,
    FORBIDDEN_FEATURE_PREFIXES,
    epoch_to_iso_utc,
    normalize_evidence_features,
)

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


def build_feature_deviation_details(
    window_features: Mapping[str, Any],
    train_stats: Mapping[str, Tuple[float, float]],
    top_k: int = 3,
    min_std: float = 1e-6,
    *,
    use_log1p: bool = True,
) -> Dict[str, List[Dict[str, Any]]]:
    """Tạo detector_detail cho H8, giữ mọi feature gần hằng số có thay đổi."""
    ranked = build_top_features(
        window_features, train_stats, len(train_stats), min_std, use_log1p=use_log1p
    )
    top_features = []
    constant_break_features = []
    for item in ranked:
        if item.get("is_constant_break"):
            constant_break_features.append(item)
        elif len(top_features) < top_k:
            top_features.append(item)
    return {"top_features": top_features, "constant_break_features": constant_break_features}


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
    *,
    constant_break_features: Optional[Sequence[Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Đóng gói khối Evidence JSON chuẩn 4 phần theo docs/evidence_schema.md (K8).
    Tự động lọc bỏ các trường nhãn đáp án nếu vô tình truyền vào `features`.
    Giữ tham số total_alerts_gt để tương thích lời gọi cũ. Nhãn chỉ dùng khi đánh giá offline.
    """
    ts_int = int(ts_epoch)
    clean_features = normalize_evidence_features(features)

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
    feature_lists = {"top_features": top_features, "constant_break_features": constant_break_features}
    for key, items in feature_lists.items():
        if items is None:
            continue
        clean_items = []
        for item in items:
            item_name = str(item.get("name", ""))
            if item_name in FORBIDDEN_FEATURE_NAMES or item_name.startswith(FORBIDDEN_FEATURE_PREFIXES):
                continue
            clean_items.append(dict(item))
        detail_block[key] = clean_items
    if extra_detector_detail:
        reserved_keys = {"method", "detector_version", "score", "threshold", "severity_rule", *feature_lists}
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

    if det.get("method") == "isolation_forest" and not (det.get("top_features") or det.get("constant_break_features")):
        errors.append("isolation_forest cần ít nhất một mục trong top_features hoặc constant_break_features")

    for key in ("top_features", "constant_break_features"):
        if key not in det:
            continue
        items = det[key]
        if not isinstance(items, list):
            errors.append(f"detector_detail.{key} phải là list")
            continue
        for idx, item in enumerate(items):
            path = f"detector_detail.{key}[{idx}]"
            if not isinstance(item, Mapping):
                errors.append(f"{path} phải là dict")
                continue
            for field in REQUIRED_TOP_FEATURE_KEYS:
                if field not in item:
                    errors.append(f"{path} thiếu khóa '{field}'")
            item_name = str(item.get("name", ""))
            if item_name in FORBIDDEN_FEATURE_NAMES or item_name.startswith(FORBIDDEN_FEATURE_PREFIXES):
                errors.append(f"Rò rỉ nhãn đáp án trong {path}: '{item_name}'")
            for field in ("value", "train_mean", "train_std", "z"):
                if field in item:
                    value = item[field]
                    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                        errors.append(f"{path}.{field} phải là số hữu hạn")
            if key == "constant_break_features" and (item.get("is_constant_break") is not True or item.get("z") != 0):
                errors.append(f"{path} cần is_constant_break=true và z=0")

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
