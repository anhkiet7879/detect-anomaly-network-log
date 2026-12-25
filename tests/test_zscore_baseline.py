import math
from decimal import Decimal, InvalidOperation, localcontext

import numpy as np
import pandas as pd
import pytest
import yaml

from src.evaluation import runner
from src.evaluation.runner import EvaluationRunner, ZScoreBaselineDetector


def test_robust_scores_ignore_zero_training_windows_and_clip_below_median():
    detector = ZScoreBaselineDetector()
    train = pd.DataFrame({"f_n_logs": [0, 0, 1, 3, 7]})
    test = pd.DataFrame({"f_n_logs": [0, 1, 3, 7, 127]})

    assert detector.fit(train) is detector
    before = (detector.median_, detector.mad_)
    assert before == pytest.approx((math.log(4), math.log(2)))

    predictions, scores = detector.predict(test)

    np.testing.assert_allclose(scores, np.array([0, 0, 0, 1, 5]) / 1.4826)
    np.testing.assert_array_equal(predictions, [0, 0, 0, 0, 1])
    assert (detector.median_, detector.mad_) == before


def test_threshold_is_strict_and_feature_column_is_configurable():
    detector = ZScoreBaselineDetector(feature_col="count", threshold=0.0)
    detector.fit(pd.DataFrame({"count": [3, 3]}))

    predictions, scores = detector.predict(pd.DataFrame({"count": [3, 4]}))

    assert scores[0] == 0.0
    assert scores[1] > 0.0
    np.testing.assert_array_equal(predictions, [0, 1])


@pytest.mark.parametrize("stage", ["fit", "predict"])
@pytest.mark.parametrize("invalid", [
    np.nan, np.inf, -np.inf, -1, Decimal("-1e-1000"), "-1e-1000", pd.NA, "bad", True, 1 + 2j,
    pytest.param(b"-1e-1000", id="bytes_underflow"),
    pytest.param(bytearray(b"-1e-1000"), id="bytearray_underflow"),
    pytest.param(memoryview(b"-1e-1000"), id="memoryview_underflow"),
    pytest.param(b"1", id="bytes_positive"),
    pytest.param(bytearray(b"1"), id="bytearray_positive"),
    pytest.param(memoryview(b"1"), id="memoryview_positive"),
    pytest.param(Decimal("sNaN"), id="decimal_snan"),
    pytest.param("-1e-9999999999999999999", id="decimal_exponent_overflow"),
])
def test_rejects_invalid_feature_values_without_changing_state(stage, invalid):
    detector = ZScoreBaselineDetector().fit(pd.DataFrame({"f_n_logs": [1, 3, 7]}))
    state = (detector.median_, detector.mad_)
    frame = pd.DataFrame({"f_n_logs": pd.Series([1, invalid, 3], dtype=object)})

    with pytest.raises(ValueError, match="f_n_logs"):
        getattr(detector, stage)(frame)
    assert (detector.median_, detector.mad_) == state


@pytest.mark.parametrize("stage", ["fit", "predict"])
@pytest.mark.parametrize("invalid", [
    pytest.param(Decimal("sNaN"), id="decimal_snan"),
    pytest.param("-1e-9999999999999999999", id="decimal_exponent_overflow"),
])
def test_rejects_invalid_decimal_with_trap_disabled(stage, invalid):
    detector = ZScoreBaselineDetector().fit(pd.DataFrame({"f_n_logs": [1, 3, 7]}))
    state = (detector.median_, detector.mad_)
    frame = pd.DataFrame({"f_n_logs": [invalid]})
    with localcontext() as context:
        context.traps[InvalidOperation] = False
        with pytest.raises(ValueError, match="f_n_logs"):
            getattr(detector, stage)(frame)
    assert (detector.median_, detector.mad_) == state


@pytest.mark.parametrize("values", [
    pd.Series([True]), pd.Series([1 + 2j]), pd.Series([pd.Timestamp("2026-01-01")]),
    pd.Series([pd.Timedelta(seconds=1)]), pd.Series([1, pd.NA], dtype="Int64"),
])
def test_rejects_invalid_feature_dtypes(values):
    with pytest.raises(ValueError, match="f_n_logs"):
        ZScoreBaselineDetector().fit(pd.DataFrame({"f_n_logs": values}))


@pytest.mark.parametrize("stage", ["fit", "predict"])
def test_rejects_missing_or_duplicate_columns(stage):
    detector = ZScoreBaselineDetector(feature_col="count").fit(pd.DataFrame({"count": [1, 3, 7]}))
    with pytest.raises(KeyError, match="count"):
        getattr(detector, stage)(pd.DataFrame({"unrelated": [1]}))
    for columns in (["count", "count"], ["count", "other", "other"]):
        duplicate = pd.DataFrame([[1] * len(columns)], columns=columns)
        with pytest.raises(ValueError, match="duplicate"):
            getattr(detector, stage)(duplicate)


@pytest.mark.parametrize("threshold", [-1, np.nan, np.inf, -np.inf, True, np.bool_(False), None, "3", 1j])
def test_rejects_invalid_threshold(threshold):
    with pytest.raises(ValueError, match="threshold"):
        ZScoreBaselineDetector(threshold=threshold)


def test_rejects_invalid_threshold_assigned_after_fit():
    detector = ZScoreBaselineDetector().fit(pd.DataFrame({"f_n_logs": [1, 3, 7]}))
    detector.threshold = np.nan
    with pytest.raises(ValueError, match="threshold"):
        detector.predict(pd.DataFrame({"f_n_logs": [10]}))


def test_rejects_finite_decimal_threshold_that_overflows_float64():
    threshold = Decimal("1e10000")
    assert threshold.is_finite()
    assert float(threshold) == math.inf

    with pytest.raises(ValueError, match="threshold"):
        ZScoreBaselineDetector(threshold=threshold)

    detector = ZScoreBaselineDetector().fit(pd.DataFrame({"f_n_logs": [1, 3, 7]}))
    learned_state = (detector.median_, detector.mad_)
    assert learned_state != (0.0, 1.0)
    detector.threshold = threshold

    with pytest.raises(ValueError, match="threshold"):
        detector.predict(pd.DataFrame({"f_n_logs": [10]}))
    assert (detector.median_, detector.mad_) == learned_state


@pytest.mark.parametrize(("threshold", "expected_labels"), [
    pytest.param(Decimal("3.0"), [0, 1], id="decimal_3"),
    pytest.param(Decimal.from_float(float(np.finfo(np.float64).max)), [0, 0], id="float64_max"),
])
def test_accepts_decimal_threshold_with_finite_float64_conversion(threshold, expected_labels):
    assert math.isfinite(float(threshold))
    detector = ZScoreBaselineDetector(threshold=threshold).fit(pd.DataFrame({"f_n_logs": [1, 3, 7]}))

    labels, _ = detector.predict(pd.DataFrame({"f_n_logs": [3, 127]}))

    np.testing.assert_array_equal(labels, expected_labels)


def test_rejects_invalid_registered_threshold(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "PROJECT_ROOT", str(tmp_path))
    config = tmp_path / "experiment.yaml"
    config.write_text("data: {}\nleakage_prevention:\n  buffer_gap_mins: 60\n  clean_train_only: true\n", encoding="utf-8")
    detection = tmp_path / "detection.yaml"
    detection.write_text("zscore:\n  threshold_medium: true\n", encoding="utf-8")
    evaluation = EvaluationRunner(str(config), detection_config_path=str(detection))
    with pytest.raises(ValueError, match="threshold"):
        evaluation.get_registered_detectors()


def test_reset_clears_learned_state_and_preserves_configuration():
    detector = ZScoreBaselineDetector(feature_col="count", threshold=2.0)
    detector.fit(pd.DataFrame({"count": [1, 3, 7]}))
    assert (detector.median_, detector.mad_) != (0.0, 1.0)
    detector.reset()
    assert (detector.median_, detector.mad_) == (0.0, 1.0)
    assert detector.feature_col == "count" and detector.threshold == 2.0
    test = pd.DataFrame({"count": [0, 3, 100]})
    fresh = ZScoreBaselineDetector(feature_col="count", threshold=2.0)
    expected_labels, expected_scores = fresh.predict(test)
    labels, scores = detector.predict(test)
    np.testing.assert_array_equal(labels, expected_labels)
    np.testing.assert_array_equal(scores, expected_scores)
    detector.fit(pd.DataFrame({"count": [10, 20, 30]}))
    assert detector.median_ == pytest.approx(math.log1p(20))


def test_restored_state_and_valid_numeric_inputs_preserve_predictions():
    train = pd.DataFrame({"f_n_logs": [0, 1, 3, 7]})
    test = pd.DataFrame({"f_n_logs": ["0", "3", "7.5", "127"]})
    fitted = ZScoreBaselineDetector().fit(train)
    restored = ZScoreBaselineDetector()
    # Model bundles restore these two parameters directly without a new fit.
    restored.median_, restored.mad_ = fitted.median_, fitted.mad_
    labels, scores = fitted.predict(test)
    restored_labels, restored_scores = restored.predict(test)
    np.testing.assert_array_equal(restored_labels, labels)
    np.testing.assert_array_equal(restored_scores, scores)
    expected_scores = np.maximum((np.log1p([0.0, 3.0, 7.5, 127.0]) - math.log(4)) / (1.4826 * math.log(2)), 0.0)
    np.testing.assert_allclose(scores, expected_scores)
    fitted.threshold = scores[-1]
    assert fitted.predict(test)[0][-1] == 0


def test_empty_windows_preserve_existing_behavior():
    detector = ZScoreBaselineDetector().fit(pd.DataFrame({"f_n_logs": [1, 3, 7]}))
    empty = pd.DataFrame({"f_n_logs": pd.Series([], dtype="Int64")})
    assert detector.fit(empty) is detector
    assert (detector.median_, detector.mad_) == (0.0, 1.0)
    labels, scores = detector.predict(empty)
    assert labels.shape == scores.shape == (0,)
    assert labels.dtype == np.dtype(int) and scores.dtype == np.dtype(float)


@pytest.mark.parametrize(
    ("counts", "expected_center", "expected_spread", "expected_scale"),
    [
        pytest.param([5, 5, 10], math.log(6), math.sqrt(2) * math.log(11 / 6) / 3,
                     1.4826 * math.sqrt(2) * math.log(11 / 6) / 3, id="std"),
        pytest.param([5, 5], math.log(6), 1.0, 1.4826, id="constant"),
        pytest.param([0, 0], 0.0, 1.0, 1.4826, id="all-zero"),
        # The MAD is zero and the fallback std is below 1e-6.
        # A scale of 1.0 avoids amplifying tiny variation, leaving the clipped log difference.
        pytest.param([1_000_000, 1_000_000, 1_000_001], math.log(1_000_001),
                     math.sqrt(2) * math.log1p(1 / 1_000_001) / 3, 1.0, id="tiny-std"),
    ],
)
def test_degenerate_training_spread(counts, expected_center, expected_spread, expected_scale):
    detector = ZScoreBaselineDetector()
    detector.fit(pd.DataFrame({"f_n_logs": [1, 3, 7]}))
    detector.fit(pd.DataFrame({"f_n_logs": counts}))

    predictions, scores = detector.predict(pd.DataFrame({"f_n_logs": [0, 2_000_000]}))

    assert detector.median_ == pytest.approx(expected_center)
    assert detector.mad_ == pytest.approx(expected_spread, rel=1e-6, abs=0)
    np.testing.assert_allclose(
        scores, [0.0, (math.log1p(2_000_000) - expected_center) / expected_scale]
    )
    np.testing.assert_array_equal(predictions, [0, int(scores[1] > 3.0)])


def test_runner_refits_registered_zscore_on_two_clean_rolling_folds(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "PROJECT_ROOT", str(tmp_path))
    config = tmp_path / "experiment.yaml"
    config.write_text(
        yaml.safe_dump(
            {
                "data": {"timestamp_column": "ts_epoch"},
                "leakage_prevention": {"buffer_gap_mins": 60, "clean_train_only": True},
            }
        ),
        encoding="utf-8",
    )
    evaluation = EvaluationRunner(str(config))
    name = "Baseline_ZScore"
    detector = evaluation.get_registered_detectors()[name]
    windows = pd.DataFrame(
        [
            (0, 5, 0), (1, 5, 0), (2, 5, 0), (3, 1_000_000, 1),
            (30, 1_000_000, 1), (40, 1_000, 1), (41, 5, 0),
            (55, 100, 0), (56, 100, 0), (57, 100, 0), (58, 1_000_000, 1),
            (80, 1_000_000, 1), (90, 1_000, 0), (91, 100_000, 1), (100, 100, 0),
        ],
        columns=["ts_epoch", "f_n_logs", "y"],
    )
    windows["ts_epoch"] *= 300
    scenario = {
        "strategy": "rolling_cv",
        "unit": "time",
        "n_splits": 2,
        "train_window_ratio": 0.25,
        "test_window_ratio": 0.25,
    }

    results = evaluation.run_scenario(windows, "rolling_cv", scenario, {name: detector})

    columns = ["scenario", "fold", "detector", "train_size", "test_size", "gap_size",
               "TP", "FP", "FN", "TN", "F1"]
    assert list(results[columns].itertuples(index=False, name=None)) == [
        ("rolling_cv", 0, name, 3, 6, 1, 2, 0, 0, 4, 1.0),
        ("rolling_cv", 1, name, 3, 3, 1, 1, 0, 0, 2, 1.0),
    ]
    assert detector.median_ == pytest.approx(math.log1p(100))
