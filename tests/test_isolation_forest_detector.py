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


def test_predict_nan_log_count_is_not_masked_as_empty(monkeypatch):
    det = _fit_dense_detector(ignore_empty_windows=True)
    test_df = pd.DataFrame(
        {
            "f_n_logs": [np.nan, 0.0],
            "f_n_nodes": [15.0, 0.0],
            "f_sev_INFO": [90.0, 0.0],
            "f_sev_FATAL": [0.0, 0.0],
        }
    )

    seen_inputs = []
    orig_score_samples = det.model.score_samples

    def spy_score_samples(X):
        seen_inputs.append(X)
        return orig_score_samples(X)

    monkeypatch.setattr(det.model, "score_samples", spy_score_samples)

    try:
        y_pred, scores = det.predict(test_df)
    except ValueError as exc:
        assert "NaN" in str(exc)
    else:
        assert scores[0] > 0.0
        assert y_pred[1] == 0
        assert scores[1] == 0.0

    assert len(seen_inputs) == 1
    assert seen_inputs[0].shape == (1, len(FEATURES))
    assert np.isnan(seen_inputs[0][0, 0])

    # Giả lập scikit-learn 1.4.x ném ValueError khi gặp NaN: lỗi phải được truyền nguyên vẹn.
    def strict_score_samples(X):
        if np.isnan(X).any():
            raise ValueError("Input X contains NaN.")
        return orig_score_samples(X)

    monkeypatch.setattr(det.model, "score_samples", strict_score_samples)
    with pytest.raises(ValueError, match="NaN"):
        det.predict(test_df)
