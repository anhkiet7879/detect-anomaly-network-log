import numpy as np
import pandas as pd
import pytest

from src.evaluation.openssh_auth_failure import (
    FAILURE_COUNT_COLUMN,
    OpenSSHAuthFailureDetector,
    build_openssh_auth_windows,
)

FAILED = "Failed password for admin from 192.0.2.1 port 52000 ssh2"
FAILED_INVALID = "Failed password for invalid user guest from 192.0.2.1 port 52000 ssh2"
ACCEPTED = "Accepted password for admin from 192.0.2.1 port 52000 ssh2"
LOG_COLUMNS = ["ts_epoch", "source", "component", "message"]


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (FAILED, 1),
        (FAILED_INVALID, 1),
        (ACCEPTED, 0),
        ("Connection closed by 192.0.2.1 port 52000 [preauth]", 0),
        ("", 0),
        ("diagnostic: " + FAILED, 0),
    ],
)
def test_counts_password_failure_events(message, expected):
    logs = pd.DataFrame([(301, "openssh", "sshd", message)], columns=LOG_COLUMNS)
    logs["gt_is_alert"] = 1 - expected

    windows = build_openssh_auth_windows(logs)
    labels, scores = OpenSSHAuthFailureDetector(threshold=1).predict(windows)

    assert windows.to_dict("records") == [{"ts_epoch": 300, FAILURE_COUNT_COLUMN: expected}]
    np.testing.assert_array_equal(labels, [expected])
    np.testing.assert_array_equal(scores, [float(expected)])


def test_ignores_other_sources_and_components():
    logs = pd.DataFrame(
        [
            (301, "openssh", "sshd", ACCEPTED),
            (302, "bgl", "sshd", FAILED),
            (303, "openssh", "ssh", FAILED_INVALID),
            ("invalid timestamp", "telecomts", "sshd", None),
        ],
        columns=LOG_COLUMNS,
    )

    windows = build_openssh_auth_windows(logs)

    assert windows.to_dict("records") == [{"ts_epoch": 300, FAILURE_COUNT_COLUMN: 0}]


@pytest.mark.parametrize("has_unrelated_logs", [False, True])
def test_empty_input_and_unrelated_logs_produce_no_windows(has_unrelated_logs):
    rows = [(301, "bgl", "sshd", FAILED)] if has_unrelated_logs else []
    windows = build_openssh_auth_windows(pd.DataFrame(rows, columns=LOG_COLUMNS))

    assert windows.empty
    assert windows.columns.tolist() == ["ts_epoch", FAILURE_COUNT_COLUMN]
    labels, scores = OpenSSHAuthFailureDetector(threshold=1).predict(windows)
    assert labels.shape == scores.shape == (0,)
    assert np.issubdtype(labels.dtype, np.integer)
    assert scores.dtype == np.dtype(float)


def test_window_boundary_threshold_and_prediction_order():
    logs = pd.DataFrame(
        [
            (300, "openssh", "sshd", FAILED),
            (299, "openssh", "sshd", FAILED_INVALID),
            (0, "openssh", "sshd", FAILED),
            (599, "openssh", "sshd", ACCEPTED),
            (600, "openssh", "sshd", ACCEPTED),
        ],
        columns=LOG_COLUMNS,
        index=[7, 3, 3, 5, 2],
    )
    original = logs.copy()
    windows = build_openssh_auth_windows(logs)
    detector = OpenSSHAuthFailureDetector(threshold=2)

    assert windows.to_dict("list") == {"ts_epoch": [0, 300, 600], FAILURE_COUNT_COLUMN: [2, 1, 0]}
    assert detector.fit(windows.iloc[[0]]) is detector
    labels, scores = detector.predict(windows.iloc[[1, 0, 2]])
    np.testing.assert_array_equal(labels, [0, 1, 0])
    np.testing.assert_array_equal(scores, [1.0, 2.0, 0.0])
    pd.testing.assert_frame_equal(logs, original)


def test_omits_empty_window_between_two_observed_windows():
    logs = pd.DataFrame(
        [(301, "openssh", "sshd", FAILED), (901, "openssh", "sshd", ACCEPTED)],
        columns=LOG_COLUMNS,
    )

    windows = build_openssh_auth_windows(logs)
    labels, scores = OpenSSHAuthFailureDetector(threshold=1).predict(windows)

    assert windows.to_dict("list") == {"ts_epoch": [300, 900], FAILURE_COUNT_COLUMN: [1, 0]}
    np.testing.assert_array_equal(labels, [1, 0])
    np.testing.assert_array_equal(scores, [1.0, 0.0])


def test_rejects_missing_and_duplicate_schema_columns():
    logs = pd.DataFrame([(300, "openssh", "sshd", FAILED)], columns=LOG_COLUMNS)

    with pytest.raises(KeyError, match="component"):
        build_openssh_auth_windows(logs.drop(columns="component"))
    with pytest.raises(ValueError, match="unique"):
        build_openssh_auth_windows(pd.concat([logs, logs[["message"]]], axis=1))


@pytest.mark.parametrize(
    ("column", "invalid"),
    [
        ("source", None),
        ("component", 42),
        ("ts_epoch", "bad timestamp"),
        ("ts_epoch", 300.5),
        ("ts_epoch", pd.NA),
        ("ts_epoch", True),
        ("ts_epoch", -(2**63)),
        ("ts_epoch", 2**63),
        ("message", None),
        ("message", 42),
        ("message", np.array([b"Failed password for admin"], dtype="S25")[0]),
    ],
)
def test_rejects_invalid_log_values(column, invalid):
    fields = dict(zip(LOG_COLUMNS, (300, "openssh", "sshd", FAILED)))
    fields[column] = invalid

    with pytest.raises(ValueError, match=column):
        build_openssh_auth_windows(pd.DataFrame([fields]))


def test_requires_explicit_threshold():
    with pytest.raises(TypeError, match="threshold"):
        OpenSSHAuthFailureDetector()


@pytest.mark.parametrize("invalid", [0, -1, 1.5, True, "2", np.inf, 2**63])
def test_rejects_invalid_threshold(invalid):
    with pytest.raises(ValueError, match="threshold"):
        OpenSSHAuthFailureDetector(threshold=invalid)


def test_predict_preserves_large_exact_float_counts():
    counts = [2**53, 2**53 + 2]
    windows = pd.DataFrame({FAILURE_COUNT_COLUMN: pd.Series(counts, dtype="int64")})

    labels, scores = OpenSSHAuthFailureDetector(threshold=2**53 + 1).predict(windows)

    np.testing.assert_array_equal(labels, [0, 1])
    assert scores.dtype == np.dtype(float)
    assert [int(score) for score in scores] == counts


@pytest.mark.parametrize("invalid", [-1, 0.5, pd.NA, True, "2", 2**63, 2**53 + 1])
def test_rejects_invalid_window_count(invalid):
    windows = pd.DataFrame({FAILURE_COUNT_COLUMN: [invalid]})

    with pytest.raises(ValueError, match=FAILURE_COUNT_COLUMN):
        OpenSSHAuthFailureDetector(threshold=1).predict(windows)
