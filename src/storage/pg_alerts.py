"""Parameterized PostgreSQL writes. The caller owns the transaction."""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from numbers import Real
from typing import Any

import pandas as pd

from src.alert.alert_factory import ALERT_SCHEMA_FIELDS, AlertRecord

_COUNT_FIELDS = {
    "f_n_logs": "n_logs",
    "f_sev_INFO": "n_info",
    "f_sev_WARNING": "n_warning",
    "f_sev_SEVERE": "n_severe",
    "f_sev_ERROR": "n_error",
    "f_sev_FATAL": "n_fatal",
    "f_sev_FAILURE": "n_failure",
    "f_sev_other": "n_other_level",
    "f_n_nodes": "n_nodes",
    "f_n_components": "n_components",
}
_WINDOW_FIELDS = ("source", "window_start_utc", "epoch", *_COUNT_FIELDS.values(), "n_alert_lines", "is_alert_window")

UPSERT_LOG_WINDOWS_SQL = f"""
INSERT INTO public.log_windows ({", ".join(_WINDOW_FIELDS)})
VALUES ({", ".join(f"%({key})s" for key in _WINDOW_FIELDS)})
ON CONFLICT (source, window_start_utc) DO UPDATE SET
    {", ".join(f"{key} = EXCLUDED.{key}" for key in _WINDOW_FIELDS[2:])}
"""

INSERT_ALERTS_SQL = """
INSERT INTO public.alerts (
    alert_id, ts_epoch, ts_utc, source, detector, alert_type, severity,
    severity_score, score, threshold, title, description, evidence,
    playbook_id, dedup_key, created_at
) VALUES (
    %(alert_id)s, %(ts_epoch)s, %(ts_utc)s, %(source)s, %(detector)s,
    %(alert_type)s, %(severity)s, %(severity_score)s, %(score)s, %(threshold)s,
    %(title)s, %(description)s, %(evidence)s::jsonb, %(playbook_id)s,
    %(dedup_key)s, %(created_at)s::timestamptz
)
ON CONFLICT (alert_id) DO NOTHING
"""

CHECK_TIME_OVERLAP_SQL = """
SELECT COUNT(*) AS overlap_count, MIN(epoch) AS overlap_min_epoch, MAX(epoch) AS overlap_max_epoch
FROM public.log_windows
WHERE source = %(source)s AND epoch >= %(min_epoch)s AND epoch <= %(max_epoch)s
"""


@dataclass(frozen=True)
class TimeOverlapResult:
    has_overlap: bool
    overlap_count: int
    min_epoch: int | None
    max_epoch: int | None

    def __bool__(self) -> bool:
        return self.has_overlap


def _normalize_source(source: str) -> str:
    if not isinstance(source, str) or not 1 <= len(source.strip().lower()) <= 32:
        raise ValueError("source must contain 1 to 32 characters")
    return source.strip().lower()


def _integer(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, Real) or value % 1 != 0:
        raise ValueError(f"{name} must be a finite integer")
    return int(value)


def _count(value: Any, name: str) -> int:
    count = _integer(value, name)
    if not 0 <= count <= 2_147_483_647:
        raise ValueError(f"{name} outside PostgreSQL count range")
    return count


def windows_df_to_db_rows(
    windows_df: pd.DataFrame, source: str = "bgl", include_ground_truth: bool = False,
) -> list[dict[str, Any]]:
    source = _normalize_source(source)
    if type(include_ground_truth) is not bool:
        raise ValueError("include_ground_truth must be a bool")
    if windows_df.columns.has_duplicates or "ts_epoch" not in windows_df:
        raise ValueError("Expected unique window columns including ts_epoch")
    fields = ["ts_epoch", *_COUNT_FIELDS]
    if include_ground_truth:
        fields.extend(["gt_alert_lines", "y"])
    rows = []
    for window in windows_df.filter(items=fields).to_dict("records"):
        epoch = _integer(window["ts_epoch"], "ts_epoch")
        counts = {key: _count(window.get(col, 0), col) for col, key in _COUNT_FIELDS.items()}
        alerts, label = 0, False
        if include_ground_truth:
            alerts = _count(window.get("gt_alert_lines", 0), "gt_alert_lines")
            label = window.get("y", alerts > 0)
            if label not in (0, 1):
                raise ValueError("y must be 0, 1 or bool")
        rows.append({
            "source": source, "epoch": epoch,
            "window_start_utc": datetime.fromtimestamp(epoch, tz=timezone.utc).replace(tzinfo=None),
            **counts, "n_alert_lines": alerts, "is_alert_window": bool(label),
        })
    return rows


def _row(value: Mapping[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError("Expected a mapping")
    missing = set(fields).difference(value)
    if missing:
        raise ValueError(f"Missing fields: {sorted(missing)}")
    return dict(value)


def _check_chunk_size(chunk_size: int) -> None:
    if type(chunk_size) is not int or chunk_size < 1:
        raise ValueError("chunk_size must be a positive integer")


def upsert_log_windows(conn: Any, rows: Iterable[Mapping[str, Any]], chunk_size: int = 1000) -> int:
    _check_chunk_size(chunk_size)
    batch = [_row(row, _WINDOW_FIELDS) for row in rows]
    if not batch:
        return 0
    with conn.cursor() as cur:
        for start in range(0, len(batch), chunk_size):
            cur.executemany(UPSERT_LOG_WINDOWS_SQL, batch[start:start + chunk_size])
    return len(batch)


def insert_alerts(
    conn: Any, alerts: Iterable[AlertRecord | Mapping[str, Any]], *, chunk_size: int = 1000,
) -> tuple[int, int]:
    _check_chunk_size(chunk_size)
    rows = []
    for alert in alerts:
        row = alert.to_db_row() if isinstance(alert, AlertRecord) else _row(alert, ALERT_SCHEMA_FIELDS)
        if isinstance(row["evidence"], Mapping):
            row["evidence"] = json.dumps(dict(row["evidence"]), ensure_ascii=False)
        rows.append(row)
    if not rows:
        return 0, 0
    inserted = 0
    with conn.cursor() as cur:
        for start in range(0, len(rows), chunk_size):
            chunk = rows[start:start + chunk_size]
            cur.executemany(INSERT_ALERTS_SQL, chunk)
            count = cur.rowcount
            if type(count) is not int or not 0 <= count <= len(chunk):
                raise RuntimeError(f"Invalid insert rowcount: {count!r}")
            inserted += count
    return inserted, len(rows) - inserted


def check_time_overlap(conn: Any, source: str, min_epoch: int, max_epoch: int) -> TimeOverlapResult:
    source = _normalize_source(source)
    if type(min_epoch) is not int or type(max_epoch) is not int or min_epoch > max_epoch:
        raise ValueError("Expected integer bounds with min_epoch <= max_epoch")
    with conn.cursor() as cur:
        cur.execute(CHECK_TIME_OVERLAP_SQL, {"source": source, "min_epoch": min_epoch, "max_epoch": max_epoch})
        row = cur.fetchone()
    if row is None:
        return TimeOverlapResult(False, 0, None, None)
    if isinstance(row, Mapping):
        count, lo, hi = row["overlap_count"], row["overlap_min_epoch"], row["overlap_max_epoch"]
    else:
        count, lo, hi = row[0], row[1], row[2]
    return TimeOverlapResult(count > 0, count, lo, hi)
