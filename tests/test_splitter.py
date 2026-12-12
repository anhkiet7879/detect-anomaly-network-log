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
        anomaly_col="y",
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
@pytest.fixture
def sample_data():
    """Tao du lieu gia lap de kiem thu Cross-validation."""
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
        episode_end = episode_start + 1800

        episodes.append({
            "episode_id": f"EP_{i + 1}",
            "start_ts": episode_start,
            "end_ts": episode_end,
        })

        # Danh dau cac timestamp thuoc episode la anomaly.
        df.loc[
            df["ts_epoch"].between(episode_start, episode_end),
            "y"
        ] = 1

    episodes_df = pd.DataFrame(episodes)

    return df, episodes_df


def count_complete_episodes(df, episodes_df, interval_seconds=300):
    """
    Chi dem episode neu tat ca timestamp cua episode
    deu co mat trong DataFrame.
    """
    if df.empty:
        return 0

    available_times = set(df["ts_epoch"].astype(int))
    complete_count = 0

    for _, episode in episodes_df.iterrows():
        expected_times = set(
            range(
                int(episode["start_ts"]),
                int(episode["end_ts"]) + 1,
                interval_seconds,
            )
        )

        if expected_times.issubset(available_times):
            complete_count += 1

    return complete_count


def check_no_time_leakage(fold, buffer_seconds=3600):
    """Kiem tra khong co ro ri du lieu theo thoi gian."""
    train_df = fold.train_df
    test_df = fold.test_df

    assert not train_df.empty
    assert not test_df.empty

    train_times = set(train_df["ts_epoch"])
    test_times = set(test_df["ts_epoch"])

    assert train_times.isdisjoint(test_times)

    train_end = train_df["ts_epoch"].max()
    test_start = test_df["ts_epoch"].min()

    assert test_start > train_end
    assert test_start - train_end >= buffer_seconds


def test_count_complete_episodes_requires_all_timestamps(sample_data):
    """Khong dem episode neu chi co mot phan timestamp."""
    df, episodes_df = sample_data

    episode = episodes_df.iloc[[0]]
    start = int(episode.iloc[0]["start_ts"])

    # Chi lay 3/7 timestamp cua episode.
    incomplete_df = df[
        df["ts_epoch"].isin([
            start,
            start + 300,
            start + 600,
        ])
    ]

    assert count_complete_episodes(incomplete_df, episode) == 0

    # Lay du ca 7 timestamp cua episode.
    complete_df = df[
        df["ts_epoch"].between(start, start + 1800)
    ]

    assert count_complete_episodes(complete_df, episode) == 1


def test_expanding_cv_no_data_leakage_and_clean_train(sample_data):
    """Kiem tra Expanding CV khong ro ri va Train da loai anomaly."""
    df, episodes_df = sample_data

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=True,
        episodes_df=episodes_df,
        timestamp_col="ts_epoch",
        anomaly_col="y",
    )

    folds = list(splitter.split_expanding_cv(
        df,
        n_splits=4,
        min_train_ratio=0.4,
    ))

    assert len(folds) == 4

    for fold in folds:
        check_no_time_leakage(fold)

        # Train sau khi clean khong duoc con anomaly.
        assert (fold.train_df["y"] == 0).all(), (
            f"Fold {fold.fold_idx}: Train van con anomaly"
        )

        # Test phai co it nhat mot episode day du.
        test_episode_count = count_complete_episodes(
            fold.test_df,
            episodes_df,
        )

        assert test_episode_count >= 1, (
            f"Fold {fold.fold_idx}: Test khong co episode day du"
        )


def test_rolling_cv_no_data_leakage_and_clean_train(sample_data):
    """Kiem tra Rolling CV khong ro ri va Train da loai anomaly."""
    df, episodes_df = sample_data

    splitter = TimeSeriesDataSplitter(
        buffer_gap_mins=60,
        clean_train_only=True,
        episodes_df=episodes_df,
        timestamp_col="ts_epoch",
    )

    folds = list(splitter.split_rolling_cv(
        df,
        n_splits=4,
        train_window_ratio=0.4,
        test_window_ratio=0.15,
    ))

    assert len(folds) == 4

    for fold in folds:
        check_no_time_leakage(fold)

        # Train sau khi clean khong duoc con anomaly.
        assert (fold.train_df["y"] == 0).all(), (
            f"Fold {fold.fold_idx}: Train van con anomaly"
        )

        # Test phai co it nhat mot episode day du.
        test_episode_count = count_complete_episodes(
            fold.test_df,
            episodes_df,
        )

        assert test_episode_count >= 1, (
            f"Fold {fold.fold_idx}: Test khong co episode day du"
        )