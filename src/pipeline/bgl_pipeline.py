"""Fit a clean BGL holdout bundle and run frozen batch inference."""

import json
import logging
from contextlib import closing, contextmanager, nullcontext
from dataclasses import asdict, dataclass, field
from itertools import islice
from pathlib import Path
from time import perf_counter

import pandas as pd
import yaml

from src.evaluation.runner import _DetectionConfigLoader
from src.evaluation.splitter import TimeSeriesDataSplitter
from src.features.window_features import LINE_COLUMNS
from src.loki import LokiClient
from src.parser.bgl_parse_v2 import count_lines, iter_parse_bgl
from src.pipeline.detector_bridge import DetectorAlertPipeline, _resolve_detection_config
from src.pipeline.model_bundle import (
    DEFAULT_DETECTION_CONFIG,
    REQUIRED_LINE_COLUMNS,
    BGLModelBundle,
    _decimal_is_exact_int,
    _is_disallowed_dtype,
    _parse_exact_decimal,
    _require_int,
    resolve_config_path,
    validate_epoch_series,
)
from src.service.config import get_settings
from src.storage import (
    PartialReplayError,
    TimeOverlapError,
    check_replay_compatibility,
    check_time_overlap,
    insert_alerts,
    upsert_log_windows,
    windows_df_to_db_rows,
)
from src.storage.pg_alerts import _normalize_source


@dataclass
class FitBundleSummary:
    output_dir: str
    source: str
    n_total_lines: int
    n_train_clean_lines: int
    n_gap_lines: int
    n_test_locked_lines: int
    train_start_epoch: int
    train_end_epoch: int
    test_start_epoch: int
    test_end_epoch: int
    buffer_gap_seconds: float
    n_train_windows: int
    n_templates: int
    elapsed_sec: float

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PipelineRunSummary:
    source: str
    n_lines_read: int = 0
    n_lines_parsed: int = 0
    n_lines_quarantined: int = 0
    min_epoch: int | None = None
    max_epoch: int | None = None
    overlap_checked: bool = False
    overlap_detected: bool = False
    n_loki_pushed: int = 0
    n_loki_batches: int = 0
    loki_flushed: bool = False
    n_windows: int = 0
    n_raw_alerts: int = 0
    n_deduped_alerts: int = 0
    counts_by_detector: dict[str, int] = field(default_factory=dict)
    n_pg_windows_upserted: int = 0
    n_pg_alerts_inserted: int = 0
    n_pg_alerts_skipped: int = 0
    out_alerts_json: str | None = None
    timings_sec: dict[str, float] = field(default_factory=dict)
    elapsed_sec: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


class PipelineExecutionError(RuntimeError):
    """Raised when pipeline fails after PostgreSQL commit or Loki push has started."""

    def __init__(self, message: str, *, summary: PipelineRunSummary):
        self.summary = summary
        super().__init__(message)


def _validate_loki_line_no(series: pd.Series) -> pd.Series:
    error = "line_no must contain integers in [0, 2**64)"
    if _is_disallowed_dtype(series) or (
        isinstance(series.dtype, pd.CategoricalDtype) and _is_disallowed_dtype(series.cat.categories)
    ):
        raise ValueError(error)
    if pd.api.types.is_integer_dtype(series.dtype):
        if series.isna().any() or (series < 0).any():
            raise ValueError(error)
        return series.astype("uint64")

    # Float promotion can collapse distinct line numbers above 2**53.
    values = []
    for value in series:
        number = _parse_exact_decimal(value, "line_no")
        if not 0 <= number < 2**64 or not _decimal_is_exact_int(number):
            raise ValueError(error)
        values.append(int(number))
    return pd.Series(values, index=series.index, dtype="uint64")


def _read_lines(path, fmt, start_line, max_lines, quarantine_path):
    if fmt == "csv":
        try:
            with pd.read_csv(
                path, usecols=LINE_COLUMNS.__contains__, keep_default_na=False, dtype=str,
                chunksize=50_000, nrows=max_lines, skiprows=range(1, start_line + 1),
            ) as reader:
                chunks = []
                for chunk in reader:
                    # Float inference can round fractional epochs or turn a nonzero label into zero.
                    for col in ("ts_epoch", "gt_is_alert"):
                        if col in chunk:
                            chunk[col] = validate_epoch_series(chunk[col], col)
                    if "line_no" in chunk:
                        chunk["line_no"] = _validate_loki_line_no(chunk["line_no"])
                    chunks.append(chunk)
        except pd.errors.EmptyDataError:
            chunks = []
    elif fmt == "log":
        records = iter_parse_bgl(path, start_line=start_line, max_lines=max_lines, quarantine_path=quarantine_path)
        chunks = []
        while batch := list(islice(records, 50_000)):
            chunks.append(pd.DataFrame.from_records(batch, columns=LINE_COLUMNS))
    else:
        raise ValueError("input_format must be auto, csv or log")
    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(columns=LINE_COLUMNS)


def fit_bgl_bundle(
    input_path, output_dir="models/bgl", *, input_format="auto", source="bgl", train_ratio=0.8,
    buffer_gap_mins=60, episodes_path=None, max_lines=None, quarantine_path=None, drain3_config=None,
    detection_config=None, experiment_config=None, if_features=None, min_train_rows=50, fill_empty=True,
) -> FitBundleSummary:
    started = perf_counter()
    source = _normalize_source(source)
    try:
        ratio = float(train_ratio)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("train_ratio must be between 0 and 1") from exc
    if isinstance(train_ratio, bool) or not 0 < ratio < 1:
        raise ValueError("train_ratio must be between 0 and 1")
    if max_lines is not None:
        _require_int(max_lines, "max_lines", min_value=0)
    config_path = resolve_config_path(detection_config, DEFAULT_DETECTION_CONFIG)
    with open(config_path, encoding="utf-8") as config:
        settings = yaml.load(config, Loader=_DetectionConfigLoader) or {}
    engine = settings.get("alert_engine") or {}
    win_sec = _require_int(engine.get("window_duration_sec", 300), "alert_engine.window_duration_sec", min_value=1)
    if input_format == "auto":
        input_format = "csv" if Path(input_path).suffix.lower() == ".csv" else "log"
    lines = _read_lines(input_path, input_format, 0, max_lines, quarantine_path)
    if lines.empty:
        raise ValueError("No parsed BGL lines to fit")
    if "gt_is_alert" in lines:
        if not lines["gt_is_alert"].isin([0, 1]).all():
            raise ValueError("gt_is_alert must contain only 0 or 1")
    elif "gt_alert_type" in lines:
        lines["gt_is_alert"] = (~lines["gt_alert_type"].str.strip().str.upper().isin(["-", "NORMAL"])).astype("int8")
    else:
        raise ValueError("Clean training requires gt_is_alert or gt_alert_type")

    episodes = pd.read_csv(episodes_path, keep_default_na=False) if episodes_path is not None else None
    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=buffer_gap_mins, clean_train_only=True, timestamp_col="ts_epoch",
        anomaly_col="gt_is_alert", episodes_df=episodes, window_duration_sec=win_sec,
    )
    split = splitter.split_holdout_by_time if episodes is None else splitter.split_holdout_by_episodes
    fold = next(split(lines, train_ratio=ratio), None)
    if fold is None:
        raise ValueError("No valid holdout fold with clean training data, buffer gap and test data")
    bundle = BGLModelBundle.fit_from_clean_train(
        fold.train_df, drain3_config=drain3_config, detection_config=config_path,
        experiment_config=experiment_config, if_features=if_features, min_train_rows=min_train_rows,
        fill_empty=fill_empty, source=source,
    )
    bundle.save(output_dir)
    return FitBundleSummary(
        output_dir=str(output_dir), source=bundle.source, n_total_lines=len(lines),
        n_train_clean_lines=len(fold.train_df), n_gap_lines=len(fold.gap_df), n_test_locked_lines=len(fold.test_df),
        train_start_epoch=bundle.train_range_epoch[0], train_end_epoch=bundle.train_range_epoch[1],
        test_start_epoch=int(fold.test_df["ts_epoch"].min()), test_end_epoch=int(fold.test_df["ts_epoch"].max()),
        buffer_gap_seconds=fold.buffer_gap_seconds, n_train_windows=bundle.n_train_windows,
        n_templates=len(bundle.train_counts), elapsed_sec=perf_counter() - started,
    )


def _connect_pg():
    import psycopg

    settings = get_settings()
    return psycopg.connect(
        host=settings.postgres_host, port=settings.postgres_port, dbname=settings.postgres_db,
        user=settings.postgres_user, password=settings.postgres_password, connect_timeout=5,
    )


@contextmanager
def _write_transaction(conn):
    if getattr(conn, "autocommit", False):
        with conn.transaction():
            yield
    else:
        # The overlap SELECT may have opened a transaction. A nested transaction would only release a savepoint.
        try:
            yield
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def run_bgl_pipeline(
    *, log_path=None, csv_path=None, lines_df=None, bundle=None, bundle_dir="models/bgl", source=None,
    start_line=0, max_lines=None, quarantine_path=None, fill_empty=True, enable_template_rules=True,
    detection_config=None, strict_config: bool = False,
    push_to_loki=False, loki_client=None, loki_url=None, loki_batch_size=5000,
    loki_skip_pushed: int = 0,
    write_pg=False, pg_conn=None, check_overlap=True, on_overlap="error", include_ground_truth=False,
    pg_chunk_size=1000, out_alerts_json=None,
) -> PipelineRunSummary:
    started = perf_counter()
    if sum(value is not None for value in (log_path, csv_path, lines_df)) != 1:
        raise ValueError("Provide exactly one of log_path, csv_path or lines_df")
    if on_overlap not in ("error", "allow"):
        raise ValueError("on_overlap must be error or allow")
    for name, size in (("loki_batch_size", loki_batch_size), ("pg_chunk_size", pg_chunk_size)):
        if type(size) is not int or size < 1:
            raise ValueError(f"{name} must be a positive integer")
    _require_int(start_line, "start_line", min_value=0)
    if max_lines is not None:
        _require_int(max_lines, "max_lines", min_value=0)
    if type(include_ground_truth) is not bool:
        raise ValueError("include_ground_truth must be a bool")
    if type(check_overlap) is not bool:
        raise ValueError("check_overlap must be a bool")
    if type(strict_config) is not bool:
        raise ValueError("strict_config must be a bool")
    loki_skip_pushed = _require_int(loki_skip_pushed, "loki_skip_pushed", min_value=0)
    if loki_skip_pushed > 0:
        if not push_to_loki:
            raise ValueError("loki_skip_pushed requires push_to_loki=True")
        if write_pg:
            raise ValueError("loki_skip_pushed cannot be combined with write_pg=True")
    if (write_pg or push_to_loki) and not check_overlap:
        logging.getLogger(__name__).warning(
            "PostgreSQL overlap and replay checks disabled (write_pg=%s, push_to_loki=%s). "
            "Replaying overlapping or partial windows may overwrite counts or duplicate alerts/logs.",
            write_pg,
            push_to_loki,
        )
    if bundle is None:
        bundle = BGLModelBundle.load(bundle_dir)
    source = _normalize_source(bundle.source if source is None else source)
    summary = PipelineRunSummary(source)
    last = started

    def mark(stage):
        nonlocal last
        now = perf_counter()
        summary.timings_sec[stage] = now - last
        last = now

    mark("load_bundle")
    resolved_config = _resolve_detection_config(
        bundle, detection_config_path=detection_config, strict_config=strict_config,
    )
    mark("preflight_config")
    stop = None if max_lines is None else start_line + max_lines
    if lines_df is not None:
        parsed = lines_df.iloc[start_line:stop].copy()
    elif csv_path is not None:
        parsed = _read_lines(csv_path, "csv", start_line, max_lines, None)
    else:
        parsed = _read_lines(log_path, "log", start_line, max_lines, quarantine_path)
    if loki_skip_pushed > len(parsed):
        raise ValueError(f"loki_skip_pushed ({loki_skip_pushed}) exceeds parsed line count ({len(parsed)})")
    summary.n_lines_parsed = summary.n_lines_read = len(parsed)
    if log_path is not None:
        if quarantine_path is not None:
            summary.n_lines_read += count_lines(quarantine_path)
        else:
            # iter_parse_bgl yields only valid lines, including when malformed lines trail the last record.
            with open(log_path, encoding="utf-8", errors="replace") as raw:
                summary.n_lines_read = sum(1 for _ in islice(raw, start_line, stop))
        summary.n_lines_quarantined = summary.n_lines_read - len(parsed)
    mark("parse")

    def finish(alerts):
        if out_alerts_json is not None:
            path = Path(out_alerts_json)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps([a.to_dict() for a in alerts], ensure_ascii=False), encoding="utf-8")
            summary.out_alerts_json = str(path)
            mark("export_json")
        summary.elapsed_sec = perf_counter() - started
        return summary

    if len(parsed) == 0:
        return finish([])
    if parsed.columns.has_duplicates or not set(REQUIRED_LINE_COLUMNS).issubset(parsed):
        raise ValueError(f"Expected unique line columns including {REQUIRED_LINE_COLUMNS}")
    parsed["ts_epoch"] = validate_epoch_series(parsed["ts_epoch"])
    lo, hi = int(parsed.ts_epoch.min()), int(parsed.ts_epoch.max())
    summary.min_epoch, summary.max_epoch = lo, hi
    if push_to_loki:
        payload = parsed[list(REQUIRED_LINE_COLUMNS)].copy()
        payload.insert(0, "source", source)
        numbers = _validate_loki_line_no(parsed["line_no"]) if "line_no" in parsed else range(len(parsed))
        payload.insert(0, "line_no", numbers)
        payload = payload.reset_index(drop=True).sort_values(["ts_epoch", "line_no"], kind="stable")
        if loki_skip_pushed > 0:
            payload = payload.iloc[loki_skip_pushed:]
        mark("prepare_loki")

    first_window, last_window = lo - lo % bundle.win_sec, hi - hi % bundle.win_sec
    overlap = None
    owned_conn = (write_pg or (push_to_loki and check_overlap)) and pg_conn is None
    conn = _connect_pg() if owned_conn else pg_conn
    committed = loki_started = False
    try:
        with closing(conn) if owned_conn else nullcontext():
            if check_overlap and conn is not None:
                overlap = check_time_overlap(conn, source, first_window, last_window)
                summary.overlap_checked = True
                summary.overlap_detected = overlap.has_overlap
                if overlap.has_overlap and on_overlap == "error":
                    raise TimeOverlapError(source, overlap.min_epoch, overlap.max_epoch, overlap.overlap_count)
                mark("check_overlap")

            windows = bundle.extract_windows(parsed, fill_empty=fill_empty)
            summary.n_windows = len(windows)
            mark("extract_windows")
            detection = DetectorAlertPipeline(
                bundle, enable_template_rules=enable_template_rules, detection_config_path=detection_config,
                strict_config=strict_config, _resolved_config=resolved_config,
            ).detect(windows, source=source)
            summary.n_raw_alerts = len(detection.raw_alerts)
            summary.n_deduped_alerts = len(detection.deduped_alerts)
            summary.counts_by_detector = detection.counts_by_detector
            mark("detect")
            rows = windows_df_to_db_rows(windows, source=source, include_ground_truth=include_ground_truth)
            if overlap is not None and overlap.has_overlap and on_overlap == "allow":
                check_replay_compatibility(conn, source, first_window, last_window, rows, detection.deduped_alerts)
            mark("validate_windows")

            if write_pg:
                with _write_transaction(conn):
                    summary.n_pg_windows_upserted = upsert_log_windows(
                        conn, rows, chunk_size=pg_chunk_size, update_ground_truth=include_ground_truth,
                    )
                    summary.n_pg_alerts_inserted, summary.n_pg_alerts_skipped = insert_alerts(
                        conn, detection.deduped_alerts, chunk_size=pg_chunk_size,
                    )
                committed = True
                mark("write_pg")

        if push_to_loki:
            loki_started = True
            if loki_client is None:
                loki_client = LokiClient(base_url=loki_url or get_settings().loki_url)
            for start in range(0, len(payload), loki_batch_size):
                batch = payload.iloc[start:start + loki_batch_size]
                loki_client.push(batch)
                summary.n_loki_pushed += len(batch)
                summary.n_loki_batches += 1
            loki_client.flush()
            summary.loki_flushed = True
            mark("loki")

        return finish(detection.deduped_alerts)
    except Exception as exc:
        if not committed and not loki_started:
            raise
        summary.elapsed_sec = perf_counter() - started
        raise PipelineExecutionError(
            f"{exc} (pg_windows_upserted={summary.n_pg_windows_upserted}, "
            f"pg_alerts_inserted={summary.n_pg_alerts_inserted}, pg_alerts_skipped={summary.n_pg_alerts_skipped}, "
            f"loki_pushed={summary.n_loki_pushed}, loki_flushed={summary.loki_flushed})",
            summary=summary,
        ) from exc
