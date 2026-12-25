import pandas as pd
import pytest

from scripts.generate_synthetic_faults import (
    generate_synthetic_logs,
    generate_scenarios,
    inject_missing_segment,
    inject_duplicates,
    inject_timestamp_shift,
)
from src.features.window_features import add_window_column


EXPECTED_COLUMNS = [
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

@pytest.fixture
def baseline():
    return generate_synthetic_logs(n_rows=120, seed=42)


def test_generate_synthetic_logs_has_expected_schema(baseline):
    assert list(baseline.columns) == EXPECTED_COLUMNS
    assert len(baseline) == 120
    assert baseline["line_no"].is_unique


def test_generate_synthetic_logs_is_reproducible():
    first = generate_synthetic_logs(n_rows=120, seed=42)
    second = generate_synthetic_logs(n_rows=120, seed=42)

    pd.testing.assert_frame_equal(first, second)


def test_missing_logs_removes_only_selected_time_segment(baseline):
    start = int(baseline["ts_epoch"].min()) + 600
    end = start + 300

    result = inject_missing_segment(baseline, start, end)

    assert len(result) == len(baseline) - 10
    assert not result["ts_epoch"].between(
        start, end, inclusive="left"
    ).any()

    # Các dòng ngoài khoảng bị xóa phải được giữ nguyên.
    expected = baseline.loc[
        ~baseline["ts_epoch"].between(start, end, inclusive="left")
    ].reset_index(drop=True)

    pd.testing.assert_frame_equal(
        result.reset_index(drop=True), expected
    )


def test_duplicate_logs_add_exact_copies(baseline):
    result = inject_duplicates(baseline, [10, 11, 12])

    assert len(result) == len(baseline) + 3
    assert result.duplicated(subset=EXPECTED_COLUMNS).sum() == 3

def test_timestamp_shift_changes_only_selected_rows(baseline):
    selected_ids = [30, 31, 32]
    result = inject_timestamp_shift(baseline, selected_ids, 600)

    original = baseline.set_index("line_no")["ts_epoch"]
    changed = result.set_index("line_no")["ts_epoch"]

    for line_no in selected_ids:
        assert changed.loc[line_no] - original.loc[line_no] == 600

    shifted = result.set_index("line_no")

    for line_no in selected_ids:
        expected_utc = pd.to_datetime(
            shifted.loc[line_no, "ts_epoch"],
            unit="s",
            utc=True,
        ).strftime("%Y-%m-%dT%H:%M:%SZ")

        assert shifted.loc[line_no, "ts_utc"] == expected_utc
        assert shifted.loc[line_no, "ts_utc"].endswith("Z")

    unchanged_ids = [
        line_no for line_no in baseline["line_no"]
        if line_no not in selected_ids
    ]

    pd.testing.assert_series_equal(
        changed.loc[unchanged_ids],
        original.loc[unchanged_ids],
    )

    original_utc = baseline.set_index("line_no")["ts_utc"]

    for line_no in unchanged_ids:
        assert shifted.loc[line_no, "ts_utc"] == original_utc.loc[line_no]
def test_all_scenarios_preserve_required_schema(baseline):
    scenarios = generate_scenarios(baseline)

    assert set(scenarios) == {
        "baseline",
        "missing_logs",
        "duplicate_logs",
        "timestamp_shift",
    }

    for data in scenarios.values():
        assert list(data.columns) == EXPECTED_COLUMNS


def test_missing_logs_changes_five_minute_window_counts(baseline):
    start = int(baseline["ts_epoch"].min()) + 600
    end = start + 300

    missing = inject_missing_segment(baseline, start, end)

    baseline_windows = add_window_column(baseline)
    missing_windows = add_window_column(missing)

    baseline_counts = baseline_windows.groupby("win").size()
    missing_counts = missing_windows.groupby("win").size()

    assert baseline_counts.sum() - missing_counts.sum() == 10
    assert (
        baseline_counts.reindex(missing_counts.index).sum()
        >= missing_counts.sum()
    )


def test_invalid_missing_interval_raises_error(baseline):
    with pytest.raises(ValueError):
        inject_missing_segment(baseline, 200, 100)


def test_unknown_duplicate_line_number_raises_error(baseline):
    with pytest.raises(ValueError):
        inject_duplicates(baseline, [9999])


def test_zero_timestamp_shift_raises_error(baseline):
    with pytest.raises(ValueError):
        inject_timestamp_shift(baseline, [30], 0)


def test_synthetic_severity_map_matches_parser():
    from scripts.generate_synthetic_faults import SEVERITY_MAP
    from src.parser import bgl_parse_v2

    assert SEVERITY_MAP == bgl_parse_v2.SEVERITY_MAP
    assert SEVERITY_MAP is bgl_parse_v2.SEVERITY_MAP
    assert SEVERITY_MAP["FAILURE"] == 1
    assert SEVERITY_MAP["SEVERE"] == 2
    assert SEVERITY_MAP["FATAL"] == 2
    assert SEVERITY_MAP["ERROR"] == 3
    assert SEVERITY_MAP["WARNING"] == 4
    assert SEVERITY_MAP["INFO"] == 6


def _assert_severity_norm(data):
    from src.parser import bgl_parse_v2

    for severity, value in (("FAILURE", 1), ("SEVERE", 2)):
        rows = data["severity_raw"] == severity
        assert rows.any(), severity
        assert (data.loc[rows, "severity_norm"] == value).all(), severity

    assert data["severity_norm"].tolist() == [
        bgl_parse_v2.SEVERITY_MAP[s] for s in data["severity_raw"]
    ]


def test_synthetic_severity_norm_in_baseline_and_scenarios(baseline):
    _assert_severity_norm(baseline)
    for data in generate_scenarios(baseline).values():
        _assert_severity_norm(data)


def test_standalone_cli_severity_norm(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    script_path = Path(__file__).resolve().parents[1] / "scripts" / "generate_synthetic_faults.py"
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, str(script_path), "--output-dir", str(tmp_path)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    _assert_severity_norm(pd.read_csv(tmp_path / "baseline.csv"))
