"""P2 checks on synthetic windows and log lines."""

from decimal import Decimal

import numpy as np
import pandas as pd
import pytest
import yaml

from src.alert.alert_factory import AlertFactory
from src.evaluation.runner import BaseDetector, RuleNewTemplateDetector, RuleRareTemplateDetector
from src.features.window_features import build_fold_features
from src.templates.log_template_extractor import LogTemplateExtractor


@pytest.fixture(params=[RuleNewTemplateDetector, RuleRareTemplateDetector])
def detector(request):
    return request.param()


@pytest.mark.parametrize(
    ("detector_class", "feature", "counts", "expected"),
    [
        (RuleNewTemplateDetector, "f_n_new_tpl_lines", [0, 1, 2], [0, 1, 1]),
        (RuleRareTemplateDetector, "f_n_rare_tpl_lines", [0, 9, 10, 11, 50, 500], [0, 0, 1, 1, 1, 1]),
    ],
)
def test_predict_at_boundaries(detector_class, feature, counts, expected):
    windows = pd.DataFrame({feature: counts}, index=list(reversed(range(len(counts)))))
    detector = detector_class()
    assert isinstance(detector, BaseDetector)
    predictions, scores = detector.predict(windows)
    assert isinstance(predictions, np.ndarray)
    assert np.issubdtype(predictions.dtype, np.integer)
    assert isinstance(scores, np.ndarray)
    assert scores.dtype == np.dtype("float64")
    assert predictions.shape == scores.shape == (len(counts),)
    np.testing.assert_array_equal(predictions, expected)
    np.testing.assert_array_equal(scores, counts)


def test_both_rules_can_trigger_and_create_pb003_alerts():
    windows = pd.DataFrame(
        {
            "ts_epoch": [0, 300, 600, 900],
            "f_n_new_tpl_lines": [0, 1, 0, 0],
            "f_n_rare_tpl_lines": [9, 10, 50, 500],
        }
    )
    factory = AlertFactory()
    alerts = []
    for rule in (RuleNewTemplateDetector(), RuleRareTemplateDetector()):
        labels, scores = rule.predict(windows)
        alerts.extend(
            factory.from_detector_predictions(
                windows, labels, scores, type(rule).__name__, rule.alert_type, rule.threshold
            )
        )

    assert [(a.ts_epoch, a.alert_type, a.playbook_id, a.severity, a.score) for a in alerts] == [
        (300, "NEW_TEMPLATE", "PB-003", "LOW", 1.0),
        (300, "RARE_TEMPLATE_BURST", "PB-003", "MEDIUM", 10.0),
        (600, "RARE_TEMPLATE_BURST", "PB-003", "HIGH", 50.0),
        (900, "RARE_TEMPLATE_BURST", "PB-003", "CRITICAL", 500.0),
    ]


def test_custom_threshold(detector):
    rule = type(detector)(threshold=np.int64(3))
    predictions, scores = rule.predict(pd.DataFrame({rule.feature_col: [1, 2, 3, 4]}))
    np.testing.assert_array_equal(predictions, [0, 0, 1, 1])
    np.testing.assert_array_equal(scores, [1.0, 2.0, 3.0, 4.0])


@pytest.mark.parametrize(
    ("threshold", "counts"),
    [
        (2**53 + 2, [2**53, 2**53 + 2, 2**53 + 4]),
        (2**63, [2**63 - 1024, 2**63, 2**63 + 2048]),
    ],
    ids=["above-float64-consecutive-range", "unsigned-64-bit"],
)
def test_exact_threshold_comparison_for_large_integer_counts(detector, threshold, counts):
    rule = type(detector)(threshold=threshold)
    windows = pd.DataFrame({rule.feature_col: pd.Series(counts, dtype="uint64")})
    predictions, scores = rule.predict(windows)
    np.testing.assert_array_equal(predictions, [0, 1, 1])
    assert [int(score) for score in scores] == counts


@pytest.mark.parametrize(
    "threshold",
    [0, -1, 1.5, 1.0, np.nan, np.inf, -np.inf, True, np.bool_(True), "1", None, 1 + 0j,
     np.timedelta64(1, "s"), Decimal("1.5"), 2**53 + 1, 10**400],
)
def test_rejects_invalid_threshold(detector, threshold):
    with pytest.raises(ValueError, match=detector.threshold_key):
        type(detector)(threshold=threshold)


def test_thresholds_match_detection_yaml():
    new = RuleNewTemplateDetector.from_yaml()
    rare = RuleRareTemplateDetector.from_yaml()
    assert new.threshold == RuleNewTemplateDetector().threshold == 1
    assert rare.threshold == RuleRareTemplateDetector().threshold == 10
    with open("config/detection.yaml", encoding="utf-8") as config_file:
        assert yaml.safe_load(config_file)["rule"]["rare_template_train_max"] == 10


def test_yaml_override_uses_threshold_validation(detector, tmp_path):
    path = tmp_path / "detection.yaml"
    path.write_text(f"rule:\n  {detector.threshold_key}: 4\n", encoding="utf-8")
    rule = type(detector).from_yaml(path)
    predictions, _ = rule.predict(pd.DataFrame({rule.feature_col: [3, 4]}))
    np.testing.assert_array_equal(predictions, [0, 1])

    path.write_text(f"rule:\n  {detector.threshold_key}: true\n", encoding="utf-8")
    with pytest.raises(ValueError, match=detector.threshold_key):
        type(detector).from_yaml(path)


@pytest.mark.parametrize("content", ["", "zscore: {}", "rule: null", "- rule", "rule: [1]"])
def test_yaml_requires_rule_mapping(tmp_path, content):
    path = tmp_path / "detection.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="detection.yaml: expected a 'rule' mapping"):
        RuleNewTemplateDetector.from_yaml(path)


def test_yaml_requires_the_requested_threshold(detector, tmp_path):
    path = tmp_path / "detection.yaml"
    path.write_text("rule: {}", encoding="utf-8")
    with pytest.raises(ValueError, match=rf"missing rule\.{detector.threshold_key}"):
        type(detector).from_yaml(path)


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("rule: {}\nrule: {new_template_min_lines: 4}", "duplicate key 'rule'"),
        ("rule:\n  new_template_min_lines: 1\n  new_template_min_lines: 4", "duplicate key 'new_template_min_lines'"),
        ("rule: [", None),
    ],
    ids=["duplicate-rule", "duplicate-threshold", "invalid-syntax"],
)
def test_yaml_rejects_malformed_detection_configs(tmp_path, content, message):
    path = tmp_path / "detection.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(yaml.YAMLError, match=message):
        RuleNewTemplateDetector.from_yaml(path)


def test_yaml_accepts_an_explicit_override_of_a_merged_threshold(tmp_path):
    path = tmp_path / "detection.yaml"
    path.write_text(
        "defaults: &defaults {new_template_min_lines: 1}\n"
        "rule: {<<: *defaults, new_template_min_lines: 4}\n",
        encoding="utf-8",
    )
    assert RuleNewTemplateDetector.from_yaml(path).threshold == 4


def test_empty_frame_requires_the_feature_column(detector):
    with pytest.raises(KeyError, match=detector.feature_col):
        detector.predict(pd.DataFrame())
    predictions, scores = detector.predict(pd.DataFrame(columns=[detector.feature_col]))
    assert predictions.shape == scores.shape == (0,)
    assert np.issubdtype(predictions.dtype, np.integer)
    assert scores.dtype == np.dtype("float64")


def test_rejects_missing_or_duplicate_feature(detector):
    with pytest.raises(KeyError, match=detector.feature_col):
        detector.predict(pd.DataFrame({"f_n_logs": [1]}))
    with pytest.raises(ValueError, match=detector.feature_col):
        detector.predict(pd.DataFrame([[1, 2]], columns=[detector.feature_col] * 2))


@pytest.mark.parametrize(
    "count",
    [-1, np.nan, pd.NA, np.inf, -np.inf, 1.5, True, np.bool_(False), 1 + 0j,
     np.complex128(1 + 2j), "2", "invalid", pd.Timestamp("2020-01-01"),
     np.timedelta64(1, "s"), Decimal("1.00000000000000001"), Decimal("NaN"),
     Decimal("Infinity"), Decimal("-Infinity"), Decimal("-1")],
)
def test_rejects_invalid_feature_values_without_coercion(detector, count):
    windows = pd.DataFrame({detector.feature_col: pd.Series([0, count], dtype=object)})
    with pytest.raises(ValueError, match=detector.feature_col):
        detector.predict(windows)


@pytest.mark.parametrize("dtype", [object, "int64", "uint64", "Int64"])
def test_rejects_integer_count_that_would_round(detector, dtype):
    windows = pd.DataFrame({detector.feature_col: pd.Series([2**53 + 1], dtype=dtype)})
    with pytest.raises(ValueError, match="not exactly representable"):
        detector.predict(windows)


def test_rejects_integer_count_that_would_overflow(detector):
    windows = pd.DataFrame({detector.feature_col: pd.Series([10**400], dtype=object)})
    with pytest.raises(ValueError, match="not exactly representable"):
        detector.predict(windows)


def test_accepts_exact_counts_in_mixed_numeric_column(detector):
    counts = pd.Series([0.0, Decimal("2.0"), np.int64(7), np.float32(10), 2**53 + 2], dtype=object)
    predictions, scores = detector.predict(pd.DataFrame({detector.feature_col: counts}))
    np.testing.assert_array_equal(scores, [0.0, 2.0, 7.0, 10.0, float(2**53 + 2)])
    assert predictions[0] == 0
    assert predictions[-1] == 1


def test_fit_and_predictions_ignore_ground_truth_and_are_stateless(detector):
    labels = {"y": [1, 0], "gt_alert_lines": [7, 0], "gt_alert_types": ["ERROR", ""]}
    windows = pd.DataFrame({detector.feature_col: [0, 10], **labels})
    train = pd.DataFrame({detector.feature_col: [500, 900], **labels})
    original_train = train.copy(deep=True)
    original_windows = windows.copy(deep=True)

    assert detector.fit(train) is detector
    predictions, scores = detector.predict(windows)
    np.testing.assert_array_equal(predictions, [0, 1])
    np.testing.assert_array_equal(scores, [0.0, 10.0])

    assert detector.fit(pd.DataFrame()) is detector
    tests = (
        windows.assign(y=[0, 1], gt_alert_lines=[0, 42], gt_alert_types=["", "FATAL"]),
        windows[[detector.feature_col]],
    )
    for test in tests:
        next_predictions, next_scores = detector.predict(test)
        np.testing.assert_array_equal(next_predictions, predictions)
        np.testing.assert_array_equal(next_scores, scores)

    scores[0] = 999.0
    pd.testing.assert_frame_equal(train, original_train)
    pd.testing.assert_frame_equal(windows, original_windows)


def synthetic_lines(start, messages):
    return pd.DataFrame(
        {
            "ts_epoch": start + np.arange(len(messages)),
            "message": messages,
            "node": "synthetic-node",
            "component": "APP",
            "severity_raw": "INFO",
            "gt_is_alert": 0,
            "gt_alert_type": "NORMAL",
        }
    )


def test_fold_features_use_only_train_clusters_and_counts(monkeypatch):
    extractor = LogTemplateExtractor()
    original_transform = extractor.transform

    def transform_inference_only(messages):
        assert extractor.inference_only
        fingerprint = extractor.fingerprint()
        ids, flags = original_transform(messages)
        assert extractor.fingerprint() == fingerprint
        return ids, flags

    monkeypatch.setattr(extractor, "transform", transform_inference_only)
    common = "heartbeat"
    rare = "disk offline"
    unseen = "packet capture stopped"
    train = synthetic_lines(0, [common] * 10 + [rare] * 9)
    test = synthetic_lines(3900, [common] * 10 + [rare] * 10 + [unseen] * 2)
    with open("config/detection.yaml", encoding="utf-8") as config_file:
        rare_max = yaml.safe_load(config_file)["rule"]["rare_template_train_max"]

    train_windows, test_windows = build_fold_features(train, test, extractor, rare_max=rare_max)
    assert train_windows["f_n_new_tpl_lines"].tolist() == [0]
    assert test_windows["f_n_new_tpl_lines"].tolist() == [2]
    assert test_windows["f_n_rare_tpl_lines"].tolist() == [10]
    assert extractor.templates()["train_count"].tolist() == [10, 9]

    new_rule = RuleNewTemplateDetector.from_yaml()
    rare_rule = RuleRareTemplateDetector.from_yaml()
    assert new_rule.fit(train_windows).predict(test_windows)[0].tolist() == [1]
    assert rare_rule.fit(train_windows).predict(test_windows)[0].tolist() == [1]

    # Reuse the extractor on a later synthetic fold with a different dictionary.
    second_train = synthetic_lines(4200, [unseen] * 10)
    second_test = synthetic_lines(8100, [rare] * 10 + [unseen] * 2)
    train_windows, test_windows = build_fold_features(
        second_train, second_test, extractor, rare_max=rare_max
    )
    assert test_windows["f_n_new_tpl_lines"].tolist() == [10]
    assert test_windows["f_n_rare_tpl_lines"].tolist() == [0]
    assert extractor.templates()["template"].tolist() == [unseen]
    assert new_rule.fit(train_windows).predict(test_windows)[0].tolist() == [1]
    assert rare_rule.fit(train_windows).predict(test_windows)[0].tolist() == [0]
