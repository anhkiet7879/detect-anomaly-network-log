"""P11 normalized KPI aggregation and immutable window persistence.

Adapters (H12) must supply explicit UTC epoch milliseconds, stable series keys,
approved KPI names/units, and complete windows. No raw dataset parsing or
detector inference is performed here. None represents a missing observation.
"""

from dataclasses import astuple, dataclass
import hashlib
import json
import math
from typing import Iterable


WINDOW_SEC = 300
WINDOW_MS = WINDOW_SEC * 1000
MIN_EPOCH_MS = -62135596800000
MAX_EPOCH_MS = 253402300799999


@dataclass(frozen=True)
class MetricSample:
    source: str
    series_key: str
    ts_epoch_ms: int
    metric_name: str
    unit: str
    value: float | None


@dataclass(frozen=True)
class MetricWindow:
    source: str
    series_key: str
    window_start_epoch: int
    metric_name: str
    unit: str
    sample_count: int
    valid_count: int
    min_value: float | None
    max_value: float | None
    sum_value: float | None
    first_sample_epoch_ms: int
    last_sample_epoch_ms: int
    sample_sha256: str

    @property
    def mean_value(self) -> float | None:
        return self.sum_value / self.valid_count if self.valid_count else None


class MetricWindowConflict(ValueError):
    """A sample or persisted window has conflicting contents."""


def _text(value: str, field: str, limit: int, *, allow_empty: bool = False) -> None:
    if (
        not isinstance(value, str)
        or len(value) > limit
        or "\x00" in value
        or value != value.strip()
        or (not allow_empty and not value)
    ):
        raise ValueError(f"Invalid {field}")
    # Reject strings PostgreSQL UTF-8 cannot represent, including lone surrogates.
    value.encode("utf-8")


def _value(raw: float | None) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError("Metric value must be a finite number or None")
    try:
        value = float(raw)
    except OverflowError as exc:
        raise ValueError("Metric value exceeds float64 range") from exc
    if not math.isfinite(value):
        raise ValueError("Metric value must be finite")
    # Do not silently round integral inputs that cannot be represented exactly.
    if isinstance(raw, int) and int(value) != raw:
        raise ValueError("Integral metric value is not exactly representable as float64")
    return 0.0 if value == 0.0 else value


def aggregate_metric_windows(samples: Iterable[MetricSample]) -> list[MetricWindow]:
    """Summarize one bounded batch; exact duplicate samples are counted once.

    Identity within a window is (source, series, metric, timestamp_ms). Conflicting
    values or units fail the entire batch. Supply all samples for each represented
    window; no imputation, guessed units or implicit partial-window merge.
    """
    groups: dict[tuple, tuple[str, dict[int, float | None]]] = {}
    for sample in samples:
        _text(sample.source, "source", 20)
        _text(sample.series_key, "series_key", 512)
        _text(sample.metric_name, "metric_name", 128)
        _text(sample.unit, "unit", 64, allow_empty=True)
        ts = sample.ts_epoch_ms
        if type(ts) is not int or not MIN_EPOCH_MS <= ts <= MAX_EPOCH_MS:
            raise ValueError("ts_epoch_ms must be an integer UTC epoch millisecond in years 1–9999")
        value = _value(sample.value)
        key = (sample.source, sample.series_key, (ts // WINDOW_MS) * WINDOW_SEC, sample.metric_name)
        unit, observations = groups.setdefault(key, (sample.unit, {}))
        if unit != sample.unit:
            raise MetricWindowConflict(f"Mixed units for {key}")
        if ts in observations and observations[ts] != value:
            raise MetricWindowConflict(f"Conflicting sample for {key} at {ts}")
        observations[ts] = value

    result = []
    for key, (unit, observations) in sorted(groups.items()):
        ordered = sorted(observations.items())
        values = [value for _, value in ordered if value is not None]
        try:
            total = math.fsum(values) if values else None
        except (OverflowError, ValueError) as exc:
            raise ValueError(f"Non-finite sum for {key}") from exc
        if total is not None and not math.isfinite(total):
            raise ValueError(f"Non-finite sum for {key}")
        payload = json.dumps([key, unit, ordered], ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        result.append(MetricWindow(
            *key, unit, len(ordered), len(values),
            min(values) if values else None, max(values) if values else None, total,
            ordered[0][0], ordered[-1][0], hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        ))
    return result


_COLUMNS = """source, series_key, window_start_epoch, metric_name, unit, sample_count,
    valid_count, min_value, max_value, sum_value, first_sample_epoch_ms,
    last_sample_epoch_ms, sample_sha256"""
_INSERT = f"""
    INSERT INTO public.metric_windows ({_COLUMNS})
    VALUES ({', '.join(['%s'] * 13)})
    ON CONFLICT (source, series_key, window_start_epoch, metric_name) DO NOTHING
    RETURNING sample_sha256
"""
_SELECT = f"""
    SELECT {_COLUMNS} FROM public.metric_windows
    WHERE source = %s AND series_key = %s AND window_start_epoch = %s AND metric_name = %s
    FOR SHARE
"""


def persist_metric_windows(conn, windows: Iterable[MetricWindow]) -> tuple[int, int]:
    """Return (inserted, exact_replays); rollback the batch on a changed window.

    Uses a psycopg 3 connection at READ COMMITTED and a local tuple-row cursor.
    Caller owns the connection and any surrounding transaction. A different
    payload at the same key must be reconciled externally from complete raw data;
    this interface never overwrites or adds counts to an existing window.
    """
    from psycopg.rows import tuple_row

    inserted = replayed = 0
    # Consistent lock order for concurrent batches.
    ordered = sorted(windows, key=lambda w: (w.source, w.series_key, w.window_start_epoch, w.metric_name))
    with conn.transaction(), conn.cursor(row_factory=tuple_row) as cur:
        for window in ordered:
            row = astuple(window)
            if cur.execute(_INSERT, row).fetchone() is not None:
                inserted += 1
                continue
            existing = cur.execute(_SELECT, row[:4]).fetchone()
            if existing != row:
                raise MetricWindowConflict(f"Persisted window differs: {row[:4]}; use complete-window reconciliation")
            replayed += 1
    return inserted, replayed
