"""Parameterized PostgreSQL writes. The caller owns the transaction."""

import json
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from numbers import Real
from typing import Any

import pandas as pd

from src.alert.alert_factory import ALERT_SCHEMA_FIELDS, AlertRecord

MAX_SOURCE_LENGTH = 20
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

_WINDOW_UPSERT = f"""
INSERT INTO public.log_windows ({", ".join(_WINDOW_FIELDS)})
VALUES ({", ".join(f"%({key})s" for key in _WINDOW_FIELDS)})
ON CONFLICT (source, window_start_utc) DO UPDATE SET
"""
UPSERT_LOG_WINDOWS_SQL = _WINDOW_UPSERT + ", ".join(
    f"{key} = EXCLUDED.{key}" for key in ("epoch", *_COUNT_FIELDS.values())
)
UPSERT_LOG_WINDOWS_WITH_GT_SQL = (
    UPSERT_LOG_WINDOWS_SQL + ", n_alert_lines = EXCLUDED.n_alert_lines, is_alert_window = EXCLUDED.is_alert_window"
)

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

_REPLAY_COLUMNS = ("epoch", *_COUNT_FIELDS.values())
_REPLAY_WINDOWS_SQL = f"""
SELECT {", ".join(_REPLAY_COLUMNS)}
FROM public.log_windows
WHERE source = %(source)s AND epoch >= %(min_epoch)s AND epoch <= %(max_epoch)s
ORDER BY epoch
"""

_REPLAY_ALERTS_SQL = """
WITH parsed AS (
    SELECT alert_id, dedup_key, ts_epoch,
           CASE WHEN jsonb_typeof(evidence #> '{deduplication,first_ts_epoch}') = 'number'
                THEN (evidence #>> '{deduplication,first_ts_epoch}')::numeric END AS first_val,
           CASE WHEN jsonb_typeof(evidence #> '{deduplication,last_ts_epoch}') = 'number'
                THEN (evidence #>> '{deduplication,last_ts_epoch}')::numeric END AS last_val
    FROM public.alerts WHERE source = %(source)s
), incidents AS (
    SELECT alert_id, dedup_key,
           LEAST(ts_epoch, CASE WHEN first_val = trunc(first_val)
                AND first_val BETWEEN -9223372036854775808 AND 9223372036854775807
                THEN first_val::bigint END) AS first_ts_epoch,
           GREATEST(ts_epoch, CASE WHEN last_val = trunc(last_val)
                AND last_val BETWEEN -9223372036854775808 AND 9223372036854775807
                THEN last_val::bigint END) AS last_ts_epoch
    FROM parsed
)
SELECT alert_id, dedup_key, first_ts_epoch, last_ts_epoch FROM incidents
WHERE first_ts_epoch <= %(max_epoch)s AND last_ts_epoch >= %(min_epoch)s
"""


class TimeOverlapError(ValueError):
    def __init__(self, source: str, overlap_min_epoch: int, overlap_max_epoch: int, overlap_count: int):
        self.source = source
        self.overlap_min_epoch = overlap_min_epoch
        self.overlap_max_epoch = overlap_max_epoch
        self.overlap_count = overlap_count
        super().__init__(f"{source}: {overlap_count} overlapping windows in [{overlap_min_epoch}, {overlap_max_epoch}]")


class PartialReplayError(TimeOverlapError):
    def __init__(self, source, min_epoch, max_epoch, overlap_count, *,
                 mismatched_epochs, missing_epochs, split_alert_ids, shifted_alert_ids):
        super().__init__(source, min_epoch, max_epoch, overlap_count)
        self.mismatched_epochs = mismatched_epochs
        self.missing_epochs = missing_epochs
        self.split_alert_ids = split_alert_ids
        self.shifted_alert_ids = shifted_alert_ids
        self.args = (f"{self.args[0]}: partial replay rejected, {mismatched_epochs=}, {missing_epochs=}, "
                     f"{split_alert_ids=}, {shifted_alert_ids=}",)


@dataclass(frozen=True)
class TimeOverlapResult:
    has_overlap: bool
    overlap_count: int
    min_epoch: int | None
    max_epoch: int | None

    def __bool__(self) -> bool:
        return self.has_overlap


def _normalize_source(source: str) -> str:
    normalized = source.strip().lower() if isinstance(source, str) else ""
    if not 1 <= len(normalized) <= MAX_SOURCE_LENGTH:
        raise ValueError(f"source must contain 1 to {MAX_SOURCE_LENGTH} characters")
    return normalized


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


def upsert_log_windows(
    conn: Any, rows: Iterable[Mapping[str, Any]], chunk_size: int = 1000, *, update_ground_truth: bool = False,
) -> int:
    _check_chunk_size(chunk_size)
    if type(update_ground_truth) is not bool:
        raise ValueError("update_ground_truth must be a bool")
    sql = UPSERT_LOG_WINDOWS_WITH_GT_SQL if update_ground_truth else UPSERT_LOG_WINDOWS_SQL
    batch = [_row(row, _WINDOW_FIELDS) for row in rows]
    for row in batch:
        row["source"] = _normalize_source(row["source"])
    if not batch:
        return 0
    with conn.cursor() as cur:
        for start in range(0, len(batch), chunk_size):
            cur.executemany(sql, batch[start:start + chunk_size])
    return len(batch)


def insert_alerts(
    conn: Any, alerts: Iterable[AlertRecord | Mapping[str, Any]], *, chunk_size: int = 1000,
) -> tuple[int, int]:
    _check_chunk_size(chunk_size)
    rows = []
    for alert in alerts:
        row = alert.to_db_row() if isinstance(alert, AlertRecord) else _row(alert, ALERT_SCHEMA_FIELDS)
        row["source"] = _normalize_source(row["source"])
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


def _range_params(source: str, min_epoch: int, max_epoch: int) -> dict:
    source = _normalize_source(source)
    if type(min_epoch) is not int or type(max_epoch) is not int or min_epoch > max_epoch:
        raise ValueError("Expected integer bounds with min_epoch <= max_epoch")
    return {"source": source, "min_epoch": min_epoch, "max_epoch": max_epoch}


def check_time_overlap(conn: Any, source: str, min_epoch: int, max_epoch: int) -> TimeOverlapResult:
    params = _range_params(source, min_epoch, max_epoch)
    with conn.cursor() as cur:
        cur.execute(CHECK_TIME_OVERLAP_SQL, params)
        row = cur.fetchone()
    if row is None:
        return TimeOverlapResult(False, 0, None, None)
    if isinstance(row, Mapping):
        count, lo, hi = row["overlap_count"], row["overlap_min_epoch"], row["overlap_max_epoch"]
    else:
        count, lo, hi = row[0], row[1], row[2]
    return TimeOverlapResult(count > 0, count, lo, hi)


def _incident_bounds(alert: Mapping[str, Any]) -> tuple[int, int]:
    ts = _integer(alert["ts_epoch"], "ts_epoch")
    evidence = alert.get("evidence", {})
    if isinstance(evidence, str):
        evidence = json.loads(evidence)
    meta = evidence.get("deduplication") if isinstance(evidence, Mapping) else None

    def bound(key):
        value = meta.get(key) if isinstance(meta, Mapping) else None
        if type(value) in (int, float) and -(2**63) <= value < 2**63 and value % 1 == 0:
            return int(value)
        return ts

    return min(ts, bound("first_ts_epoch")), max(ts, bound("last_ts_epoch"))


def check_replay_compatibility(
    conn: Any, source: str, min_epoch: int, max_epoch: int,
    window_rows: Sequence[Mapping[str, Any]], alerts: Iterable[AlertRecord | Mapping[str, Any]],
) -> None:
    """Reject changed window counts, clipped incidents and duplicate incident IDs before writing."""
    params = _range_params(source, min_epoch, max_epoch)
    incoming_by_epoch = {int(row["epoch"]): row for row in window_rows}
    by_key = defaultdict(list)
    for alert in alerts:
        row = vars(alert) if isinstance(alert, AlertRecord) else alert
        by_key[row["dedup_key"]].append((row["alert_id"], *_incident_bounds(row)))

    mismatched_epochs, missing_epochs = [], []
    split_alert_ids, shifted_alert_ids = [], []
    with conn.cursor() as cur:
        cur.execute(_REPLAY_WINDOWS_SQL, params)
        windows = cur.fetchall()
        for stored in windows:
            window = stored if isinstance(stored, Mapping) else dict(zip(_REPLAY_COLUMNS, stored, strict=True))
            epoch = window["epoch"]
            incoming = incoming_by_epoch.get(epoch)
            if incoming is None:
                if window["n_logs"] > 0:
                    missing_epochs.append(epoch)
            elif any(window[key] != incoming[key] for key in _COUNT_FIELDS.values()):
                mismatched_epochs.append(epoch)

        cur.execute(_REPLAY_ALERTS_SQL, params)
        for stored in cur.fetchall():
            if isinstance(stored, Mapping):
                stored = (stored["alert_id"], stored["dedup_key"], stored["first_ts_epoch"], stored["last_ts_epoch"])
            alert_id, key, first, last = stored
            if first < min_epoch or last > max_epoch:
                split_alert_ids.append(alert_id)
            if any(other_id != alert_id and start <= last and end >= first
                   for other_id, start, end in by_key.get(key, ())):
                shifted_alert_ids.append(alert_id)

    if mismatched_epochs or missing_epochs or split_alert_ids or shifted_alert_ids:
        raise PartialReplayError(
            params["source"], min_epoch, max_epoch, len(windows),
            mismatched_epochs=mismatched_epochs, missing_epochs=missing_epochs,
            split_alert_ids=split_alert_ids, shifted_alert_ids=shifted_alert_ids,
        )
