"""Generate reproducible synthetic log fault-injection scenarios."""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.parser.bgl_parse_v2 import SEVERITY_MAP


LINE_COLUMNS = [
    "line_no",
    "source",
    "ts_epoch",
    "ts_utc",
    "node",
    "component",
    "log_type",
    "severity_raw",
    "severity_norm",
    "message",
    "gt_alert_type",
    "gt_is_alert",
]
DEFAULT_START_TS = 1117838400


def validate_log_data(lines):
    """Validate the required line-level log schema."""
    missing = [column for column in LINE_COLUMNS if column not in lines.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if lines["ts_epoch"].isna().any():
        raise ValueError("ts_epoch must not contain null values")

    if lines["line_no"].isna().any():
        raise ValueError("line_no must not contain null values")


def generate_synthetic_logs(n_rows=120, seed=42, start_ts=DEFAULT_START_TS):
    """Create deterministic synthetic line-level logs."""
    if n_rows < 40:
        raise ValueError("n_rows must be at least 40")

    rng = pd.Series(range(n_rows))
    severities = ["INFO", "WARNING", "SEVERE", "ERROR", "FATAL", "FAILURE"]
    components = ["KERNEL", "MMCS", "NETWORK"]

    severity_values = [
        severities[int(value)]
        for value in __import__("numpy").random.default_rng(seed).integers(
            0, len(severities), size=n_rows
        )
    ]

    alert_flags = (rng % 17 == 0).astype("int8")
    timestamps = start_ts + rng * 30

    lines = pd.DataFrame({
        "line_no": rng,
        "source": "synthetic",
        "ts_epoch": timestamps,
        "ts_utc": pd.to_datetime(
            timestamps, unit="s", utc=True
        ).dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "node": [f"node-{i % 4 + 1}" for i in range(n_rows)],
        "component": [components[i % len(components)] for i in range(n_rows)],
        "log_type": "",
        "severity_raw": severity_values,
        "severity_norm": [
            SEVERITY_MAP[severity] for severity in severity_values
        ],
        "message": [f"Synthetic log message {i}" for i in range(n_rows)],
        "gt_alert_type": [
            "SYNTHETIC_ALERT" if flag else "NORMAL"
            for flag in alert_flags
        ],
        "gt_is_alert": alert_flags,
    })

    return lines[LINE_COLUMNS].copy()


def inject_missing_segment(lines, start_ts, end_ts):
    """Remove logs whose timestamps are in [start_ts, end_ts)."""
    validate_log_data(lines)

    if start_ts >= end_ts:
        raise ValueError("start_ts must be earlier than end_ts")

    mask = lines["ts_epoch"].between(
        start_ts, end_ts, inclusive="left"
    )
    return lines.loc[~mask].copy()


def inject_duplicates(lines, line_numbers):
    """Duplicate selected log rows without changing their identifiers."""
    validate_log_data(lines)

    selected_ids = list(dict.fromkeys(line_numbers))
    selected = lines[lines["line_no"].isin(selected_ids)]

    missing_ids = set(selected_ids) - set(selected["line_no"])
    if missing_ids:
        raise ValueError(f"Unknown line_no values: {sorted(missing_ids)}")

    if not selected_ids:
        return lines.copy()

    return pd.concat([lines, selected], ignore_index=True)


def inject_timestamp_shift(lines, line_numbers, shift_seconds):
    """Shift timestamps of selected rows by a fixed number of seconds."""
    validate_log_data(lines)

    if not isinstance(shift_seconds, int) or shift_seconds == 0:
        raise ValueError("shift_seconds must be a non-zero integer")

    selected_ids = list(dict.fromkeys(line_numbers))
    missing_ids = set(selected_ids) - set(lines["line_no"])

    if missing_ids:
        raise ValueError(f"Unknown line_no values: {sorted(missing_ids)}")

    result = lines.copy()
    mask = result["line_no"].isin(selected_ids)

    result.loc[mask, "ts_epoch"] += shift_seconds

    result.loc[mask, "ts_utc"] = pd.to_datetime(
        result.loc[mask, "ts_epoch"],
        unit="s",
        utc=True,
    ).dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    return result

def generate_scenarios(lines):
    """Generate baseline and three independent fault scenarios."""
    validate_log_data(lines)

    start_ts = int(lines["ts_epoch"].min())

    scenarios = {
        "baseline": lines.copy(),
        "missing_logs": inject_missing_segment(
            lines,
            start_ts + 600,
            start_ts + 900,
        ),
        "duplicate_logs": inject_duplicates(
            lines,
            [10, 11, 12],
        ),
        "timestamp_shift": inject_timestamp_shift(
            lines,
            [30, 31, 32],
            600,
        ),
    }

    return scenarios


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic log fault-injection datasets."
    )
    parser.add_argument("--output-dir", default="data/synthetic")
    parser.add_argument("--rows", type=int, default=120)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    baseline = generate_synthetic_logs(
        n_rows=args.rows,
        seed=args.seed,
    )
    scenarios = generate_scenarios(baseline)

    manifest = {
        "seed": args.seed,
        "original_rows": len(baseline),
        "window_seconds": 300,
        "scenarios": {},
    }

    for name, data in scenarios.items():
        path = output_dir / f"{name}.csv"
        data.to_csv(path, index=False)

        manifest["scenarios"][name] = {
            "file": path.name,
            "rows": len(data),
        }

    manifest["fault_parameters"] = {
        "missing_interval_seconds": [600, 900],
        "duplicate_line_numbers": [10, 11, 12],
        "timestamp_shift_line_numbers": [30, 31, 32],
        "timestamp_shift_seconds": 600,
    }

    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )

    print("Synthetic fault-injection datasets generated:")
    for name, data in scenarios.items():
        print(f"  {name}: {len(data)} rows")

    print(f"Output directory: {output_dir.resolve()}")
    print(f"Manifest: {manifest_path.resolve()}")


if __name__ == "__main__":
    main()
