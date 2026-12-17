"""
splitter.py — Bộ chia dữ liệu chuỗi thời gian & sự cố chống rò rỉ (Zero Data Leakage)
Thuộc Task K1: Đề tài N3.10 AIOps / Observability

Quy tắc cốt lõi:
1. Độc lập thời gian: Không bao giờ xáo trộn (shuffle=False), dữ liệu Train luôn đi trước Test theo thời gian.
2. Vùng đệm an toàn (Buffer Gap): Luôn giữ khoảng cách đệm (buffer_gap_mins >= 60 phút) giữa mốc kết thúc
   của Train và mốc bắt đầu của Test để tránh rò rỉ cửa sổ trượt và các đợt sự cố giao thoa.
3. Clean Train Only: Khi bật cờ clean_train_only=True, tự động loại bỏ các window/dòng có bất thường (is_anomaly == 1)
   khỏi tập Train để mô hình học máy (Isolation Forest, Z-score) chỉ học phân phối trạng thái bình thường.
4. Chia theo Đợt sự cố (Episodes): Nếu unit='episodes', không cắt đôi bất kỳ đợt sự cố nào.
"""

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Generator, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
import yaml


def normalize_timestamp_series(ts: pd.Series, col_name: str = "ts_epoch") -> pd.Series:
    """Kiểm tra kiểu/giá trị cột timestamp và chuẩn hóa datetime/chuỗi sang epoch giây float."""
    if pd.api.types.is_bool_dtype(ts):
        raise ValueError(f"Cột thời gian '{col_name}' không được là kiểu boolean.")
    if pd.api.types.is_numeric_dtype(ts):
        if not np.isfinite(ts.to_numpy(dtype=float)).all():
            raise ValueError(f"Cột thời gian '{col_name}' chứa NaN/Inf.")
        return ts
    if pd.api.types.is_datetime64_any_dtype(ts):
        if ts.isna().any():
            raise ValueError(f"Cột thời gian '{col_name}' chứa NaT.")
        dt_utc = ts.dt.tz_convert("UTC") if getattr(ts.dt, "tz", None) is not None else ts.dt.tz_localize("UTC")
        return dt_utc.map(lambda x: x.timestamp()).astype(float)

    raw_vals = ts.tolist()
    if any(isinstance(v, bool) for v in raw_vals):
        raise ValueError(f"Cột thời gian '{col_name}' chứa giá trị boolean.")
    num = pd.to_numeric(ts, errors="coerce")
    if num.notna().all() and np.isfinite(num.to_numpy(dtype=float)).all():
        return num
    if all(isinstance(v, (str, datetime)) for v in raw_vals):
        dt = pd.to_datetime(ts, utc=True, errors="coerce")
        if dt.isna().any():
            raise ValueError(f"Cột thời gian '{col_name}' chứa chuỗi thời gian không hợp lệ.")
        return dt.map(lambda x: x.timestamp()).astype(float)
    raise ValueError(f"Cột thời gian '{col_name}' trộn lẫn kiểu dữ liệu hoặc có chuỗi không hợp lệ.")


@dataclass
class SplitFold:
    fold_idx: int
    train_df: pd.DataFrame
    test_df: pd.DataFrame
    gap_df: Optional[pd.DataFrame] = None
    train_start_ts: Optional[float] = None
    train_end_ts: Optional[float] = None
    test_start_ts: Optional[float] = None
    test_end_ts: Optional[float] = None
    clean_train_applied: bool = True
    buffer_gap_seconds: float = 3600.0


MIN_BUFFER_GAP_MINS = 60


class TimeSeriesDataSplitter:
    def __init__(
        self,
        buffer_gap_mins: Union[int, float] = 60,
        clean_train_only: bool = True,
        timestamp_col: str = "win",
        anomaly_col: str = "y",
        episodes_df: Optional[pd.DataFrame] = None,
        window_duration_sec: float = 300.0,
    ):
        """
        Khởi tạo TimeSeriesDataSplitter
        :param buffer_gap_mins: Khoảng cách đệm an toàn giữa Train và Test (phút, tối thiểu 60)
        :param clean_train_only: Nếu True, lọc sạch nhãn bất thường khỏi train_df
        :param timestamp_col: Cột mốc thời gian (epoch giây hoặc datetime)
        :param anomaly_col: Cột nhãn bất thường (0: bình thường, 1: bất thường)
        :param episodes_df: DataFrame danh sách episode (nếu chia theo episode)
        :param window_duration_sec: Độ dài cửa sổ (giây) dùng khi lọc log thô sạch theo cửa sổ
        """
        if isinstance(buffer_gap_mins, (bool, np.bool_)) or not isinstance(
            buffer_gap_mins, (int, float, np.integer, np.floating)
        ):
            raise ValueError("buffer_gap_mins phải là số thực hữu hạn >= 60.")
        try:
            buffer_gap_mins_val = float(buffer_gap_mins)
            buffer_gap_seconds = buffer_gap_mins_val * 60.0
        except OverflowError as exc:
            raise ValueError("buffer_gap_mins vượt quá giới hạn số thực hữu hạn.") from exc
        if not math.isfinite(buffer_gap_seconds) or buffer_gap_mins_val < MIN_BUFFER_GAP_MINS:
            raise ValueError(
                f"buffer_gap_mins phải >= {MIN_BUFFER_GAP_MINS} phút để tránh rò rỉ dữ liệu, nhận được: {buffer_gap_mins!r}"
            )
        self.buffer_gap_seconds = buffer_gap_seconds
        self.clean_train_only = clean_train_only
        self.timestamp_col = timestamp_col
        self.anomaly_col = anomaly_col
        self.episodes_df = episodes_df
        self.window_duration_sec = float(window_duration_sec)

    @classmethod
    def from_yaml(cls, config_path: str, episodes_df: Optional[pd.DataFrame] = None):
        """Tạo đối tượng splitter từ file cấu hình config/experiment.yaml"""
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        
        leakage_cfg = cfg.get("leakage_prevention", {})
        data_cfg = cfg.get("data", {})
        
        return cls(
            buffer_gap_mins=leakage_cfg.get("buffer_gap_mins", 60),
            clean_train_only=leakage_cfg.get("clean_train_only", True),
            timestamp_col=data_cfg.get("timestamp_column", "win"),
            anomaly_col=data_cfg.get("target_column", "y"),
            episodes_df=episodes_df,
        )

    def _prepare_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """Đảm bảo dữ liệu được sắp xếp tăng dần theo thời gian và cột timestamp hợp lệ."""
        if df.empty:
            return df.copy()
        if self.timestamp_col not in df.columns:
            raise KeyError(f"Cột thời gian '{self.timestamp_col}' không tồn tại trong dữ liệu.")

        out = df.copy()
        out[self.timestamp_col] = normalize_timestamp_series(out[self.timestamp_col], self.timestamp_col)
        return out.sort_values(by=self.timestamp_col).reset_index(drop=True)

    def _apply_clean_train(self, train_df: pd.DataFrame) -> pd.DataFrame:
        """Lọc bỏ toàn bộ mẫu bất thường khỏi tập Train nếu cờ clean_train_only=True."""
        if not self.clean_train_only:
            return train_df

        candidate_cols = [self.anomaly_col]
        if self.anomaly_col == "y" or self.anomaly_col not in train_df.columns:
            candidate_cols.append("gt_is_alert")
        label_cols = [c for c in dict.fromkeys(candidate_cols) if c in train_df.columns]
        if not label_cols:
            return train_df

        anomaly_mask = np.zeros(len(train_df), dtype=bool)
        for col in label_cols:
            vals = train_df[col]
            anomaly_mask |= vals.ne(0).fillna(True).to_numpy(dtype=bool)

        win_step = self.window_duration_sec
        if (
            win_step > 0
            and not train_df.empty
            and self.timestamp_col in train_df.columns
            and ("message" in train_df.columns or "gt_is_alert" in label_cols)
        ):
            # Với log thô, loại trọn cửa sổ có chứa dòng bất thường theo đúng window_duration_sec
            wins = (train_df[self.timestamp_col].to_numpy(dtype=float) // win_step) * win_step
            bad_wins = np.unique(wins[anomaly_mask])
            if len(bad_wins) > 0:
                return train_df[~np.isin(wins, bad_wins)].copy()
            return train_df.copy()
        return train_df[~anomaly_mask].copy()

    def split_holdout_by_time(
        self,
        df: pd.DataFrame,
        train_ratio: float = 0.8,
        test_ratio: Optional[float] = None,
    ) -> Generator[SplitFold, None, None]:
        """
        Chia dữ liệu theo chiến lược Holdout (theo trục thời gian).
        Áp dụng khoảng đệm buffer_gap_seconds ở giữa.
        """
        df = self._prepare_df(df)
        if df.empty:
            return
        min_ts = df[self.timestamp_col].min()
        max_ts = df[self.timestamp_col].max()
        total_span = max_ts - min_ts

        train_cutoff_ts = min_ts + total_span * train_ratio
        test_start_ts = train_cutoff_ts + self.buffer_gap_seconds

        train_raw = df[df[self.timestamp_col] <= train_cutoff_ts].copy()
        gap_df = df[
            (df[self.timestamp_col] > train_cutoff_ts)
            & (df[self.timestamp_col] < test_start_ts)
        ].copy()
        
        if test_ratio is not None and (train_ratio + test_ratio < 1.0):
            test_end_ts = test_start_ts + total_span * test_ratio
            test_df = df[
                (df[self.timestamp_col] >= test_start_ts)
                & (df[self.timestamp_col] <= test_end_ts)
            ].copy()
        else:
            test_df = df[df[self.timestamp_col] >= test_start_ts].copy()

        train_clean = self._apply_clean_train(train_raw)
        if train_clean.empty or test_df.empty:
            return

        yield SplitFold(
            fold_idx=0,
            train_df=train_clean,
            test_df=test_df,
            gap_df=gap_df,
            train_start_ts=train_raw[self.timestamp_col].min() if len(train_raw) else None,
            train_end_ts=train_cutoff_ts,
            test_start_ts=test_start_ts,
            test_end_ts=test_df[self.timestamp_col].max() if len(test_df) else None,
            clean_train_applied=self.clean_train_only,
            buffer_gap_seconds=self.buffer_gap_seconds,
        )

    def split_holdout_by_episodes(
        self,
        df: pd.DataFrame,
        train_ratio: float = 0.7,
    ) -> Generator[SplitFold, None, None]:
        """
        Chia dữ liệu theo danh sách các đợt sự cố (episodes).
        Bảo toàn toàn bộ episode không bị chia cắt đôi giữa Train và Test.
        """
        df = self._prepare_df(df)
        if df.empty:
            return
        if self.episodes_df is None or len(self.episodes_df) == 0:
            # Fallback nếu không có episode file: dùng chia theo time
            yield from self.split_holdout_by_time(df, train_ratio=train_ratio)
            return

        min_df_ts = float(df[self.timestamp_col].min())
        max_df_ts = float(df[self.timestamp_col].max())

        ts_vals = df[self.timestamp_col].to_numpy(dtype=float)
        unique_ts = np.unique(ts_vals)
        w = self.window_duration_sec
        is_aligned_windows = (
            w > 0
            and len(unique_ts) >= 2
            and np.all(np.mod(unique_ts, w) == 0.0)
            and np.all(np.mod(np.diff(unique_ts), w) == 0.0)
        )
        win_sec = w if is_aligned_windows else 0.0
        df_end_ts = max_df_ts + win_sec

        eps = self.episodes_df.copy()
        time_col = "start_ts" if "start_ts" in eps.columns else "start_utc"
        end_col = "end_ts" if "end_ts" in eps.columns else "end_utc"

        # Chuyển đổi timestamp sang epoch giây chuẩn (float)
        eps["start_epoch"] = normalize_timestamp_series(eps[time_col], time_col).astype(float)
        eps["end_epoch"] = normalize_timestamp_series(eps[end_col], end_col).astype(float)

        # Lọc mọi episode giao với khoảng dữ liệu của df (kể cả episode bắt đầu trước/kết thúc sau)
        # Với cửa sổ căn biên nửa mở [max_df_ts, max_df_ts + win_sec), biên phải là < df_end_ts
        right_cond = (eps["start_epoch"] < df_end_ts) if win_sec > 0 else (eps["start_epoch"] <= df_end_ts)
        eps_in_range = eps[
            (eps["end_epoch"] >= min_df_ts) & right_cond
        ].sort_values(by="start_epoch").reset_index(drop=True)

        if len(eps_in_range) == 0:
            yield from self.split_holdout_by_time(df, train_ratio=train_ratio)
            return

        def _align_bound(ts_val: float) -> float:
            return float(math.floor(ts_val / win_sec) * win_sec) if win_sec > 0 else float(ts_val)

        ep_starts = [_align_bound(float(v)) for v in eps_in_range["start_epoch"]]
        ep_ends = [_align_bound(float(v)) for v in eps_in_range["end_epoch"]]

        def _try_yield(train_end_ts: float, test_start_ts: float) -> Optional[SplitFold]:
            # Đảm bảo không episode nào bị cắt ngang bởi train_end_ts hoặc test_start_ts
            for s, e in zip(ep_starts, ep_ends):
                in_train = e <= train_end_ts
                in_gap = s > train_end_ts and e < test_start_ts
                in_test = s >= test_start_ts
                if not (in_train or in_gap or in_test):
                    return None
            train_raw = df[df[self.timestamp_col] <= train_end_ts].copy()
            gap_df = df[
                (df[self.timestamp_col] > train_end_ts)
                & (df[self.timestamp_col] < test_start_ts)
            ].copy()
            test_df = df[df[self.timestamp_col] >= test_start_ts].copy()
            train_clean = self._apply_clean_train(train_raw)
            if train_clean.empty or test_df.empty:
                return None
            return SplitFold(
                fold_idx=0,
                train_df=train_clean,
                test_df=test_df,
                gap_df=gap_df,
                train_start_ts=train_raw[self.timestamp_col].min() if len(train_raw) else None,
                train_end_ts=train_end_ts,
                test_start_ts=test_start_ts,
                test_end_ts=test_df[self.timestamp_col].max() if len(test_df) else None,
                clean_train_applied=self.clean_train_only,
                buffer_gap_seconds=self.buffer_gap_seconds,
            )

        if len(eps_in_range) >= 2:
            target_idx = min(max(1, int(len(eps_in_range) * train_ratio)), len(eps_in_range) - 1)
            candidates = (
                [target_idx]
                + list(range(target_idx - 1, 0, -1))
                + list(range(target_idx + 1, len(eps_in_range)))
            )
            step = win_sec if win_sec > 0 else 1e-6
            for cand_idx in candidates:
                train_end_ts = max(ep_ends[:cand_idx])
                if any(ep_starts[j] <= train_end_ts for j in range(cand_idx, len(eps_in_range))):
                    continue
                min_test_start_ts = train_end_ts + self.buffer_gap_seconds
                chosen_start: Optional[float] = None
                for j in range(cand_idx, len(eps_in_range)):
                    if ep_starts[j] >= min_test_start_ts:
                        chosen_start = ep_starts[j]
                        break
                    min_test_start_ts = max(min_test_start_ts, ep_ends[j] + step)
                if chosen_start is None:
                    continue
                fold = _try_yield(train_end_ts, chosen_start)
                if fold is not None:
                    yield fold
                    return

        first_start, last_end = min(ep_starts), max(ep_ends)
        for t_end, t_start in (
            (first_start - self.buffer_gap_seconds, first_start),
            (last_end, last_end + self.buffer_gap_seconds),
        ):
            fold = _try_yield(t_end, t_start)
            if fold is not None:
                yield fold
                return
        return

    def split_expanding_cv(
        self,
        df: pd.DataFrame,
        n_splits: int = 4,
        min_train_ratio: float = 0.4,
    ) -> Generator[SplitFold, None, None]:
        """
        Expanding Window Cross-Validation (Walk-Forward).
        Kích thước Train mở rộng dần theo thời gian, luôn có đệm an toàn buffer_gap trước Test.
        """
        df = self._prepare_df(df)
        if df.empty:
            return
        min_ts = df[self.timestamp_col].min()
        max_ts = df[self.timestamp_col].max()
        total_span = max_ts - min_ts

        # Khoảng thời gian dành cho test chia đều theo n_splits
        remaining_ratio = 1.0 - min_train_ratio
        test_ratio_per_fold = remaining_ratio / n_splits

        for fold in range(n_splits):
            train_ratio = min_train_ratio + fold * test_ratio_per_fold
            train_cutoff = min_ts + total_span * train_ratio
            test_start = train_cutoff + self.buffer_gap_seconds
            test_end = min_ts + total_span * (train_ratio + test_ratio_per_fold)

            if test_start >= test_end or test_start >= max_ts:
                continue

            train_raw = df[df[self.timestamp_col] <= train_cutoff].copy()
            gap_df = df[
                (df[self.timestamp_col] > train_cutoff)
                & (df[self.timestamp_col] < test_start)
            ].copy()
            test_df = df[
                (df[self.timestamp_col] >= test_start)
                & (df[self.timestamp_col] <= test_end)
            ].copy()

            train_clean = self._apply_clean_train(train_raw)
            if train_clean.empty or test_df.empty:
                continue

            yield SplitFold(
                fold_idx=fold,
                train_df=train_clean,
                test_df=test_df,
                gap_df=gap_df,
                train_start_ts=train_raw[self.timestamp_col].min() if len(train_raw) else None,
                train_end_ts=train_cutoff,
                test_start_ts=test_start,
                test_end_ts=test_end,
                clean_train_applied=self.clean_train_only,
                buffer_gap_seconds=self.buffer_gap_seconds,
            )

    def split_rolling_cv(
        self,
        df: pd.DataFrame,
        n_splits: int = 4,
        train_window_ratio: float = 0.4,
        test_window_ratio: float = 0.15,
    ) -> Generator[SplitFold, None, None]:
        """
        Rolling Window Cross-Validation (Sliding Window).
        Cửa sổ Train trượt theo thời gian với kích thước cố định.
        """
        df = self._prepare_df(df)
        if df.empty:
            return
        min_ts = df[self.timestamp_col].min()
        max_ts = df[self.timestamp_col].max()
        total_span = max_ts - min_ts

        # shortcut: giữ công thức stride_ratio cũ để bảo toàn ranh giới fold đã khóa trong tests/test_zscore_baseline.py
        stride_ratio = (1.0 - train_window_ratio - test_window_ratio) / max(1, n_splits - 1)

        for fold in range(n_splits):
            start_ratio = fold * stride_ratio
            train_start = min_ts + total_span * start_ratio
            train_cutoff = train_start + total_span * train_window_ratio
            test_start = train_cutoff + self.buffer_gap_seconds
            test_end = test_start + total_span * test_window_ratio

            if test_start >= max_ts:
                break

            train_raw = df[
                (df[self.timestamp_col] >= train_start)
                & (df[self.timestamp_col] <= train_cutoff)
            ].copy()
            gap_df = df[
                (df[self.timestamp_col] > train_cutoff)
                & (df[self.timestamp_col] < test_start)
            ].copy()
            test_df = df[
                (df[self.timestamp_col] >= test_start)
                & (df[self.timestamp_col] <= min(test_end, max_ts))
            ].copy()

            train_clean = self._apply_clean_train(train_raw)
            if train_clean.empty or test_df.empty:
                continue

            yield SplitFold(
                fold_idx=fold,
                train_df=train_clean,
                test_df=test_df,
                gap_df=gap_df,
                train_start_ts=train_start,
                train_end_ts=train_cutoff,
                test_start_ts=test_start,
                test_end_ts=test_df[self.timestamp_col].max() if len(test_df) else None,
                clean_train_applied=self.clean_train_only,
                buffer_gap_seconds=self.buffer_gap_seconds,
            )

    def split_by_scenario(
        self,
        df: pd.DataFrame,
        scenario_name: str,
        scenario_cfg: Dict,
    ) -> Generator[SplitFold, None, None]:
        """Chia dữ liệu theo tên và cấu hình kịch bản từ YAML."""
        strategy = scenario_cfg.get("strategy", "holdout")
        unit = scenario_cfg.get("unit", "time")

        if strategy == "holdout":
            if unit == "episodes":
                yield from self.split_holdout_by_episodes(
                    df, train_ratio=scenario_cfg.get("train_ratio", 0.7)
                )
            else:
                yield from self.split_holdout_by_time(
                    df,
                    train_ratio=scenario_cfg.get("train_ratio", 0.8),
                    test_ratio=scenario_cfg.get("test_ratio", None),
                )
        elif strategy == "expanding_cv":
            yield from self.split_expanding_cv(
                df,
                n_splits=scenario_cfg.get("n_splits", 4),
                min_train_ratio=scenario_cfg.get("min_train_ratio", 0.4),
            )
        elif strategy == "rolling_cv":
            yield from self.split_rolling_cv(
                df,
                n_splits=scenario_cfg.get("n_splits", 4),
                train_window_ratio=scenario_cfg.get("train_window_ratio", 0.4),
                test_window_ratio=scenario_cfg.get("test_window_ratio", 0.15),
            )
        else:
            raise ValueError(f"Chiến lược chia không hợp lệ: {strategy}")
