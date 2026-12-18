"""Unit tests cho IsolationForestDetector trong src/evaluation/runner.py."""

import numpy as np
import pandas as pd
import pytest

from src.evaluation.runner import IsolationForestDetector


FEATURES = ["f_n_logs", "f_n_nodes", "f_sev_INFO", "f_sev_FATAL"]


def _make_dense_train_df(n_rows: int = 300) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    return pd.DataFrame(
        {
            "f_n_logs": np.clip(np.round(rng.normal(100, 5, size=n_rows)), 80, 120).astype(int),
            "f_n_nodes": np.clip(np.round(rng.normal(15, 1.5, size=n_rows)), 10, 20).astype(int),
            "f_sev_INFO": np.clip(np.round(rng.normal(90, 5, size=n_rows)), 70, 110).astype(int),
            "f_sev_FATAL": np.zeros(n_rows, dtype=int),
        }
    )


def _fit_dense_detector(ignore_empty_windows: bool = True) -> IsolationForestDetector:
    det = IsolationForestDetector(
        features=FEATURES,
        contamination=0.01,
        random_state=42,
        n_estimators=100,
        score_quantile=0.99,
        ignore_empty_windows=ignore_empty_windows,
    )
    return det.fit(_make_dense_train_df())


def test_predict_ignores_empty_windows_when_enabled():
    det = _fit_dense_detector(ignore_empty_windows=True)
    test_df = pd.DataFrame(
        {
            "f_n_logs": [0, 100, 0, 98, 5000],
            "f_n_nodes": [0, 15, 0, 15, 200],
            "f_sev_INFO": [0, 90, 0, 91, 4500],
            "f_sev_FATAL": [0, 0, 0, 0, 500],
        },
        index=[10, 20, 30, 40, 50],
    )

    y_pred, scores = det.predict(test_df)

    assert y_pred.tolist()[0] == 0
    assert y_pred.tolist()[1] == 0
    assert y_pred.tolist()[2] == 0
    assert y_pred.tolist()[3] == 0
    assert scores[0] == 0.0
    assert scores[2] == 0.0
    assert scores[1] > 0.0
    assert scores[3] > 0.0
    assert y_pred[4] == 1
    assert scores[4] >= det.threshold_


def test_predict_all_empty_test_windows_returns_zeros():
    det = _fit_dense_detector(ignore_empty_windows=True)
    test_df = pd.DataFrame(
        {
            "f_n_logs": [0, 0, 0],
            "f_n_nodes": [0, 0, 0],
            "f_sev_INFO": [0, 0, 0],
            "f_sev_FATAL": [0, 0, 0],
        },
        index=[101, 105, 110],
    )

    y_pred, scores = det.predict(test_df)

    assert y_pred.tolist() == [0, 0, 0]
    assert scores.tolist() == [0.0, 0.0, 0.0]


def test_predict_all_empty_test_windows_validates_missing_features():
    det = _fit_dense_detector(ignore_empty_windows=True)
    test_df = pd.DataFrame(
        {
            "f_n_logs": [0, 0],
            "f_n_nodes": [0, 0],
            "f_sev_INFO": [0, 0],
        }
    )

    with pytest.raises(KeyError):
        det.predict(test_df)


def test_predict_scores_empty_windows_when_ignore_empty_disabled():
    det = _fit_dense_detector(ignore_empty_windows=False)
    test_df = pd.DataFrame(
        {
            "f_n_logs": [0, 0],
            "f_n_nodes": [0, 0],
            "f_sev_INFO": [0, 0],
            "f_sev_FATAL": [0, 0],
        }
    )

    y_pred, scores = det.predict(test_df)

    assert np.all(scores > 0.0)
    assert y_pred.tolist() == [1, 1]


def test_predict_empty_dataframe_returns_empty_arrays():
    det = _fit_dense_detector(ignore_empty_windows=True)
    empty_df = pd.DataFrame(columns=FEATURES)

    y_pred, scores = det.predict(empty_df)

    assert y_pred.shape == (0,)
    assert scores.shape == (0,)
    assert np.issubdtype(y_pred.dtype, np.integer)
    assert np.issubdtype(scores.dtype, np.floating)


def test_predict_negative_log_count_treated_as_empty_window():
    det = _fit_dense_detector(ignore_empty_windows=True)
    test_df = pd.DataFrame(
        {
            "f_n_logs": [-5, 0, 100],
            "f_n_nodes": [0, 0, 15],
            "f_sev_INFO": [0, 0, 90],
            "f_sev_FATAL": [0, 0, 0],
        }
    )

    y_pred, scores = det.predict(test_df)

    assert y_pred[0] == 0
    assert y_pred[1] == 0
    assert scores[0] == 0.0
    assert scores[1] == 0.0
    assert scores[2] > 0.0


@pytest.mark.parametrize("bad_value", [np.nan, np.inf, -np.inf])
def test_predict_rejects_non_finite_log_count_even_when_ignored(bad_value):
    det = _fit_dense_detector(ignore_empty_windows=True)
    test_df = pd.DataFrame(
        {
            "f_n_logs": [bad_value, 0.0],
            "f_n_nodes": [15.0, 0.0],
            "f_sev_INFO": [90.0, 0.0],
            "f_sev_FATAL": [0.0, 0.0],
        }
    )

    with pytest.raises(ValueError, match="NaN|Inf"):
        det.predict(test_df)


def test_predict_rejects_non_finite_f_n_logs_outside_model_features():
    det = IsolationForestDetector(
        features=["f_n_nodes", "f_sev_INFO"],
        contamination=0.01,
        random_state=42,
        n_estimators=50,
        score_quantile=0.99,
        ignore_empty_windows=True,
    ).fit(_make_dense_train_df())

    test_df = pd.DataFrame(
        {
            "f_n_logs": [np.nan, 0.0],
            "f_n_nodes": [15.0, 0.0],
            "f_sev_INFO": [90.0, 0.0],
        }
    )

    with pytest.raises(ValueError, match="f_n_logs"):
        det.predict(test_df)


@pytest.mark.parametrize("bad_value", [np.nan, np.inf, -np.inf])
def test_fit_rejects_non_finite_values_even_with_empty_windows(bad_value):
    det = IsolationForestDetector(
        features=FEATURES,
        contamination=0.01,
        random_state=42,
        n_estimators=50,
        score_quantile=0.99,
        ignore_empty_windows=True,
    )
    train_df = pd.DataFrame(
        {
            "f_n_logs": [bad_value, 0.0, 0.0],
            "f_n_nodes": [10.0, 0.0, 0.0],
            "f_sev_INFO": [80.0, 0.0, 0.0],
            "f_sev_FATAL": [0.0, 0.0, 0.0],
        }
    )

    with pytest.raises(ValueError, match="NaN|Inf"):
        det.fit(train_df)


def test_fit_validates_missing_features_before_all_empty_short_circuit():
    det = IsolationForestDetector(
        features=FEATURES,
        ignore_empty_windows=True,
    )
    train_df = pd.DataFrame(
        {
            "f_n_logs": [0, 0],
            "f_n_nodes": [0, 0],
            "f_sev_INFO": [0, 0],
        }
    )

    with pytest.raises(KeyError):
        det.fit(train_df)


def test_predict_all_empty_train_validates_missing_features():
    det = IsolationForestDetector(
        features=FEATURES,
        ignore_empty_windows=True,
    ).fit(
        pd.DataFrame(
            {
                "f_n_logs": [0, 0, 0],
                "f_n_nodes": [0, 0, 0],
                "f_sev_INFO": [0, 0, 0],
                "f_sev_FATAL": [0, 0, 0],
            }
        )
    )
    assert det._all_empty_train is True

    bad_test = pd.DataFrame(
        {
            "f_n_logs": [0, 0],
            "f_n_nodes": [0, 0],
            "f_sev_INFO": [0, 0],
        }
    )
    with pytest.raises(KeyError):
        det.predict(bad_test)

    nan_test = pd.DataFrame(
        {
            "f_n_logs": [np.nan, 0.0],
            "f_n_nodes": [0.0, 0.0],
            "f_sev_INFO": [0.0, 0.0],
            "f_sev_FATAL": [0.0, 0.0],
        }
    )
    with pytest.raises(ValueError, match="NaN|Inf"):
        det.predict(nan_test)


@pytest.mark.parametrize("ignore_empty_windows", [True, False])
def test_predict_uses_strict_gt_at_threshold_for_constant_train(ignore_empty_windows):
    train_df = pd.DataFrame(
        {
            "f_n_logs": [100] * 60,
            "f_n_nodes": [15] * 60,
            "f_sev_INFO": [90] * 60,
            "f_sev_FATAL": [0] * 60,
        }
    )
    det = IsolationForestDetector(
        features=FEATURES,
        contamination=0.01,
        random_state=42,
        n_estimators=50,
        score_quantile=0.99,
        ignore_empty_windows=ignore_empty_windows,
    ).fit(train_df)

    test_df = pd.DataFrame(
        {
            "f_n_logs": [100, 100],
            "f_n_nodes": [15, 15],
            "f_sev_INFO": [90, 90],
            "f_sev_FATAL": [0, 0],
        }
    )
    y_pred, scores = det.predict(test_df)

    assert np.allclose(scores, det.threshold_)
    assert y_pred.tolist() == [0, 0]


@pytest.mark.parametrize("ignore_empty_windows", [True, False])
def test_predict_exact_threshold_tie_is_not_flagged(ignore_empty_windows):
    det = _fit_dense_detector(ignore_empty_windows=ignore_empty_windows)
    window_df = pd.DataFrame(
        {
            "f_n_logs": [100],
            "f_n_nodes": [15],
            "f_sev_INFO": [90],
            "f_sev_FATAL": [0],
        }
    )
    _, scores = det.predict(window_df)
    det.threshold_ = float(scores[0])

    y_tie, scores_tie = det.predict(window_df)
    assert scores_tie[0] == det.threshold_
    assert y_tie[0] == 0

    det.threshold_ = float(scores[0]) - 1e-12
    y_above, _ = det.predict(window_df)
    assert y_above[0] == 1

