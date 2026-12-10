"""
test_evidence.py — Kiểm thử đơn vị cho [K8] Evidence Schema, Top-K Feature Deviation & Validator.
Chạy: python -m pytest tests/test_evidence.py -v
"""

import os
import sys

import pandas as pd
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.alert.alert_factory import AlertFactory  # noqa: E402
from src.alert.evidence import (  # noqa: E402
    build_evidence,
    build_top_features,
    compute_train_feature_stats,
    validate_evidence,
)


def test_compute_train_stats_and_build_top_features():
    train_df = pd.DataFrame(
        {
            "f_n_logs": [100, 110, 90, 105, 95],
            "f_n_nodes": [10, 12, 8, 11, 9],
            "f_sev_FATAL": [0, 0, 0, 0, 0],
            "f_sev_ERROR": [1, 2, 1, 0, 1],
        }
    )
    cols = ["f_n_logs", "f_n_nodes", "f_sev_FATAL", "f_sev_ERROR"]
    stats = compute_train_feature_stats(train_df, cols)

    window_row = {
        "f_n_logs": 500,
        "f_n_nodes": 50,
        "f_sev_FATAL": 20,  # train std == 0 -> tiny-std fallback tạo z rất lớn
        "f_sev_ERROR": 1,
        "gt_is_alert": 1,   # phải bị lọc bỏ
    }
    top3 = build_top_features(window_row, stats, top_k=3)

    assert len(top3) == 3
    assert top3[0]["name"] == "f_n_logs"
    assert top3[0]["z"] > 0
    assert any(item["name"] == "f_n_nodes" for item in top3)
    assert all(item["name"] != "gt_is_alert" for item in top3)
    for item in top3:
        assert set(item.keys()) == {"name", "value", "train_mean", "train_std", "z"}


def test_build_evidence_and_validate_passes():
    ev = build_evidence(
        ts_epoch=1118765100,
        features={"f_n_logs": 16422, "f_sev_FATAL": 16384, "y": 1, "gt_alert_lines": 16384},
        method="isolation_forest",
        detector_version="if_bgl_v1.0",
        score=0.892,
        threshold=0.634,
        severity_rule="ESCALATION_FATAL_PLUS_IF",
        top_features=[
            {"name": "f_sev_FATAL", "value": 16384.0, "train_mean": 12.5, "train_std": 45.1, "z": 362.9}
        ],
        context={"top_components": ["KERNEL"], "prev_window_alert": False},
    )

    # Nhãn ground-truth tự động bị loại khỏi features
    assert "y" not in ev["features"]
    assert "gt_alert_lines" not in ev["features"]

    ok, errors = validate_evidence(ev)
    assert ok, f"Evidence không hợp lệ: {errors}"


def test_validate_evidence_catches_leakage_and_missing_fields():
    bad_ev = {
        "window": {"ts_epoch": 1118765100, "ts_utc": "2005-06-14T16:05:00", "duration_sec": 300, "total_logs": 10},
        "features": {"f_n_logs": 10, "gt_is_alert": 1},
        "detector_detail": {
            "method": "isolation_forest",
            "score": 0.9,
            "threshold": 0.6,
            "top_features": [{"name": "f_n_logs", "value": 10}],  # thiếu train_mean, train_std, z
        },
    }
    ok, errors = validate_evidence(bad_ev)
    assert not ok
    assert any("ts_utc" in e for e in errors)
    assert any("gt_is_alert" in e for e in errors)
    assert any("train_mean" in e for e in errors)


def test_alert_factory_output_passes_evidence_validator():
    alert = AlertFactory().create_alert(
        ts_epoch=1118765100,
        source="bgl",
        detector="Rule_FATAL",
        alert_type="RULE_FATAL_LOG",
        score=76.0,
        threshold=1.0,
        features={"f_n_logs": 98, "f_sev_FATAL": 76},
    )
    ok, errors = validate_evidence(alert.evidence)
    assert ok, errors


def test_top_features_filters_label_even_when_present_in_train_stats():
    stats = {
        "f_n_logs": (100.0, 10.0),
        "gt_is_alert": (0.0, 0.0),
        "y": (0.0, 0.0),
    }
    window = {"f_n_logs": 150.0, "gt_is_alert": 1.0, "y": 1.0}
    top = build_top_features(window, stats, top_k=3, use_log1p=False)
    assert [item["name"] for item in top] == ["f_n_logs"]
    assert top[0]["z"] == 5.0


@pytest.mark.parametrize(
    "mutator,expected_substr",
    [
        (lambda ev: ev["window"].__setitem__("ts_utc", "not-a-timestampZ"), "ts_utc"),
        (lambda ev: ev["window"].__setitem__("ts_epoch", -1), "ts_epoch"),
        (lambda ev: ev["window"].__setitem__("total_logs", -5), "total_logs"),
        (lambda ev: ev["detector_detail"].pop("detector_version"), "detector_version"),
        (lambda ev: ev["detector_detail"].__setitem__("score", float("nan")), "score"),
        (lambda ev: ev["detector_detail"].__setitem__("top_features", []), "top_features"),
        (
            lambda ev: ev["detector_detail"]["top_features"].append(
                {"name": "gt_is_alert", "value": 1, "train_mean": 0, "train_std": 1, "z": 1.0}
            ),
            "gt_is_alert",
        ),
    ],
)
def test_validate_evidence_negative_cases(mutator, expected_substr):
    ev = build_evidence(
        ts_epoch=1118765100,
        features={"f_n_logs": 100},
        method="isolation_forest",
        detector_version="if_v1",
        score=0.9,
        threshold=0.5,
        top_features=[{"name": "f_n_logs", "value": 100.0, "train_mean": 10.0, "train_std": 5.0, "z": 18.0}],
    )
    mutator(ev)
    ok, errors = validate_evidence(ev)
    assert not ok
    assert any(expected_substr in err for err in errors)


def test_extra_detector_detail_cannot_override_top_features():
    ev = build_evidence(
        ts_epoch=1118765100,
        features={"f_n_logs": 100},
        method="isolation_forest",
        detector_version="if_v1",
        score=0.9,
        threshold=0.5,
        top_features=[{"name": "f_n_logs", "value": 100.0, "train_mean": 10.0, "train_std": 5.0, "z": 18.0}],
        extra_detector_detail={
            "top_features": [{"name": "gt_is_alert", "value": 1, "train_mean": 0, "train_std": 1, "z": 99.0}],
            "gt_is_alert": 1,
            "note": "ok",
        },
    )
    assert ev["detector_detail"]["note"] == "ok"
    assert "gt_is_alert" not in ev["detector_detail"]
    assert [item["name"] for item in ev["detector_detail"]["top_features"]] == ["f_n_logs"]
    ok, errors = validate_evidence(ev)
    assert ok, errors


def test_constant_train_feature_does_not_explode_z_with_tiny_std():
    """std == 0 trên Train không chia 1e-6 (tránh z=17015); đánh dấu is_constant_break."""
    train_df = pd.DataFrame({
        "f_sev_other": [0, 0, 0, 0],
        "f_sev_FATAL": [0, 1, 0, 2],
    })
    stats = compute_train_feature_stats(train_df, ["f_sev_other", "f_sev_FATAL"])
    top = build_top_features({"f_sev_other": 1, "f_sev_FATAL": 50}, stats, top_k=2)

    assert top[0]["name"] == "f_sev_FATAL"
    assert top[0]["z"] > 0
    other_item = next(item for item in top if item["name"] == "f_sev_other")
    assert other_item["z"] == 0.0
    assert other_item["is_constant_break"] is True


def test_build_and_validate_evidence_rejects_python_float_nan_and_total_alerts_gt():
    ev = build_evidence(
        ts_epoch=1118765100,
        features={"f_n_logs": 10, "f_bad_nan": float("nan"), "f_bad_inf": float("inf")},
        method="rule_fatal",
        detector_version="v1",
        score=1.0,
        threshold=0.0,
        total_alerts_gt=5,
    )
    assert ev["features"]["f_bad_nan"] == 0.0
    assert ev["features"]["f_bad_inf"] == 0.0
    assert "total_alerts_gt" not in ev["window"]
    ok, errors = validate_evidence(ev)
    assert ok, errors

    # Nếu tự chèn float('nan') hoặc total_alerts_gt vào evidence -> validate phải chặn
    ev["features"]["f_bad_nan"] = float("nan")
    ev["window"]["total_alerts_gt"] = 5
    ok2, errors2 = validate_evidence(ev)
    assert not ok2
    assert any("NaN/Inf" in e for e in errors2)
    assert any("total_alerts_gt" in e for e in errors2)
