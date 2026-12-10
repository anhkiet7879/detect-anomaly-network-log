import json

import numpy as np
import pandas as pd

from src.alert.alert_factory import AlertFactory
from src.alert.evidence import build_evidence, build_feature_deviation_details, validate_evidence


def test_prediction_alert_preserves_constant_breaks_and_serializes_clean_features():
    window = {
        "ts_epoch": 1118765100,
        "f_n_logs": 18,
        "f_n_nodes": 8,
        "f_n_components": 4,
        "f_sev_other": 1,
        "f_sev_WARNING": float("nan"),
        "f_sev_ERROR": float("inf"),
        "f_sev_FAILURE": float("-inf"),
        "gt_alert_lines": 5,
    }
    stats = {
        "f_n_logs": (0.0, 1.0),
        "f_n_nodes": (0.0, 1.0),
        "f_n_components": (0.0, 1.0),
        "f_sev_other": (0.0, 0.0),
        "gt_alert_lines": (0.0, 0.0),
    }
    details = build_feature_deviation_details(window, stats)
    alert = AlertFactory().from_detector_predictions(
        pd.DataFrame([window]),
        y_pred=[1],
        scores=[0.9],
        detector="Isolation_Forest",
        alert_type="IF_MULTIVARIATE",
        threshold=0.5,
        extra_details_per_row=[details],
    )[0]

    evidence = alert.evidence
    assert "total_alerts_gt" not in evidence["window"]
    assert "gt_alert_lines" not in evidence["features"]
    for name in ("f_sev_WARNING", "f_sev_ERROR", "f_sev_FAILURE"):
        assert evidence["features"][name] == 0.0
    detector_detail = evidence["detector_detail"]
    assert [item["name"] for item in detector_detail["top_features"]] == [
        "f_n_logs", "f_n_nodes", "f_n_components"
    ]
    constant_break, = detector_detail["constant_break_features"]
    assert constant_break["name"] == "f_sev_other"
    assert constant_break["z"] == 0.0
    assert constant_break["is_constant_break"] is True
    assert validate_evidence(evidence) == (True, [])
    assert json.loads(json.dumps(evidence, allow_nan=False)) == evidence


def test_direct_factory_omits_ground_truth_and_normalizes_numpy_values():
    alert = AlertFactory().create_alert(
        ts_epoch=1118765100,
        source="bgl",
        detector="Rule_FATAL",
        alert_type="RULE_FATAL_LOG",
        score=1.0,
        threshold=1.0,
        total_alerts_gt=7,
        features={"f_n_logs": np.float32(float("nan")), "y": 1, "total_alerts_gt": 7},
    )
    assert "total_alerts_gt" not in alert.evidence["window"]
    assert alert.evidence["window"]["total_logs"] == 0
    assert alert.evidence["features"] == {"f_n_logs": 0.0}
    assert validate_evidence(alert.evidence) == (True, [])


def test_isolation_forest_evidence_can_report_only_constant_breaks():
    features = {"f_n_logs": 3}
    details = build_feature_deviation_details(features, {"f_n_logs": (0.0, 0.0)})
    evidence = build_evidence(
        ts_epoch=1118765100,
        features=features,
        method="isolation_forest",
        detector_version="if_v1",
        score=0.9,
        threshold=0.5,
        **details,
    )
    assert evidence["detector_detail"]["top_features"] == []
    assert validate_evidence(evidence) == (True, [])

    evidence["detector_detail"]["constant_break_features"][0]["is_constant_break"] = False
    valid, errors = validate_evidence(evidence)
    assert not valid
    assert any("constant_break_features[0]" in error for error in errors)
