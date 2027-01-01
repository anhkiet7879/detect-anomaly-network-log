"""
model_bundle.py — Đóng gói & nạp mô hình đóng băng cho pipeline BGL (Task K11–K14).

Thành phần trong thư mục bundle (vd: `models/bgl/`):
  - `bundle_manifest.json`   metadata (win_sec, rare_max, components, train_counts, versions)
  - `drain3.ini`             bản sao cấu hình Drain3 dùng lúc fit
  - `drain3_state.bin`       snapshot Drain3 chuẩn FilePersistence (không pickle chéo phiên bản)
  - `zscore_baseline.json`   tham số Baseline Z-Score (feature_col, threshold, median_, mad_)
  - `isolation_forest.joblib` + `manifest.json`  artifact IsolationForestModel (H7/H8)
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import stat
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import yaml
from drain3.file_persistence import FilePersistence

from src.alert.alert_factory import FORBIDDEN_FEATURE_NAMES, FORBIDDEN_FEATURE_PREFIXES
from src.evaluation.runner import ZScoreBaselineDetector, _DetectionConfigLoader
from src.features.window_features import build_windows
from src.models.isolation_forest import (
    FORBIDDEN_NAMES,
    FORBIDDEN_PREFIXES,
    IsolationForestModel,
    load_feature_list,
)
from src.templates.log_template_extractor import LogTemplateExtractor

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DEFAULT_DRAIN3_CONFIG = os.path.join(PROJECT_ROOT, "config", "drain3.ini")
DEFAULT_DETECTION_CONFIG = os.path.join(PROJECT_ROOT, "config", "detection.yaml")
DEFAULT_EXPERIMENT_CONFIG = os.path.join(PROJECT_ROOT, "config", "experiment.yaml")

BUNDLE_MANIFEST_FILE = "bundle_manifest.json"
DRAIN3_STATE_FILE = "drain3_state.bin"
DRAIN3_CONFIG_FILE = "drain3.ini"
ZSCORE_FILE = "zscore_baseline.json"
BUNDLE_VERSION = "bgl_bundle_v1.0"
CURRENT_POINTER_FILE = "CURRENT"
VERSIONS_DIRNAME = "versions"
_VERSION_ID_RE = re.compile(r"^[A-Za-z0-9._-]+\Z")
_FLAT_BUNDLE_FILES = frozenset(
    {
        BUNDLE_MANIFEST_FILE,
        DRAIN3_CONFIG_FILE,
        DRAIN3_STATE_FILE,
        ZSCORE_FILE,
        "isolation_forest.joblib",
        "manifest.json",
    }
)
_ALLOWED_ROOT_ENTRIES = _FLAT_BUNDLE_FILES | {CURRENT_POINTER_FILE, VERSIONS_DIRNAME}
_STRICT_ISO_DATETIME_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?([Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)?\Z"
)
REQUIRED_LINE_COLUMNS: tuple[str, ...] = ("ts_epoch", "node", "component", "severity_raw", "message")
_ALL_FORBIDDEN_NAMES = frozenset(FORBIDDEN_NAMES) | frozenset(FORBIDDEN_FEATURE_NAMES)
_ALL_FORBIDDEN_PREFIXES = tuple(dict.fromkeys((*FORBIDDEN_PREFIXES, *FORBIDDEN_FEATURE_PREFIXES)))
VALID_FULL_SEARCH_STRATEGIES = frozenset({"never", "fallback", "always"})
MAX_EXACT_COUNT = 2**53
_MAX_EXACT_COUNT_DEC = Decimal(MAX_EXACT_COUNT)
MAX_VALID_TS_EPOCH = 32503680000  # 3000-01-01T00:00:00Z (an toàn cho datetime.fromtimestamp và < 2**53)
_MAX_VALID_TS_EPOCH_DEC = Decimal(MAX_VALID_TS_EPOCH)
MAX_FILLED_WINDOWS = 1_000_000
_EPOCH_UTC = datetime(1970, 1, 1, tzinfo=timezone.utc)
_RULE_DEFAULTS = {
    "fatal_min_count": 1,
    "new_template_min_lines": 1,
    "rare_template_burst_min": 10,
    "rare_template_train_max": 10,
}


def resolve_config_path(path: Optional[str | os.PathLike[str]], default_path: str) -> str:
    """Giải quyết đường dẫn cấu hình an toàn theo CWD/PROJECT_ROOT và chốt abspath."""
    raw = default_path if path is None else os.fspath(path)
    if not raw or os.path.isdir(raw):
        raise FileNotFoundError(f"Không tìm thấy file cấu hình: {path!r}")
    if os.path.isfile(raw):
        return os.path.abspath(raw)
    if not os.path.isabs(raw):
        candidate = os.path.join(PROJECT_ROOT, raw)
        if os.path.isfile(candidate):
            return os.path.abspath(candidate)
    raise FileNotFoundError(f"Không tìm thấy file cấu hình: {path!r}")


def _require_int(value: Any, name: str, *, min_value: int) -> int:
    if isinstance(value, (bool, np.bool_, np.timedelta64)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} phải là số nguyên >= {min_value}, nhận {value!r}")
    out = int(value)
    if out < min_value:
        raise ValueError(f"{name} phải là số nguyên >= {min_value}, nhận {value!r}")
    return out


def _require_finite_float(
    value: Any,
    name: str,
    *,
    min_value: Optional[float] = None,
    strictly_positive: bool = False,
) -> float:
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
    if strictly_positive and out <= 0:
        raise ValueError(f"{name} phải hữu hạn > 0, nhận {value!r}")
    if min_value is not None and out < min_value:
        raise ValueError(f"{name} phải hữu hạn >= {min_value}, nhận {value!r}")
    return out


def _read_detection_config(path: str) -> tuple[bytes, str]:
    """Hash the same bytes that supply the detector thresholds."""
    with open(path, "rb") as config:
        raw = config.read()
    return raw, hashlib.sha256(raw).hexdigest()


def _rule_threshold(value: Any, name: str) -> int:
    count = _require_int(value, name, min_value=1)
    if _require_finite_float(count, name) != count:
        raise ValueError(f"{name} vượt độ chính xác float64")
    return count


def _validate_rule_thresholds(rule: Mapping[str, int]) -> dict[str, int]:
    if not isinstance(rule, Mapping) or not _RULE_DEFAULTS.keys() <= rule.keys():
        raise ValueError(f"rule_thresholds phải chứa đủ các khóa {tuple(_RULE_DEFAULTS)}")
    return {key: _rule_threshold(rule[key], f"rule_thresholds.{key}") for key in _RULE_DEFAULTS}


def _normalize_source(value: Any, name: str = "source") -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} phải là chuỗi không rỗng, nhận {value!r}")
    return value.strip().lower()


def _validate_feature_col_name(col: Any, *, context: str) -> str:
    """Chặn tuyệt đối cột nhãn/định danh dùng làm đặc trưng Z-score (chống Data Leakage)."""
    if not isinstance(col, str) or not col.strip():
        raise ValueError(f"{context}: feature_col phải là chuỗi không rỗng, nhận {col!r}")
    name = col.strip()
    lower = name.lower()
    if (
        name in _ALL_FORBIDDEN_NAMES
        or lower in _ALL_FORBIDDEN_NAMES
        or name.startswith(_ALL_FORBIDDEN_PREFIXES)
        or lower.startswith(_ALL_FORBIDDEN_PREFIXES)
    ):
        raise ValueError(f"{context}: Không được dùng cột nhãn/định danh '{name}' làm cột đặc trưng/lọc cửa sổ.")
    return name


def _is_disallowed_dtype(target: Any, *, allow_datetime: bool = False) -> bool:
    return (
        pd.api.types.is_bool_dtype(target)
        or pd.api.types.is_timedelta64_dtype(target)
        or pd.api.types.is_complex_dtype(target)
        or (not allow_datetime and pd.api.types.is_datetime64_any_dtype(target))
    )


def _decimal_is_exact_int(d: Decimal) -> bool:
    tup = d.as_tuple()
    if not isinstance(tup.exponent, int):
        return False
    if tup.exponent >= 0:
        return True
    return all(dig == 0 for dig in tup.digits[tup.exponent:])


class _NonNumericSyntaxError(ValueError):
    """Đánh dấu phần tử không có cú pháp số (chỉ dùng để quyết định fallback datetime)."""


def _parse_exact_decimal(value: Any, col_name: str) -> Decimal:
    if (
        isinstance(value, (bool, np.bool_, complex, np.complexfloating, np.timedelta64, pd.Timedelta))
        or value is None
        or value is pd.NA
        or value is pd.NaT
    ):
        raise ValueError(f"Cột '{col_name}' chứa giá trị không hợp lệ: {value!r}.")
    if isinstance(value, (datetime, pd.Timestamp)):
        raise _NonNumericSyntaxError(f"Cột '{col_name}' không nhận kiểu datetime: {value!r}.")
    if isinstance(value, (int, np.integer)):
        d = Decimal(int(value))
    elif isinstance(value, Decimal):
        d = value
    elif isinstance(value, (float, np.floating)):
        fv = float(value)
        if not math.isfinite(fv):
            raise ValueError(f"Cột '{col_name}' chứa giá trị NaN/Inf.")
        d = Decimal.from_float(fv)
    elif isinstance(value, str):
        s = value.strip()
        if not s or "_" in s:
            raise _NonNumericSyntaxError(f"Cột '{col_name}' chứa chuỗi số không hợp lệ: {value!r}.")
        try:
            d = Decimal(s)
        except InvalidOperation as exc:
            raise _NonNumericSyntaxError(f"Cột '{col_name}' chứa chuỗi không phải số: {value!r}.") from exc
    else:
        raise ValueError(f"Cột '{col_name}' chứa kiểu dữ liệu không hỗ trợ: {type(value).__name__}.")
    if not d.is_finite():
        raise ValueError(f"Cột '{col_name}' chứa giá trị NaN/Inf.")
    return d


def _parse_strict_datetime_to_epoch_sec(
    value: Any,
    col_name: str,
    *,
    allow_fractional: bool,
) -> int:
    """Chỉ nhận datetime/Timestamp hoặc chuỗi ISO-8601 tuyệt đối có đủ ngày + giờ."""
    if isinstance(value, (bool, np.bool_)) or value is None or value is pd.NA or value is pd.NaT:
        raise ValueError(f"Cột '{col_name}' chứa giá trị không hợp lệ: {value!r}.")
    if isinstance(value, (datetime, pd.Timestamp)):
        if isinstance(value, pd.Timestamp) and pd.isna(value):
            raise ValueError(f"Cột '{col_name}' chứa NaT.")
        py_dt = value.to_pydatetime() if isinstance(value, pd.Timestamp) else value
        try:
            py_dt = py_dt.replace(tzinfo=timezone.utc) if py_dt.tzinfo is None else py_dt.astimezone(timezone.utc)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"Cột '{col_name}' chứa datetime không hợp lệ: {value!r}.") from exc
        delta = py_dt - _EPOCH_UTC
        sec = delta.days * 86400 + delta.seconds
        has_subsec = delta.microseconds > 0 or (isinstance(value, pd.Timestamp) and value.nanosecond > 0)
    elif isinstance(value, str):
        s = value.strip()
        m = _STRICT_ISO_DATETIME_RE.match(s)
        if m is None:
            raise ValueError(
                f"Cột '{col_name}' chỉ chấp nhận chuỗi ISO-8601 tuyệt đối "
                f"(YYYY-MM-DDTHH:MM:SS[Z|±HH:MM]), nhận {value!r}."
            )
        base = m.group(1).replace("t", "T")
        frac = m.group(2)
        tz_raw = m.group(3)
        tz_norm = "+00:00" if (tz_raw and tz_raw.upper() == "Z") else (tz_raw or "")
        try:
            py_dt = datetime.fromisoformat(f"{base}{tz_norm}")
            py_dt = py_dt.replace(tzinfo=timezone.utc) if py_dt.tzinfo is None else py_dt.astimezone(timezone.utc)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"Cột '{col_name}' chứa chuỗi ISO-8601 không hợp lệ: {value!r}.") from exc
        delta = py_dt - _EPOCH_UTC
        sec = delta.days * 86400 + delta.seconds
        has_subsec = bool(frac and any(ch != "0" for ch in frac))
    else:
        raise ValueError(f"Cột '{col_name}' không được trộn lẫn hoặc chứa giá trị không hợp lệ: {value!r}.")

    if sec < 0 or sec > MAX_VALID_TS_EPOCH or (sec == MAX_VALID_TS_EPOCH and has_subsec):
        raise ValueError(f"Cột '{col_name}' phải nằm trong khoảng [0, {MAX_VALID_TS_EPOCH}].")
    if not allow_fractional and has_subsec:
        raise ValueError(f"Cột '{col_name}' phải là số nguyên giây (không nhận phần thập phân).")
    return sec


def _datetime_series_to_epoch_int64(
    series: pd.Series,
    col_name: str,
    *,
    allow_fractional: bool,
) -> np.ndarray:
    if series.isna().any():
        raise ValueError(f"Cột '{col_name}' chứa NaT hoặc chuỗi thời gian không hợp lệ.")
    dt_utc = series.dt.tz_convert("UTC") if getattr(series.dt, "tz", None) is not None else series.dt.tz_localize("UTC")
    return np.array(
        [
            _parse_strict_datetime_to_epoch_sec(ts, col_name, allow_fractional=allow_fractional)
            for ts in dt_utc
        ],
        dtype=np.int64,
    )


def validate_epoch_series(
    series: pd.Series,
    col_name: str = "ts_epoch",
    *,
    allow_fractional: bool = False,
    allow_datetime: bool = False,
) -> np.ndarray:
    """Xác thực cột timestamp chính xác (không làm tròn float64 cho chuỗi/Decimal/datetime)."""
    if _is_disallowed_dtype(series, allow_datetime=allow_datetime):
        raise ValueError(f"Cột '{col_name}' có kiểu dữ liệu không hợp lệ ({series.dtype}).")
    if isinstance(series.dtype, pd.CategoricalDtype) and _is_disallowed_dtype(
        series.cat.categories, allow_datetime=allow_datetime
    ):
        raise ValueError(f"Cột '{col_name}' chứa category không hợp lệ.")
    if len(series) == 0:
        return np.array([], dtype=np.int64)

    if isinstance(series.dtype, np.dtype) and series.dtype.kind in ("i", "u"):
        if (series < 0).any() or (series > MAX_VALID_TS_EPOCH).any():
            raise ValueError(f"Cột '{col_name}' phải nằm trong khoảng [0, {MAX_VALID_TS_EPOCH}].")
        return series.to_numpy(dtype=np.int64)

    if pd.api.types.is_integer_dtype(series):
        if series.isna().any() or (series < 0).any() or (series > MAX_VALID_TS_EPOCH).any():
            raise ValueError(f"Cột '{col_name}' phải là số nguyên không thiếu trong [0, {MAX_VALID_TS_EPOCH}].")
        return series.to_numpy(dtype=np.int64)

    if isinstance(series.dtype, np.dtype) and series.dtype.kind == "f":
        vals = series.to_numpy(dtype=np.float64)
        if not np.isfinite(vals).all() or (vals < 0).any() or (vals > MAX_VALID_TS_EPOCH).any():
            raise ValueError(f"Cột '{col_name}' phải hữu hạn trong khoảng [0, {MAX_VALID_TS_EPOCH}].")
        if not allow_fractional and (vals != np.floor(vals)).any():
            raise ValueError(f"Cột '{col_name}' phải là số nguyên giây (không nhận phần thập phân).")
        return np.floor(vals).astype(np.int64)

    if allow_datetime and pd.api.types.is_datetime64_any_dtype(series):
        return _datetime_series_to_epoch_int64(series, col_name, allow_fractional=allow_fractional)

    raw_vals = series.tolist()
    decimals: List[Decimal] = []
    saw_non_numeric_syntax = False
    for v in raw_vals:
        try:
            decimals.append(_parse_exact_decimal(v, col_name))
        except _NonNumericSyntaxError:
            if not allow_datetime:
                raise
            if decimals:
                raise ValueError(f"Cột '{col_name}' không được trộn lẫn giá trị số và datetime.")
            saw_non_numeric_syntax = True
            break

    if saw_non_numeric_syntax:
        out_dt = [
            _parse_strict_datetime_to_epoch_sec(item, col_name, allow_fractional=allow_fractional)
            for item in raw_vals
        ]
        return np.array(out_dt, dtype=np.int64)

    out: List[int] = []
    for d in decimals:
        if d < 0 or d > _MAX_VALID_TS_EPOCH_DEC:
            raise ValueError(f"Cột '{col_name}' phải nằm trong khoảng [0, {MAX_VALID_TS_EPOCH}].")
        if not allow_fractional and not _decimal_is_exact_int(d):
            raise ValueError(f"Cột '{col_name}' phải là số nguyên giây (không nhận phần thập phân).")
        out.append(int(d))
    return np.array(out, dtype=np.int64)


def _check_window_span(ts_epochs: np.ndarray | pd.Series, win_sec: int, fill_empty: bool) -> None:
    if not fill_empty or len(ts_epochs) == 0:
        return
    ts_min = int(np.min(ts_epochs))
    ts_max = int(np.max(ts_epochs))
    min_win = ts_min - ts_min % win_sec
    max_win = ts_max - ts_max % win_sec
    n_windows = (max_win - min_win) // win_sec + 1
    if n_windows > MAX_FILLED_WINDOWS:
        raise ValueError(
            f"Khoảng thời gian yêu cầu tạo {n_windows} cửa sổ khi fill_empty=True "
            f"(vượt giới hạn an toàn {MAX_FILLED_WINDOWS})."
        )


def _write_json(path: str, payload: Mapping[str, Any]) -> None:
    raw = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
    with open(path, "wb") as f:
        f.write(raw)


def _validate_target_bundle_dir(target_dir: str) -> None:
    """Chặn ghi đè thư mục chứa dữ liệu ngoài phạm vi bundle (an toàn TOCTOU bằng os.lstat)."""
    try:
        st_target = os.lstat(target_dir)
    except FileNotFoundError:
        return
    if not stat.S_ISDIR(st_target.st_mode):
        raise NotADirectoryError(f"Đường dẫn đích không phải thư mục: {target_dir}")

    try:
        root_entries = os.listdir(target_dir)
    except FileNotFoundError:
        return
    for entry in root_entries:
        is_tmp_ptr_name = entry.startswith("CURRENT.") and entry.endswith(".tmp")
        if not is_tmp_ptr_name and entry not in _ALLOWED_ROOT_ENTRIES:
            raise ValueError(
                f"Thư mục đích '{target_dir}' chứa dữ liệu ngoài phạm vi bundle ('{entry}'); "
                "từ chối ghi đè để bảo vệ dữ liệu."
            )
        entry_path = os.path.join(target_dir, entry)
        try:
            st_entry = os.lstat(entry_path)
        except FileNotFoundError:
            continue
        if is_tmp_ptr_name:
            if not stat.S_ISREG(st_entry.st_mode):
                raise ValueError(
                    f"Thư mục đích '{target_dir}' chứa mục không phải file tạm hợp lệ ('{entry}')."
                )
        elif entry != VERSIONS_DIRNAME and stat.S_ISDIR(st_entry.st_mode):
            raise ValueError(
                f"Thư mục đích '{target_dir}' chứa thư mục xung đột tên artifact ('{entry}')."
            )

    versions_dir = os.path.join(target_dir, VERSIONS_DIRNAME)
    try:
        st_versions = os.lstat(versions_dir)
    except FileNotFoundError:
        return
    if not stat.S_ISDIR(st_versions.st_mode):
        raise NotADirectoryError(f"'{versions_dir}' phải là thư mục.")
    try:
        version_entries = os.listdir(versions_dir)
    except FileNotFoundError:
        return
    for v_entry in version_entries:
        if not v_entry.startswith(("v_", ".tmp_")):
            raise ValueError(
                f"Thư mục '{versions_dir}' chứa dữ liệu ngoài phạm vi bundle ('{v_entry}'); "
                "từ chối ghi đè để bảo vệ dữ liệu."
            )
        v_path = os.path.join(versions_dir, v_entry)
        try:
            st_v = os.lstat(v_path)
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(st_v.st_mode):
            raise ValueError(
                f"Thư mục '{versions_dir}' chứa dữ liệu ngoài phạm vi bundle ('{v_entry}'); "
                "từ chối ghi đè để bảo vệ dữ liệu."
            )


def _check_clean_train(train_lines_df: pd.DataFrame) -> None:
    """Chặn tuyệt đối dữ liệu có nhãn bất thường, mâu thuẫn hoặc NaN/NA trong tập Train."""
    for col in ("gt_is_alert", "y", "is_anomaly", "gt_alert_lines", "total_alerts_gt", "label"):
        if col not in train_lines_df.columns:
            continue
        vals = train_lines_df[col]
        if not isinstance(vals.dtype, pd.CategoricalDtype) and pd.api.types.is_bool_dtype(vals):
            has_dirty = bool(vals.isna().any() or vals.fillna(True).any())
        elif pd.api.types.is_integer_dtype(vals):
            has_dirty = bool(vals.isna().any() or (vals != 0).any())
        elif isinstance(vals.dtype, np.dtype) and vals.dtype.kind == "f":
            arr = vals.to_numpy(dtype=np.float64)
            has_dirty = bool(not np.isfinite(arr).all() or (arr != 0.0).any())
        else:
            has_dirty = False
            for v in vals.tolist():
                if isinstance(v, (bool, np.bool_)):
                    if bool(v):
                        has_dirty = True
                        break
                    continue
                try:
                    d = _parse_exact_decimal(v, col)
                except ValueError:
                    has_dirty = True
                    break
                if d != 0:
                    has_dirty = True
                    break
        if has_dirty:
            raise ValueError(
                f"Tập train chứa bản ghi bất thường hoặc giá trị rỗng ở cột '{col}' "
                "(vi phạm Zero Data Leakage / clean_train_only)."
            )
    if "gt_alert_type" in train_lines_df.columns:
        vals = train_lines_df["gt_alert_type"]
        if vals.isna().any() or any(
            not isinstance(v, str) or v.strip().upper() not in ("-", "NORMAL") for v in vals
        ):
            raise ValueError(
                "Tập train chứa bản ghi bất thường, rỗng hoặc sai kiểu ở cột 'gt_alert_type' "
                "(chỉ chấp nhận '-' hoặc 'NORMAL'; vi phạm Zero Data Leakage / clean_train_only)."
            )
    if "gt_alert_types" in train_lines_df.columns:
        vals = train_lines_df["gt_alert_types"]
        if vals.isna().any() or any(not isinstance(v, str) or v.strip() != "" for v in vals):
            raise ValueError(
                "Tập train chứa bản ghi bất thường hoặc sai kiểu ở cột 'gt_alert_types' "
                "(vi phạm Zero Data Leakage / clean_train_only)."
            )


def _normalize_text_column(series: pd.Series, default: str) -> pd.Series:
    """Chuẩn hóa cột chuỗi an toàn cả với dtype Categorical có giá trị thiếu."""
    return series.astype("object").where(series.notna(), default).astype(str)


def _validate_and_fill_gt_is_alert(series: pd.Series, inferred: np.ndarray) -> np.ndarray:
    """Chỉ suy ra nhãn bị thiếu; nhãn tường minh phải là 0 hoặc 1."""
    dtype = series.dtype
    value_dtype = dtype.categories.dtype if isinstance(dtype, pd.CategoricalDtype) else dtype
    if (
        pd.api.types.is_timedelta64_dtype(value_dtype)
        or pd.api.types.is_complex_dtype(value_dtype)
        or pd.api.types.is_datetime64_any_dtype(value_dtype)
    ):
        raise ValueError(f"Cột 'gt_is_alert' không nhận kiểu {value_dtype}.")
    if series.empty:
        return np.array([], dtype=np.int64)
    if dtype == np.dtype("bool"):
        return series.to_numpy(dtype=np.int64)

    invalid = "Cột 'gt_is_alert' chỉ nhận 0, 1 hoặc giá trị thiếu."
    if isinstance(dtype, np.dtype) and dtype.kind in ("i", "u"):
        values = series.to_numpy()
        if ((values != 0) & (values != 1)).any():
            raise ValueError(invalid)
        return values.astype(np.int64, copy=False)

    if isinstance(dtype, pd.BooleanDtype) or pd.api.types.is_integer_dtype(dtype) or pd.api.types.is_float_dtype(dtype):
        present = ~series.isna().to_numpy()
        valid = series[present]
        if pd.api.types.is_float_dtype(dtype):
            if not np.isfinite(valid).all() or ((valid != 0.0) & (valid != 1.0)).any():
                raise ValueError(invalid)
        elif not isinstance(dtype, pd.BooleanDtype) and ((valid != 0) & (valid != 1)).any():
            raise ValueError(invalid)
        out = inferred.copy()
        out[present] = valid.to_numpy(dtype=np.int64)
        return out

    out = np.empty(len(series), dtype=np.int64)
    for i, v in enumerate(series.tolist()):
        if v is None or v is pd.NA or (isinstance(v, (float, np.floating)) and math.isnan(float(v))):
            out[i] = int(inferred[i])
        elif isinstance(v, (bool, np.bool_)):
            out[i] = int(v)
        else:
            d = _parse_exact_decimal(v, "gt_is_alert")
            if d not in (0, 1):
                raise ValueError(invalid)
            out[i] = int(d)
    return out


def _prepare_lines_frame(lines_df: pd.DataFrame, *, include_gt: bool) -> pd.DataFrame:
    """Chuẩn hóa cột log thô cho build_windows mà không sửa DataFrame đầu vào."""
    if lines_df.columns.has_duplicates:
        raise ValueError("DataFrame log đầu vào chứa tên cột trùng lặp.")
    missing = [col for col in REQUIRED_LINE_COLUMNS if col not in lines_df.columns]
    if missing:
        raise KeyError(f"Thiếu cột log bắt buộc: {missing}")

    work = lines_df.reset_index(drop=True).copy()
    if include_gt:
        has_gt_alert_type = "gt_alert_type" in work.columns
        if has_gt_alert_type:
            work["gt_alert_type"] = _normalize_text_column(work["gt_alert_type"], "-")
        else:
            work["gt_alert_type"] = "-"
        if has_gt_alert_type and len(work) > 0:
            inferred = (
                ~work["gt_alert_type"].str.strip().str.upper().isin({"", "-", "NORMAL"})
            ).to_numpy(dtype=np.int64)
        else:
            inferred = np.zeros(len(work), dtype=np.int64)
        if "gt_is_alert" in work.columns:
            work["gt_is_alert"] = _validate_and_fill_gt_is_alert(work["gt_is_alert"], inferred)
        else:
            work["gt_is_alert"] = inferred
    else:
        work["gt_is_alert"] = np.int64(0)
        work["gt_alert_type"] = "-"

    if len(work) == 0:
        work["ts_epoch"] = pd.Series(dtype="int64")
        return work

    work["ts_epoch"] = validate_epoch_series(
        work["ts_epoch"],
        "ts_epoch",
        allow_fractional=True,
        allow_datetime=True,
    )
    work["message"] = _normalize_text_column(work["message"], "")
    work["node"] = _normalize_text_column(work["node"], "UNKNOWN")
    work["component"] = _normalize_text_column(work["component"], "UNKNOWN")
    work["severity_raw"] = _normalize_text_column(work["severity_raw"], "UNKNOWN")
    return work


class BGLModelBundle:
    """Gói mô hình đóng băng (Drain3 + Z-score + Isolation Forest) dùng cho inference."""

    def __init__(
        self,
        *,
        extractor: LogTemplateExtractor,
        zscore_detector: ZScoreBaselineDetector,
        if_model: IsolationForestModel,
        components: Sequence[str],
        train_counts: Mapping[int, int],
        win_sec: int,
        rare_max: int,
        versions: Optional[Mapping[str, str]] = None,
        source: str = "bgl",
        drain_config_bytes: Optional[bytes] = None,
        train_range_epoch: Optional[Sequence[int]] = None,
        n_train_lines: Optional[int] = None,
        n_train_windows: Optional[int] = None,
        rule_thresholds: Optional[Mapping[str, int]] = None,
        dedup_window_minutes: Optional[int] = None,
        detection_config_sha256: Optional[str] = None,
    ) -> None:
        _validate_feature_col_name(
            zscore_detector.feature_col,
            context="BGLModelBundle.__init__ (zscore.feature_col)",
        )
        _validate_feature_col_name(
            if_model.empty_col,
            context="BGLModelBundle.__init__ (if_model.empty_col)",
        )
        for feat in if_model.features:
            _validate_feature_col_name(feat, context="BGLModelBundle.__init__ (if_model.features)")
        win_sec_i = _require_int(win_sec, "win_sec", min_value=1)
        if_win_sec = _require_int(if_model.window_sec, "if_model.window_sec", min_value=1)
        if if_win_sec != win_sec_i:
            raise ValueError(f"if_model.window_sec ({if_win_sec}) không khớp win_sec ({win_sec_i}).")
        rare_max_i = _require_int(rare_max, "rare_max", min_value=1)
        if rule_thresholds is not None:
            rule_thresholds = _validate_rule_thresholds(rule_thresholds)
            if rule_thresholds["rare_template_train_max"] != rare_max_i:
                raise ValueError("rule_thresholds.rare_template_train_max không khớp rare_max")
        if dedup_window_minutes is not None:
            dedup_window_minutes = _require_int(dedup_window_minutes, "dedup_window_minutes", min_value=0)
        if detection_config_sha256 is not None:
            if not isinstance(detection_config_sha256, str):
                raise ValueError("detection_config_sha256 phải là chuỗi hex SHA-256")
            detection_config_sha256 = detection_config_sha256.strip().lower()
            if not re.fullmatch(r"[0-9a-f]{64}", detection_config_sha256):
                raise ValueError("detection_config_sha256 phải gồm 64 ký tự hex")
        if isinstance(components, (str, bytes, Mapping)) or not isinstance(components, Sequence):
            raise ValueError(f"components phải là danh sách chuỗi (không phải str/bytes/dict), nhận {type(components).__name__}")
        if not isinstance(train_counts, Mapping):
            raise ValueError(f"train_counts phải là mapping, nhận {type(train_counts).__name__}")
        parsed_train_counts: Dict[int, int] = {}
        for k, v in train_counts.items():
            if isinstance(k, (bool, np.bool_)):
                raise ValueError(f"train_counts key không được là bool: {k!r}")
            k_int = int(k)
            if k_int < 0:
                raise ValueError(f"train_counts key phải >= 0, nhận {k!r}")
            parsed_train_counts[k_int] = _require_int(v, f"train_counts[{k!r}]", min_value=0)
        if if_model.is_fitted:
            _require_finite_float(if_model.threshold_, "if_model.threshold_")
        self.extractor = extractor
        self.zscore_detector = zscore_detector
        self.if_model = if_model
        self.components: List[str] = [str(c) for c in components]
        self.train_counts: Dict[int, int] = parsed_train_counts
        self.win_sec = win_sec_i
        self.rare_max = rare_max_i
        self.rule_thresholds = rule_thresholds
        self.dedup_window_minutes = dedup_window_minutes
        self.detection_config_sha256 = detection_config_sha256
        self.versions: Dict[str, str] = dict(versions) if versions else {}
        self.source = _normalize_source(source)
        if train_range_epoch is None:
            self.train_range_epoch: Optional[Tuple[int, int]] = None
        else:
            if (
                isinstance(train_range_epoch, (str, bytes, Mapping))
                or not isinstance(train_range_epoch, Sequence)
                or len(train_range_epoch) != 2
            ):
                raise ValueError(f"train_range_epoch phải gồm đúng 2 số nguyên epoch, nhận {train_range_epoch!r}")
            tr_start = _require_int(train_range_epoch[0], "train_range_epoch[0]", min_value=0)
            tr_end = _require_int(train_range_epoch[1], "train_range_epoch[1]", min_value=0)
            if tr_start > MAX_VALID_TS_EPOCH or tr_end > MAX_VALID_TS_EPOCH or tr_start > tr_end:
                raise ValueError(f"train_range_epoch không hợp lệ: {train_range_epoch!r}")
            self.train_range_epoch = (tr_start, tr_end)
        self.n_train_lines: Optional[int] = (
            None if n_train_lines is None else _require_int(n_train_lines, "n_train_lines", min_value=0)
        )
        self.n_train_windows: Optional[int] = (
            None if n_train_windows is None else _require_int(n_train_windows, "n_train_windows", min_value=0)
        )
        self._save_lock = threading.Lock()
        if drain_config_bytes is not None:
            self._drain_config_bytes: Optional[bytes] = bytes(drain_config_bytes)
        else:
            cfg_path = os.path.abspath(extractor.config_path) if extractor.config_path else ""
            if cfg_path and os.path.isfile(cfg_path):
                with open(cfg_path, "rb") as f:
                    self._drain_config_bytes = f.read()
            else:
                self._drain_config_bytes = None

    @property
    def window_sec(self) -> int:
        return self.win_sec

    @classmethod
    def fit_from_clean_train(
        cls,
        train_lines_df: pd.DataFrame,
        *,
        drain3_config: Optional[str | os.PathLike[str]] = None,
        detection_config: Optional[str | os.PathLike[str]] = None,
        experiment_config: Optional[str | os.PathLike[str]] = None,
        if_features: Optional[Sequence[str]] = None,
        min_train_rows: int = 50,
        fill_empty: bool = True,
        source: str = "bgl",
    ) -> "BGLModelBundle":
        """Huấn luyện toàn bộ Drain3, Z-score và Isolation Forest từ tập dòng log sạch."""
        resolved_source = _normalize_source(source)
        if train_lines_df.columns.has_duplicates:
            raise ValueError("train_lines_df chứa tên cột trùng lặp.")
        if any(col not in train_lines_df.columns for col in REQUIRED_LINE_COLUMNS):
            missing = [col for col in REQUIRED_LINE_COLUMNS if col not in train_lines_df.columns]
            raise KeyError(f"Thiếu cột log bắt buộc: {missing}")
        if train_lines_df.empty:
            raise ValueError("train_lines_df rỗng, không thể fit BGLModelBundle.")
        _check_clean_train(train_lines_df)

        resolved_drain_cfg = resolve_config_path(drain3_config, DEFAULT_DRAIN3_CONFIG)
        resolved_det_cfg = resolve_config_path(detection_config, DEFAULT_DETECTION_CONFIG)
        resolved_exp_cfg = resolve_config_path(experiment_config, DEFAULT_EXPERIMENT_CONFIG)

        config_bytes, config_sha256 = _read_detection_config(resolved_det_cfg)
        raw_det_cfg = yaml.load(config_bytes, Loader=_DetectionConfigLoader)
        det_cfg = {} if raw_det_cfg is None else raw_det_cfg
        if not isinstance(det_cfg, dict):
            raise ValueError(f"File cấu hình detection không hợp lệ: {resolved_det_cfg}")

        def _section(key: str) -> Dict[str, Any]:
            raw = det_cfg.get(key)
            if raw is None:
                return {}
            if not isinstance(raw, dict):
                raise ValueError(f"Mục {key} trong {resolved_det_cfg} phải là mapping, nhận {raw!r}")
            return raw

        alert_engine_cfg = _section("alert_engine")
        win_sec = _require_int(
            alert_engine_cfg.get("window_duration_sec", 300),
            "alert_engine.window_duration_sec",
            min_value=1,
        )
        dedup_window_minutes = _require_int(
            alert_engine_cfg.get("dedup_window_minutes", 15),
            "alert_engine.dedup_window_minutes",
            min_value=0,
        )
        rule_thresholds = _validate_rule_thresholds({**_RULE_DEFAULTS, **_section("rule")})
        rare_max = rule_thresholds["rare_template_train_max"]

        z_cfg = _section("zscore")
        z_feature_col = _validate_feature_col_name(
            z_cfg.get("feature_col", "f_n_logs"),
            context="detection.yaml zscore.feature_col",
        )
        z_threshold = _require_finite_float(
            z_cfg.get("threshold_medium", 3.0),
            "zscore.threshold_medium",
            strictly_positive=True,
        )

        versions = {
            str(k): str(v) for k, v in _section("versions").items()
        }
        if_cfg = _section("isolation_forest")
        resolved_if_features = [
            _validate_feature_col_name(c, context="fit_from_clean_train (if_features)")
            for c in (if_features if if_features is not None else load_feature_list(resolved_exp_cfg))
        ]

        work = _prepare_lines_frame(train_lines_df, include_gt=False)
        _check_window_span(work["ts_epoch"], win_sec, fill_empty)
        with open(resolved_drain_cfg, "rb") as f:
            drain_cfg_bytes = f.read()
        extractor = LogTemplateExtractor(config_path=resolved_drain_cfg)
        work["template_id"] = extractor.fit_transform(work["message"])

        feature_comps = {
            f[len("f_comp_") :] for f in resolved_if_features if f.startswith("f_comp_")
        }
        components = sorted(set(work["component"].unique()) | feature_comps)
        train_counts_series = work["template_id"].value_counts()
        train_counts = {int(k): int(v) for k, v in train_counts_series.items()}

        train_windows = build_windows(
            work,
            components,
            train_counts_series,
            rare_max=rare_max,
            win_sec=win_sec,
            fill_empty=fill_empty,
        )

        zscore_detector = ZScoreBaselineDetector(
            feature_col=z_feature_col,
            threshold=z_threshold,
        ).fit(train_windows)

        if_model = IsolationForestModel(
            features=resolved_if_features,
            n_estimators=if_cfg.get("n_estimators", 100),
            contamination=if_cfg.get("contamination", 0.01),
            score_quantile=if_cfg.get("score_quantile", 0.99),
            random_state=if_cfg.get("random_state", 42),
            version=versions.get("if_version", "if_bgl_v1.0"),
            min_train_rows=min_train_rows,
            window_sec=win_sec,
        ).fit(train_windows)
        versions["if_version"] = if_model.version

        return cls(
            extractor=extractor,
            zscore_detector=zscore_detector,
            if_model=if_model,
            components=components,
            train_counts=train_counts,
            win_sec=win_sec,
            rare_max=rare_max,
            versions=versions,
            source=resolved_source,
            rule_thresholds=rule_thresholds,
            dedup_window_minutes=dedup_window_minutes,
            detection_config_sha256=config_sha256,
            drain_config_bytes=drain_cfg_bytes,
            train_range_epoch=(int(work["ts_epoch"].min()), int(work["ts_epoch"].max())),
            n_train_lines=int(len(work)),
            n_train_windows=int(len(train_windows)),
        )

    def save(self, out_dir: str | os.PathLike[str]) -> Dict[str, str]:
        """Lưu phiên bản mới vào `versions/<id>/` và chuyển con trỏ `CURRENT` bằng os.replace nguyên tử."""
        with self._save_lock:
            return self._save_locked(out_dir)

    def _save_locked(self, out_dir: str | os.PathLike[str]) -> Dict[str, str]:
        if not self.extractor.inference_only:
            raise RuntimeError("LogTemplateExtractor chưa fit/lock — không thể lưu bundle.")
        if not self.if_model.is_fitted:
            raise RuntimeError("IsolationForestModel chưa fit — không thể lưu bundle.")
        win_sec = _require_int(self.win_sec, "win_sec", min_value=1)
        if_win_sec = _require_int(self.if_model.window_sec, "if_model.window_sec", min_value=1)
        if if_win_sec != win_sec:
            raise ValueError(f"if_model.window_sec ({if_win_sec}) không khớp win_sec ({win_sec}).")

        drain_cfg_src = os.path.abspath(self.extractor.config_path)
        with open(drain_cfg_src, "rb") as f:
            drain_cfg_bytes = f.read()
        if self._drain_config_bytes is not None and drain_cfg_bytes != self._drain_config_bytes:
            raise ValueError(
                f"Cấu hình Drain3 '{drain_cfg_src}' đã thay đổi sau khi fit/load; "
                "từ chối lưu để tránh lệch drain3.ini và drain3_state.bin."
            )

        target_dir = os.path.abspath(os.fspath(out_dir))
        parent_dir = os.path.dirname(target_dir)
        if not parent_dir or parent_dir == target_dir:
            raise ValueError(f"Không thể lưu bundle trực tiếp vào thư mục gốc: {target_dir}")
        _validate_target_bundle_dir(target_dir)

        created_target_dir = not os.path.exists(target_dir)
        versions_dir = os.path.join(target_dir, VERSIONS_DIRNAME)
        created_versions_dir = not os.path.exists(versions_dir)
        os.makedirs(versions_dir, exist_ok=True)
        staging_dir: Optional[str] = tempfile.mkdtemp(prefix=".tmp_", dir=versions_dir)
        version_dir: Optional[str] = None
        tmp_ptr: Optional[str] = None
        published = False
        try:
            if_saved = self.if_model.save(staging_dir)
            if_model_name = os.path.basename(if_saved["model"])
            if_manifest_name = os.path.basename(if_saved["manifest"])

            with open(os.path.join(staging_dir, DRAIN3_CONFIG_FILE), "wb") as f:
                f.write(drain_cfg_bytes)

            staging_drain_state = os.path.join(staging_dir, DRAIN3_STATE_FILE)
            prev_handler = self.extractor.miner.persistence_handler
            try:
                self.extractor.miner.persistence_handler = FilePersistence(staging_drain_state)
                self.extractor.miner.save_state("bundle_save")
            finally:
                self.extractor.miner.persistence_handler = prev_handler

            _write_json(
                os.path.join(staging_dir, ZSCORE_FILE),
                {
                    "feature_col": self.zscore_detector.feature_col,
                    "threshold": float(self.zscore_detector.threshold),
                    "median_": float(self.zscore_detector.median_),
                    "mad_": float(self.zscore_detector.mad_),
                    "zscore_version": self.versions.get("zscore_version", "zscore_v1.0"),
                },
            )

            _write_json(
                os.path.join(staging_dir, BUNDLE_MANIFEST_FILE),
                {
                    "bundle_version": BUNDLE_VERSION,
                    "source": self.source,
                    "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "window_sec": win_sec,
                    "rare_max": self.rare_max,
                    **({"rule_thresholds": self.rule_thresholds} if self.rule_thresholds is not None else {}),
                    **({"dedup_window_minutes": self.dedup_window_minutes}
                       if self.dedup_window_minutes is not None else {}),
                    **({"detection_config_sha256": self.detection_config_sha256}
                       if self.detection_config_sha256 is not None else {}),
                    "components": self.components,
                    "train_counts": {str(k): int(v) for k, v in self.train_counts.items()},
                    "train_range_epoch": list(self.train_range_epoch) if self.train_range_epoch is not None else None,
                    "n_train_lines": self.n_train_lines,
                    "n_train_windows": self.n_train_windows,
                    "n_templates": int(self.extractor.n_templates),
                    "n_empty_train": int(self.extractor.n_empty_train),
                    "full_search_strategy": self.extractor.full_search_strategy,
                    "versions": self.versions,
                    "artifacts": {
                        "bundle_manifest": BUNDLE_MANIFEST_FILE,
                        "drain3_config": DRAIN3_CONFIG_FILE,
                        "drain3_state": DRAIN3_STATE_FILE,
                        "zscore": ZSCORE_FILE,
                        "isolation_forest_model": if_model_name,
                        "isolation_forest_manifest": if_manifest_name,
                    },
                },
            )

            artifact_names = {
                "model": if_model_name,
                "manifest": if_manifest_name,
                "bundle_manifest": BUNDLE_MANIFEST_FILE,
                "drain3_config": DRAIN3_CONFIG_FILE,
                "drain3_state": DRAIN3_STATE_FILE,
                "zscore": ZSCORE_FILE,
            }
            for key, name in artifact_names.items():
                staged_file = os.path.join(staging_dir, name)
                if not os.path.isfile(staged_file) or os.path.getsize(staged_file) == 0:
                    raise RuntimeError(f"Artifact '{key}' ({name}) thiếu hoặc rỗng trong thư mục tạm.")

            version_id = f"v_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:12]}"
            candidate_version_dir = os.path.join(versions_dir, version_id)
            os.rename(staging_dir, candidate_version_dir)
            version_dir = candidate_version_dir
            staging_dir = None

            tmp_ptr = os.path.join(target_dir, f"CURRENT.{uuid.uuid4().hex}.tmp")
            with open(tmp_ptr, "wb") as f:
                f.write(f"{version_id}\n".encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
            current_path = os.path.join(target_dir, CURRENT_POINTER_FILE)
            for attempt in range(5):
                try:
                    os.replace(tmp_ptr, current_path)
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.005)
            tmp_ptr = None
            published = True
        finally:
            if tmp_ptr is not None and os.path.exists(tmp_ptr):
                try:
                    os.remove(tmp_ptr)
                except OSError:
                    pass
            if staging_dir is not None and os.path.exists(staging_dir):
                shutil.rmtree(staging_dir, ignore_errors=True)
            if not published:
                if version_dir is not None and os.path.exists(version_dir):
                    shutil.rmtree(version_dir, ignore_errors=True)
                if created_versions_dir:
                    try:
                        os.rmdir(versions_dir)
                    except OSError:
                        pass
                if created_target_dir:
                    try:
                        os.rmdir(target_dir)
                    except OSError:
                        pass

        try:
            in_target = os.path.commonpath([target_dir, drain_cfg_src]) == target_dir
        except ValueError:
            in_target = False
        if in_target:
            self.extractor.config_path = os.path.join(version_dir, DRAIN3_CONFIG_FILE)

        # shortcut: giữ lại các thư mục versions/v_* cũ để save() an toàn đa tiến trình và hỗ trợ rollback, thêm lệnh prune riêng khi cần thu hồi đĩa
        saved = {key: os.path.join(version_dir, name) for key, name in artifact_names.items()}
        saved["current"] = current_path
        return saved

    @classmethod
    def load(cls, in_dir: str | os.PathLike[str]) -> "BGLModelBundle":
        """Nạp bundle qua con trỏ `CURRENT` (hoặc tương thích ngược bundle phẳng cũ) và khóa inference_only."""
        root_dir = os.path.abspath(os.fspath(in_dir))
        current_path = os.path.join(root_dir, CURRENT_POINTER_FILE)
        try:
            st_cur = os.lstat(current_path)
        except FileNotFoundError:
            source_dir = root_dir
        else:
            if not stat.S_ISREG(st_cur.st_mode):
                raise ValueError(f"Con trỏ {CURRENT_POINTER_FILE} tại {root_dir} phải là file thường (không phải thư mục/symlink).")
            version_id = ""
            for attempt in range(5):
                try:
                    with open(current_path, "r", encoding="utf-8") as f:
                        version_id = f.read().strip()
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.005)
            if not version_id or version_id in (".", "..") or not _VERSION_ID_RE.match(version_id):
                raise ValueError(f"Con trỏ {CURRENT_POINTER_FILE} tại {root_dir} không hợp lệ: {version_id!r}")
            source_dir = os.path.abspath(os.path.join(root_dir, VERSIONS_DIRNAME, version_id))
            try:
                st_src = os.lstat(source_dir)
            except FileNotFoundError as exc:
                raise FileNotFoundError(f"Không tìm thấy phiên bản bundle '{version_id}' tại {source_dir}") from exc
            if not stat.S_ISDIR(st_src.st_mode):
                raise ValueError(f"Thư mục phiên bản '{version_id}' tại {source_dir} phải là thư mục thật (không phải symlink).")
        manifest_path = os.path.join(source_dir, BUNDLE_MANIFEST_FILE)
        if not os.path.isfile(manifest_path):
            raise FileNotFoundError(f"Không tìm thấy {BUNDLE_MANIFEST_FILE} tại {source_dir}")

        with open(manifest_path, "r", encoding="utf-8") as f:
            man = json.load(f)
        if not isinstance(man, dict):
            raise ValueError(f"{manifest_path} phải là JSON object.")

        if "window_sec" not in man and "win_sec" not in man:
            raise ValueError(f"{manifest_path} thiếu trường bắt buộc 'window_sec'")
        for req_key in ("rare_max", "components", "train_counts"):
            if req_key not in man:
                raise ValueError(f"{manifest_path} thiếu trường bắt buộc '{req_key}'")

        if "window_sec" in man and "win_sec" in man:
            win_sec = _require_int(man["window_sec"], f"{manifest_path}: window_sec", min_value=1)
            legacy_win_sec = _require_int(man["win_sec"], f"{manifest_path}: win_sec", min_value=1)
            if win_sec != legacy_win_sec:
                raise ValueError(
                    f"{manifest_path}: window_sec ({win_sec}) không khớp win_sec ({legacy_win_sec})."
                )
        elif "window_sec" in man:
            win_sec = _require_int(man["window_sec"], f"{manifest_path}: window_sec", min_value=1)
        else:
            win_sec = _require_int(man["win_sec"], f"{manifest_path}: win_sec", min_value=1)
        rare_max = _require_int(man["rare_max"], f"{manifest_path}: rare_max", min_value=1)
        for key in ("rule_thresholds", "dedup_window_minutes", "detection_config_sha256"):
            if key in man and man[key] is None:
                raise ValueError(f"{manifest_path}: {key} không được là null")
        source_val = _normalize_source(man.get("source", "bgl"), f"{manifest_path}: source")
        if not isinstance(man["components"], list):
            raise ValueError(f"{manifest_path}: components phải là list.")
        if not isinstance(man["train_counts"], dict):
            raise ValueError(f"{manifest_path}: train_counts phải là dict.")
        full_search_strategy = man.get("full_search_strategy", "fallback")
        if not isinstance(full_search_strategy, str) or full_search_strategy not in VALID_FULL_SEARCH_STRATEGIES:
            raise ValueError(
                f"{manifest_path}: full_search_strategy phải thuộc {sorted(VALID_FULL_SEARCH_STRATEGIES)}, "
                f"nhận {full_search_strategy!r}"
            )

        drain_cfg_path = os.path.join(source_dir, DRAIN3_CONFIG_FILE)
        if not os.path.isfile(drain_cfg_path):
            raise FileNotFoundError(f"Không tìm thấy {DRAIN3_CONFIG_FILE} tại {source_dir}")
        with open(drain_cfg_path, "rb") as f:
            drain_cfg_bytes = f.read()

        drain_state_path = os.path.join(source_dir, DRAIN3_STATE_FILE)
        if not os.path.isfile(drain_state_path):
            raise FileNotFoundError(f"Không tìm thấy {DRAIN3_STATE_FILE} tại {source_dir}")

        extractor = LogTemplateExtractor(
            config_path=drain_cfg_path,
            full_search_strategy=full_search_strategy,
        )
        try:
            extractor.miner.persistence_handler = FilePersistence(drain_state_path)
            extractor.miner.load_state()
        finally:
            extractor.miner.persistence_handler = None

        train_counts: Dict[int, int] = {}
        for k, v in man["train_counts"].items():
            if isinstance(k, (bool, np.bool_)):
                raise ValueError(f"{manifest_path}: train_counts key không hợp lệ: {k!r}")
            k_int = int(k)
            if k_int < 0:
                raise ValueError(f"{manifest_path}: train_counts key phải >= 0, nhận {k!r}")
            train_counts[k_int] = _require_int(v, f"{manifest_path}: train_counts[{k!r}]", min_value=0)
        extractor.inference_only = True
        extractor._match_cache = {}
        extractor._train_counts = (
            pd.Series(train_counts, dtype="int64") if train_counts else pd.Series(dtype="int64")
        )
        extractor.n_empty_train = _require_int(
            man.get("n_empty_train", train_counts.get(0, 0)),
            f"{manifest_path}: n_empty_train",
            min_value=0,
        )

        if "n_templates" in man:
            expected_tpl = _require_int(man["n_templates"], f"{manifest_path}: n_templates", min_value=0)
            if extractor.n_templates != expected_tpl:
                raise ValueError(
                    f"Trạng thái Drain3 bị lệch số template: expected {expected_tpl}, "
                    f"got {extractor.n_templates}"
                )

        zscore_path = os.path.join(source_dir, ZSCORE_FILE)
        if not os.path.isfile(zscore_path):
            raise FileNotFoundError(f"Không tìm thấy {ZSCORE_FILE} tại {source_dir}")
        with open(zscore_path, "r", encoding="utf-8") as f:
            z_data = json.load(f)
        if not isinstance(z_data, dict):
            raise ValueError(f"{zscore_path} phải là JSON object.")

        z_threshold = _require_finite_float(
            z_data["threshold"],
            f"{zscore_path}: threshold",
            strictly_positive=True,
        )
        z_median = _require_finite_float(z_data["median_"], f"{zscore_path}: median_")
        z_mad = _require_finite_float(z_data["mad_"], f"{zscore_path}: mad_", min_value=0.0)

        z_feature_col = _validate_feature_col_name(
            z_data.get("feature_col"),
            context=zscore_path,
        )
        zscore_detector = ZScoreBaselineDetector(
            feature_col=z_feature_col,
            threshold=z_threshold,
        )
        zscore_detector.median_ = z_median
        zscore_detector.mad_ = z_mad

        if_model = IsolationForestModel.load(source_dir)
        with open(os.path.join(source_dir, "manifest.json"), "r", encoding="utf-8") as f:
            if_manifest = json.load(f)
        # Manifest IF cũ chưa lưu độ dài cửa sổ nên dùng giá trị của bundle.
        if "window_sec" not in if_manifest and "window_sec" not in if_manifest["params"]:
            if_model.window_sec = win_sec
        _require_finite_float(if_model.threshold_, "if_model.threshold_")
        versions = {str(k): str(v) for k, v in (man.get("versions") or {}).items()}
        return cls(
            extractor=extractor,
            zscore_detector=zscore_detector,
            if_model=if_model,
            components=[str(c) for c in man["components"]],
            train_counts=train_counts,
            win_sec=win_sec,
            rare_max=rare_max,
            versions=versions,
            source=source_val,
            rule_thresholds=man.get("rule_thresholds"),
            dedup_window_minutes=man.get("dedup_window_minutes"),
            detection_config_sha256=man.get("detection_config_sha256"),
            drain_config_bytes=drain_cfg_bytes,
            train_range_epoch=man.get("train_range_epoch"),
            n_train_lines=man.get("n_train_lines"),
            n_train_windows=man.get("n_train_windows"),
        )

    def extract_windows(self, lines_df: pd.DataFrame, *, fill_empty: bool = True) -> pd.DataFrame:
        """Biến đổi log mới thành cửa sổ 5 phút bằng Drain3 & từ điển đã đóng băng."""
        if not self.extractor.inference_only:
            raise RuntimeError("LogTemplateExtractor phải ở chế độ inference_only.")

        work = _prepare_lines_frame(lines_df, include_gt=True)
        _check_window_span(work["ts_epoch"], self.win_sec, fill_empty)
        if len(work) == 0:
            work["template_id"] = pd.Series(dtype="int32")
        else:
            tids, _ = self.extractor.transform(work["message"])
            work["template_id"] = tids

        train_counts_series = (
            pd.Series(self.train_counts, dtype="int64")
            if self.train_counts
            else pd.Series(dtype="int64")
        )
        return build_windows(
            work,
            self.components,
            train_counts_series,
            rare_max=self.rare_max,
            win_sec=self.win_sec,
            fill_empty=fill_empty,
        )
