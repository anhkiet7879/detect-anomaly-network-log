import pytest
import pandas as pd

from src.evaluation.splitter import TimeSeriesDataSplitter


@pytest.fixture
def sample_df():
    """Tao du lieu gia lap theo thoi gian."""
    base_ts = 1_700_000_000

    df = pd.DataFrame({
        "win": [base_ts + i * 600 for i in range(200)],
        "y": [0] * 200,
        "feature": range(200),
    })

    # Tao cac mau bat thuong
    df.loc[[2, 4, 180], "y"] = 1

    return df

@pytest.mark.xfail(
    reason="Waiting for splitter owner to decide/fix minimum 60-minute buffer",
    strict=False,
)
def test_buffer_gap_must_be_at_least_60_minutes():
    """Kiem tra buffer gap toi thieu 60 phut."""

    # Hien tai splitter chua chan gia tri duoi 60.
    # Test nay se phat hien loi do.
    with pytest.raises(ValueError):
        TimeSeriesDataSplitter(buffer_gap_mins=30)

    splitter = TimeSeriesDataSplitter(buffer_gap_mins=60)

    assert splitter.buffer_gap_seconds == 3600


def test_clean_train_only_removes_anomalies(sample_df):
    """Train khong duoc chua mau bat thuong khi clean_train_only=True."""

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=True,
        timestamp_col="win",
        anomaly_col="y",
    )

    fold = next(
        splitter.split_holdout_by_time(
            sample_df,
            train_ratio=0.5,
        )
    )

    assert not fold.train_df.empty
    assert (fold.train_df["y"] == 0).all()
    assert fold.clean_train_applied is True


def test_train_always_before_test(sample_df):
    """Train phai nam truoc Test theo thoi gian."""

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=False,
        timestamp_col="win",
    )

    fold = next(
        splitter.split_holdout_by_time(
            sample_df,
            train_ratio=0.5,
        )
    )

    assert not fold.train_df.empty
    assert not fold.test_df.empty

    assert fold.train_df["win"].max() < fold.test_df["win"].min()

    actual_gap = fold.test_start_ts - fold.train_end_ts

    assert actual_gap >= 3600


def test_episode_is_not_split_between_train_and_test():
    """Mot episode khong duoc chia vao ca Train va Test."""

    base_ts = 1_700_000_000

    rows = []
    episodes = []

    for episode_id in range(6):
        start_ts = base_ts + episode_id * 7200
        end_ts = start_ts + 1200

        episodes.append({
            "episode_id": episode_id,
            "start_ts": start_ts,
            "end_ts": end_ts,
        })

        for offset in [0, 600, 1200]:
            rows.append({
                "win": start_ts + offset,
                "y": 1,
                "episode_id": episode_id,
            })

    df = pd.DataFrame(rows)
    episodes_df = pd.DataFrame(episodes)

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=False,
        timestamp_col="win",
        anomaly_col="y",
        episodes_df=episodes_df,
    )

    fold = next(
        splitter.split_holdout_by_episodes(
            df,
            train_ratio=0.5,
        )
    )

    train_ids = set(fold.train_df["episode_id"])
    test_ids = set(fold.test_df["episode_id"])

    assert train_ids.isdisjoint(test_ids)

    for episode_id in range(6):
        in_train = (
            fold.train_df["episode_id"] == episode_id
        ).sum()

        in_test = (
            fold.test_df["episode_id"] == episode_id
        ).sum()

        assert (
            (in_train == 3 and in_test == 0)
            or (in_train == 0 and in_test == 3)
        )
# =========================================================
# FIXTURE: DU LIEU KIEM THU CROSS-VALIDATION
# =========================================================

@pytest.fixture
def sample_data():
    """
    Tao du lieu log theo chu ky 5 phut trong 48 gio.
    Moi Episode keo dai 30 phut.
    """

    interval = 300
    total_rows = 576
    start_time = 1_700_000_000

    timestamps = [
        start_time + i * interval
        for i in range(total_rows)
    ]

    df = pd.DataFrame({
        "ts_epoch": timestamps,
        "y": [0] * total_rows,
        "f_n_logs": [10] * total_rows,
        "f_n_nodes": [5] * total_rows,
    })

    episodes = []

    for i in range(24):
        episode_start = start_time + i * 7200 + 3600

        episodes.append({
            "episode_id": f"EP_{i + 1}",
            "start_ts": episode_start,
            "end_ts": episode_start + 1800,
        })

    episodes_df = pd.DataFrame(episodes)

    return df, episodes_df


# =========================================================
# HAM HO TRO KIEM TRA EPISODE VA TIME LEAKAGE
# =========================================================

def count_complete_episodes(df, episodes_df):
    """Dem so Episode nam tron trong khoang thoi gian DataFrame."""

    if df.empty:
        return 0

    data_start = df["ts_epoch"].min()
    data_end = df["ts_epoch"].max()

    complete_episodes = episodes_df[
        (episodes_df["start_ts"] >= data_start)
        & (episodes_df["end_ts"] <= data_end)
    ]

    return len(complete_episodes)


def check_no_time_leakage(fold, buffer_seconds=3600):
    """Kiem tra Train va Validation khong chong lan thoi gian."""

    train_df = fold.train_df
    test_df = fold.test_df

    assert not train_df.empty, "Train khong duoc rong"
    assert not test_df.empty, "Validation khong duoc rong"

    train_times = set(train_df["ts_epoch"])
    test_times = set(test_df["ts_epoch"])

    assert train_times.isdisjoint(test_times), (
        "Phat hien timestamp bi trung giua Train va Validation"
    )

    train_end = train_df["ts_epoch"].max()
    test_start = test_df["ts_epoch"].min()

    assert test_start > train_end, (
        "Validation khong nam sau Train"
    )

    actual_gap = test_start - train_end

    assert actual_gap >= buffer_seconds, (
        f"Khoang dem khong du 60 phut: {actual_gap} giay"
    )


# =========================================================
# TEST: EXPANDING WINDOW CROSS-VALIDATION
# =========================================================

def test_expanding_cv_no_data_leakage_and_enough_episodes(sample_data):

    df, episodes_df = sample_data

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=True,
        timestamp_col="ts_epoch",
        anomaly_col="y",
        episodes_df=episodes_df,
    )

    folds = list(
        splitter.split_expanding_cv(
            df,
            n_splits=4,
            min_train_ratio=0.4,
        )
    )

    assert len(folds) == 4, (
        f"Expanding CV phai co 4 folds, hien tai co {len(folds)}"
    )

    for fold in folds:

        check_no_time_leakage(fold)

        train_episode_count = count_complete_episodes(
            fold.train_df,
            episodes_df,
        )

        test_episode_count = count_complete_episodes(
            fold.test_df,
            episodes_df,
        )

        assert train_episode_count >= 1, (
            f"Fold {fold.fold_idx}: Train khong co Episode hoan chinh"
        )

        assert test_episode_count >= 1, (
            f"Fold {fold.fold_idx}: Validation khong co Episode hoan chinh"
        )


# =========================================================
# TEST: ROLLING WINDOW CROSS-VALIDATION
# =========================================================

def test_rolling_cv_no_data_leakage_and_enough_episodes(sample_data):

    df, episodes_df = sample_data

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=True,
        timestamp_col="ts_epoch",
        anomaly_col="y",
        episodes_df=episodes_df,
    )

    folds = list(
        splitter.split_rolling_cv(
            df,
            n_splits=4,
            train_window_ratio=0.4,
            test_window_ratio=0.15,
        )
    )

    assert len(folds) == 4, (
        f"Rolling CV phai co 4 folds, hien tai co {len(folds)}"
    )

    for fold in folds:

        check_no_time_leakage(fold)

        train_episode_count = count_complete_episodes(
            fold.train_df,
            episodes_df,
        )

        test_episode_count = count_complete_episodes(
            fold.test_df,
            episodes_df,
        )

        assert train_episode_count >= 1, (
            f"Fold {fold.fold_idx}: Train khong co Episode hoan chinh"
        )

        assert test_episode_count >= 1, (
            f"Fold {fold.fold_idx}: Validation khong co Episode hoan chinh"
        )