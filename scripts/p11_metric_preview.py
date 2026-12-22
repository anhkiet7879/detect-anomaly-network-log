"""Preview normalized P11 metric CSV; deliberately does not connect to a DB."""

import argparse
import csv
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import re
import sys

from src.storage.metric_windows import MetricSample, aggregate_metric_windows

FIELDS = ("source", "series_key", "ts_epoch_ms", "metric_name", "unit", "value")
_INTEGER = re.compile(r"-?[0-9]+")
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _parse_value(text: str) -> float | None:
    if text == "":
        return None
    if not _NUMBER.fullmatch(text):
        raise ValueError("value must be a decimal number or an empty cell")
    try:
        exact = Decimal(text)
        value = float(exact)
        if not math.isfinite(value) or (value == 0.0 and not exact.is_zero()):
            raise ValueError("value exceeds float64 range")
        if exact == exact.to_integral_value() and Decimal.from_float(value) != exact:
            raise ValueError("integral metric value is not exactly representable as float64")
    except (InvalidOperation, OverflowError) as exc:
        raise ValueError("value cannot be represented as float64") from exc
    return value


def read_normalized_samples(stream):
    """Read the exact six-column normalized contract, never a raw dataset."""
    reader = csv.reader(stream, strict=True)
    try:
        if tuple(next(reader, [])) != FIELDS:
            raise ValueError("Expected CSV header: " + ",".join(FIELDS))
        for row in reader:
            try:
                if len(row) != len(FIELDS):
                    raise ValueError("Expected exactly six columns")
                source, series, timestamp, metric, unit, value = row
                if not _INTEGER.fullmatch(timestamp):
                    raise ValueError("ts_epoch_ms must be an integer")
                yield MetricSample(source, series, int(timestamp), metric, unit, _parse_value(value))
            except ValueError as exc:
                raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
    except csv.Error as exc:
        raise ValueError(f"Invalid CSV near line {reader.line_num}: {exc}") from exc


def preview(path: Path, *, max_samples: int = 100_000) -> dict:
    """Bound memory; callers must supply complete windows, not truncated input."""
    if type(max_samples) is not int or max_samples < 1:
        raise ValueError("max_samples must be a positive integer")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        count = 0

        def bounded_samples():
            nonlocal count
            for sample in read_normalized_samples(stream):
                count += 1
                if count > max_samples:
                    raise ValueError("Sample limit exceeded; split input at complete window boundaries")
                yield sample

        windows = aggregate_metric_windows(bounded_samples())
    return {
        "input_samples": count,
        "unique_samples": sum(w.sample_count for w in windows),
        "windows": [{**asdict(w), "mean_value": w.mean_value} for w in windows],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True, help="Normalized CSV, not a raw TelecomTS/VNPT file")
    parser.add_argument("--max-samples", type=int, default=100_000)
    args = parser.parse_args(argv)
    try:
        result = preview(args.csv, max_samples=args.max_samples)
        print(json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2))
    except (ValueError, OSError) as exc:
        print(f"P11 preview failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
