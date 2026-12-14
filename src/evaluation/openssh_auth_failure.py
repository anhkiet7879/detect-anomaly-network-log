"""Count OpenSSH password failures and flag windows that reach a configured threshold."""

import numpy as np
import pandas as pd
from pandas.api.types import infer_dtype, is_integer

from src.evaluation.runner import BaseDetector
from src.features.window_features import WINDOW_SEC, add_window_column

FAILURE_COUNT_COLUMN = "f_n_auth_failures"

_LOG_COLUMNS = ["ts_epoch", "source", "component", "message"]
_INT64_MAX = int(np.iinfo(np.int64).max)
_INT64_MIN = int(np.iinfo(np.int64).min)
_FIRST_WINDOW_START = _INT64_MIN + (-_INT64_MIN % WINDOW_SEC)


def build_openssh_auth_windows(logs: pd.DataFrame) -> pd.DataFrame:
    """Count Failed password events in UTC epoch-aligned, half-open 5-minute windows.

    Return one row per window containing openssh/sshd logs, in chronological
    order. Windows containing only other sshd messages have a count of zero.
    Only the four Common Log Schema fields in _LOG_COLUMNS are used.
    """
    if not isinstance(logs, pd.DataFrame):
        raise TypeError("logs must be a pandas DataFrame")

    lines = logs.loc[:, _LOG_COLUMNS]
    if not lines.columns.is_unique:
        raise ValueError("Common Log Schema columns must be unique")

    for column in ("source", "component"):
        values = lines[column]
        if not values.empty and (values.isna().any() or infer_dtype(values) != "string"):
            raise ValueError(f"{column} must contain non-null strings")

    sshd = lines.loc[(lines["source"] == "openssh") & (lines["component"] == "sshd")]
    if sshd.empty:
        return pd.DataFrame(columns=["ts_epoch", FAILURE_COUNT_COLUMN], dtype="int64")

    timestamps = sshd["ts_epoch"]
    if (
        infer_dtype(timestamps) != "integer"
        or timestamps.isna().any()
        or (timestamps < _FIRST_WINDOW_START).any()
        or (timestamps > _INT64_MAX).any()
    ):
        raise ValueError("ts_epoch must contain integer epoch seconds with int64 window starts")

    messages = sshd["message"]
    if messages.isna().any() or infer_dtype(messages) != "string":
        raise ValueError("message must contain non-null strings")

    windows = add_window_column(sshd.assign(ts_epoch=timestamps.astype("int64")))
    failures = messages.str.match(r"Failed password for \S").astype("int64")
    counts = failures.groupby(windows["win"], sort=True).sum()
    return counts.rename_axis("ts_epoch").reset_index(name=FAILURE_COUNT_COLUMN)


class OpenSSHAuthFailureDetector(BaseDetector):
    """Stateless detector that flags each window with at least threshold failures."""

    def __init__(self, threshold: int):
        if not is_integer(threshold) or not 1 <= int(threshold) <= _INT64_MAX:
            raise ValueError("threshold must be a positive int64 count")
        self.threshold = int(threshold)

    def fit(self, train_df: pd.DataFrame) -> "OpenSSHAuthFailureDetector":
        return self

    def predict(self, test_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Return (integer labels, float failure counts) in the order of test_df."""
        counts = test_df[FAILURE_COUNT_COLUMN]
        if not isinstance(counts, pd.Series) or (
            not counts.empty
            and (
                infer_dtype(counts) != "integer"
                or counts.isna().any()
                or (counts < 0).any()
                or (counts > _INT64_MAX).any()
            )
        ):
            raise ValueError(f"{FAILURE_COUNT_COLUMN} must contain non-negative int64 counts")

        values = counts.to_numpy(dtype=np.int64)
        if any(int(float(count)) != int(count) for count in values[values > 2**53]):
            raise ValueError(f"{FAILURE_COUNT_COLUMN} contains a count not exactly representable as float")
        return (values >= self.threshold).astype(int), values.astype(float)
