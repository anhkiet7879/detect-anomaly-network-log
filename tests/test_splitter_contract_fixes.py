"""Unit tests bổ sung cho các bản vá hợp đồng của src/evaluation/splitter.py (PR #95)."""

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from src.evaluation.splitter import TimeSeriesDataSplitter, normalize_timestamp_series


def test_normalize_timestamp_series_accepts_python_datetime_objects():
    t0 = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    t1_plus7 = datetime(2026, 1, 1, 7, 5, tzinfo=timezone(timedelta(hours=7)))
    s_aware = pd.Series([t0, t1_plus7], dtype=object)

    epochs_aware = normalize_timestamp_series(s_aware)
    assert epochs_aware.tolist() == [t0.timestamp(), t0.timestamp() + 300.0]

    s_naive = pd.Series([datetime(2026, 1, 1, 0, 0), datetime(2026, 1, 1, 0, 5)], dtype=object)
    epochs_naive = normalize_timestamp_series(s_naive)
    assert epochs_naive.tolist() == [t0.timestamp(), t0.timestamp() + 300.0]

    s_mixed_tz = pd.Series([datetime(2026, 1, 1, 0, 0), datetime(2026, 1, 1, 0, 5, tzinfo=timezone.utc)], dtype=object)
    epochs_mixed = normalize_timestamp_series(s_mixed_tz)
    assert epochs_mixed.tolist() == [t0.timestamp(), t0.timestamp() + 300.0]


@pytest.mark.parametrize(
    "bad_values",
    [
        [datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc), pd.NaT],
        [datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc), None],
        [datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc), 1767225900],
        [True, False],
    ],
)
def test_normalize_timestamp_series_rejects_invalid_datetime_inputs(bad_values):
    series = pd.Series(bad_values, dtype=object)
    with pytest.raises(ValueError):
        normalize_timestamp_series(series)


@pytest.mark.parametrize("tz", [None, "UTC"])
def test_split_holdout_by_episodes_accepts_datetime64_episode_bounds(tz):
    base_ts = 1_700_000_000
    df = pd.DataFrame(
        {
            "win": [base_ts + i * 300 for i in range(60)],
            "y": [0] * 60,
        }
    )

    ep_starts = [base_ts + 600, base_ts + 9000, base_ts + 13500]
    ep_ends = [s + 600 for s in ep_starts]
    episodes_df = pd.DataFrame(
        {
            "episode_id": ["ep1", "ep2", "ep3"],
            "start_ts": pd.to_datetime(ep_starts, unit="s", utc=(tz == "UTC")),
            "end_ts": pd.to_datetime(ep_ends, unit="s", utc=(tz == "UTC")),
        }
    )

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=False,
        timestamp_col="win",
        anomaly_col="y",
        episodes_df=episodes_df,
        window_duration_sec=300.0,
    )
    folds = list(splitter.split_holdout_by_episodes(df, train_ratio=0.6))

    assert len(folds) == 1
    fold = folds[0]
    assert fold.test_start_ts - fold.train_end_ts >= 3600
    assert fold.train_end_ts >= ep_ends[0]
    assert fold.test_start_ts <= ep_starts[1]


def test_apply_clean_train_unions_y_and_gt_is_alert_when_default_y():
    base_ts = 1_700_000_000
    train_df = pd.DataFrame(
        {
            "win": [base_ts, base_ts + 300, base_ts + 600, base_ts + 900],
            "y": pd.Series([0, 1, 0, pd.NA], dtype="Int64"),
            "gt_is_alert": [0, 0, 1, 0],
        }
    )
    splitter = TimeSeriesDataSplitter(
        clean_train_only=True,
        timestamp_col="win",
        anomaly_col="y",
        window_duration_sec=300.0,
    )

    cleaned = splitter._apply_clean_train(train_df)
    assert cleaned["win"].tolist() == [base_ts]


def test_apply_clean_train_respects_custom_anomaly_col():
    base_ts = 1_700_000_000
    train_df = pd.DataFrame(
        {
            "win": [base_ts, base_ts + 300, base_ts + 600],
            "custom_label": [0, 1, 0],
            "gt_is_alert": [0, 0, 1],
        }
    )
    splitter = TimeSeriesDataSplitter(
        clean_train_only=True,
        timestamp_col="win",
        anomaly_col="custom_label",
        window_duration_sec=300.0,
    )

    cleaned = splitter._apply_clean_train(train_df)
    assert cleaned["win"].tolist() == [base_ts, base_ts + 600]


def test_apply_clean_train_handles_nullable_boolean_with_na():
    base_ts = 1_700_000_000
    train_df = pd.DataFrame(
        {
            "win": [base_ts, base_ts + 300, base_ts + 600],
            "gt_is_alert": pd.Series([False, pd.NA, True], dtype="boolean"),
        }
    )
    splitter = TimeSeriesDataSplitter(
        clean_train_only=True,
        timestamp_col="win",
        anomaly_col="y",
        window_duration_sec=300.0,
    )

    cleaned = splitter._apply_clean_train(train_df)
    assert cleaned["win"].tolist() == [base_ts]


@pytest.mark.parametrize(
    "bad_gap",
    [
        59,
        59.9,
        0,
        -10,
        True,
        False,
        np.bool_(True),
        None,
        "60",
        float("nan"),
        float("inf"),
        float("-inf"),
        1e308,
        10**400,
        60 + 0j,
    ],
)
def test_buffer_gap_mins_rejects_invalid_and_below_minimum(bad_gap):
    with pytest.raises(ValueError):
        TimeSeriesDataSplitter(buffer_gap_mins=bad_gap)


@pytest.mark.parametrize(
    "valid_gap, expected_seconds",
    [
        (60, 3600.0),
        (60.5, 3630.0),
        (90, 5400.0),
        (np.int8(60), 3600.0),
    ],
)
def test_buffer_gap_mins_accepts_valid_values(valid_gap, expected_seconds):
    splitter = TimeSeriesDataSplitter(buffer_gap_mins=valid_gap)
    assert splitter.buffer_gap_seconds == pytest.approx(expected_seconds)


@pytest.mark.parametrize("raw_value", ["30", "null", "true"])
def test_from_yaml_rejects_buffer_gap_below_60_and_null(tmp_path, raw_value):
    cfg_path = tmp_path / "experiment.yaml"
    cfg_path.write_text(
        f"leakage_prevention:\n  buffer_gap_mins: {raw_value}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        TimeSeriesDataSplitter.from_yaml(str(cfg_path))
