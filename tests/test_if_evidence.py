"""
test_if_evidence.py — Kiểm thử đơn vị cho [H8] bằng chứng của Isolation Forest
(IsolationForestModel.explain_row / explain / to_alerts trong src/models/isolation_forest.py).
Chạy: python -m pytest tests/test_if_evidence.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.alert.alert_factory import AlertFactory  # noqa: E402
from src.alert.evidence import compute_train_feature_stats, validate_evidence  # noqa: E402
from src.models.isolation_forest import IsolationForestModel  # noqa: E402

FEATS = ["f_n_logs", "f_sev_FATAL", "f_sev_INFO", "f_n_nodes"]
DETECTION_CFG = os.path.join(ROOT, "config", "detection.yaml")


def _train(n=600, seed=0, start=1_000_000):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "ts_epoch": start + 300 * np.arange(n),
            "f_n_logs": np.round(rng.normal(100, 5, n)).astype(int),
            "f_sev_FATAL": 0,  # hằng số trên Train -> chỉ có thể là constant_break
            "f_sev_INFO": np.round(rng.normal(90, 5, n)).astype(int),
            "f_n_nodes": np.round(rng.normal(15, 1.5, n)).astype(int),
            "y": 0,
        }
    )


def _fit():
    return IsolationForestModel(FEATS, random_state=42).fit(_train())


def _test_df():
    """4 dòng: bình thường, rỗng, lệch mạnh f_n_logs + f_sev_INFO, có FATAL (Train toàn 0)."""
    return pd.DataFrame(
        {
            "ts_epoch": [2_000_000, 2_000_300, 2_000_600, 2_000_900],
            "f_n_logs": [100, 0, 50_000, 100],
            "f_sev_FATAL": [0, 0, 0, 40],
            "f_sev_INFO": [90, 0, 49_000, 60],
            "f_n_nodes": [15, 0, 15, 15],
            "y": [0, 0, 1, 1],
            "gt_alert_types": ["", "", "KERNDTLB", "APPREAD"],
        }
    )


def test_train_stats_match_k8_definition():
    """train_stats_ của H7 phải trùng compute_train_feature_stats (K8) trên cửa sổ không rỗng."""
    tr = _train()
    m = IsolationForestModel(FEATS).fit(tr)
    k8 = compute_train_feature_stats(tr[tr["f_n_logs"] > 0], FEATS, use_log1p=True)
    for c in FEATS:
        assert m.train_stats_[c] == pytest.approx(k8[c], abs=1e-9)


def test_explain_row_ranks_largest_deviation_first():
    m = _fit()
    row = _test_df().iloc[2].to_dict()
    d = m.explain_row(row)
    names = [f["name"] for f in d["top_features"]]
    assert set(names[:2]) == {"f_sev_INFO", "f_n_logs"}
    zs = [abs(f["z"]) for f in d["top_features"]]
    assert zs == sorted(zs, reverse=True)
    assert len(d["top_features"]) <= 3
    assert d["method"] == "isolation_forest"
    assert d["detector_version"] == m.version
    assert d["score_quantile"] == m.score_quantile
    for f in d["top_features"]:
        assert set(f) >= {"name", "value", "train_mean", "train_std", "z"}
    assert d["top_features"][0]["value"] in (50_000.0, 49_000.0)  # giá trị gốc, không phải log1p


def test_explain_row_constant_feature_goes_to_constant_break():
    """f_sev_FATAL luôn = 0 ở Train: cửa sổ có FATAL phải vào constant_break_features, z = 0."""
    m = _fit()
    d = m.explain_row(_test_df().iloc[3].to_dict())
    cb = d["constant_break_features"]
    assert [f["name"] for f in cb] == ["f_sev_FATAL"]
    assert cb[0]["is_constant_break"] is True and cb[0]["z"] == 0
    assert "f_sev_FATAL" not in [f["name"] for f in d["top_features"]]


def test_explain_row_ignores_label_columns():
    m = _fit()
    d = m.explain_row(_test_df().iloc[2].to_dict())
    all_names = [f["name"] for f in d["top_features"] + d["constant_break_features"]]
    assert all(n in FEATS for n in all_names)


def test_explain_only_flagged_rows():
    m = _fit()
    df = _test_df()
    y_pred, _ = m.predict(df)
    out = m.explain(df, y_pred)
    assert len(out) == len(df)
    for pos in range(len(df)):
        assert (out[pos] is None) == (y_pred[pos] == 0)
    assert y_pred[1] == 0 and out[1] is None  # cửa sổ rỗng không bao giờ có bằng chứng


def test_explain_length_mismatch_raises():
    m = _fit()
    with pytest.raises(ValueError):
        m.explain(_test_df(), [1, 0])


def test_explain_requires_fit():
    m = IsolationForestModel(FEATS)
    with pytest.raises(RuntimeError):
        m.explain_row({"f_n_logs": 1})


def test_to_alerts_evidence_is_valid():
    m = _fit()
    df = _test_df()
    alerts = m.to_alerts(df, factory=AlertFactory(detection_config_path=DETECTION_CFG))
    y_pred, _ = m.predict(df)
    assert len(alerts) == int(y_pred.sum()) >= 1
    for a in alerts:
        rec = a.to_dict()
        assert rec["detector"] == "Isolation_Forest"
        assert rec["alert_type"] == "IF_MULTIVARIATE"
        assert rec["threshold"] == pytest.approx(m.threshold_)
        ok, errs = validate_evidence(rec["evidence"])
        assert ok, errs
        det = rec["evidence"]["detector_detail"]
        assert det["method"] == "isolation_forest"
        assert det["detector_version"] == m.version
        assert det["top_features"] or det["constant_break_features"]
        # Không rò nhãn
        assert "y" not in rec["evidence"]["features"]
        assert not any(k.startswith("gt_") for k in rec["evidence"]["features"])


def test_explain_same_after_save_load(tmp_path):
    m = _fit()
    m.save(str(tmp_path))
    m2 = IsolationForestModel.load(str(tmp_path))
    row = _test_df().iloc[2].to_dict()
    assert m2.explain_row(row) == m.explain_row(row)


# --- Review #118 (Kiệt): explain() kiểm tra ngay từ đầu, kể cả khi y_pred truyền vào toàn 0 ---
def test_explain_unfitted_raises_even_with_all_zero_pred():
    m = IsolationForestModel(FEATS)
    with pytest.raises(RuntimeError):
        m.explain(_test_df(), [0, 0, 0, 0])


def test_explain_missing_feature_column_raises_even_with_all_zero_pred():
    m = _fit()
    df = _test_df().drop(columns=["f_sev_INFO"])
    with pytest.raises(KeyError):
        m.explain(df, [0, 0, 0, 0])


def test_explain_rejects_2d_pred():
    m = _fit()
    with pytest.raises(ValueError):
        m.explain(_test_df(), [[0, 0], [0, 1]])


def test_explain_non_default_index_maps_by_position():
    m = _fit()
    df = _test_df()
    df.index = [40, 10, 30, 20]  # index lộn xộn: kết quả vẫn theo vị trí dòng
    y_pred, _ = m.predict(df)
    out = m.explain(df, y_pred)
    ref = m.explain(df.reset_index(drop=True), y_pred)
    assert out == ref


@pytest.mark.parametrize("bad_top_k", [0, -1])
def test_explain_row_rejects_top_k_below_one(bad_top_k):
    m = _fit()
    with pytest.raises(ValueError):
        m.explain_row(_test_df().iloc[2].to_dict(), top_k=bad_top_k)
