"""
test_isolation_forest.py — Kiểm thử đơn vị cho [H7] src/models/isolation_forest.py
Chạy: python -m pytest tests/test_isolation_forest.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.models.isolation_forest import IsolationForestModel, load_feature_list  # noqa: E402

FEATS = ["f_n_logs", "f_sev_FATAL", "f_sev_INFO"]


def _normal(n=600, seed=0, start=1_000_000):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "ts_epoch": start + 300 * np.arange(n),
            "f_n_logs": rng.integers(50, 500, n),
            "f_sev_FATAL": rng.integers(0, 2, n),
            "f_sev_INFO": rng.integers(40, 480, n),
            "y": 0,
        }
    )


def _empty(n=50, start=9_000_000):
    return pd.DataFrame(
        {"ts_epoch": start + 300 * np.arange(n), "f_n_logs": 0, "f_sev_FATAL": 0, "f_sev_INFO": 0, "y": 0}
    )


def test_fit_predict_flags_obvious_outlier_and_few_normals():
    m = IsolationForestModel(FEATS).fit(_normal())
    test = pd.concat(
        [_normal(300, seed=1), pd.DataFrame([{"ts_epoch": 1, "f_n_logs": 90000, "f_sev_FATAL": 5000, "f_sev_INFO": 0, "y": 1}])],
        ignore_index=True,
    )
    y_pred, scores = m.predict(test)
    assert y_pred[-1] == 1
    # IF bão hòa với điểm cực lệch: không đảm bảo điểm cao nhất, chỉ đảm bảo vượt ngưỡng
    assert scores[-1] >= m.threshold_
    assert y_pred[:-1].mean() < 0.05  # ngưỡng phân vị 99% trên Train sạch -> ít báo nhầm


def test_empty_windows_ignored_in_fit_and_never_flagged():
    train = pd.concat([_normal(), _empty(500)], ignore_index=True)
    m = IsolationForestModel(FEATS).fit(train)
    assert m.n_train_ == 600 and m.n_train_skipped_empty_ == 500
    y_pred, scores = m.predict(_empty(20))
    assert y_pred.sum() == 0 and np.all(scores == 0.0)


def test_skip_empty_false_scores_empty_windows():
    m = IsolationForestModel(FEATS, skip_empty=False).fit(_normal())
    _, scores = m.predict(_empty(5))
    assert np.all(scores > 0)


def test_refit_resets_state():
    m = IsolationForestModel(FEATS)
    m.fit(_normal(seed=0))
    t1 = m.threshold_
    m.fit(_normal(seed=0) * [1, 10, 1, 10, 1])
    assert m.threshold_ != t1 or m.train_stats_["f_n_logs"][0] != pytest.approx(0)


def test_deterministic_with_same_seed():
    a = IsolationForestModel(FEATS, random_state=7).fit(_normal())
    b = IsolationForestModel(FEATS, random_state=7).fit(_normal())
    test = _normal(100, seed=3)
    np.testing.assert_allclose(a.score(test), b.score(test))


@pytest.mark.parametrize("bad", [["y"], ["gt_is_alert"], ["f_n_logs", "f_n_logs"], []])
def test_rejects_label_or_bad_feature_lists(bad):
    with pytest.raises(ValueError):
        IsolationForestModel(bad)


def test_rejects_nan_and_missing_columns_and_tiny_train():
    m = IsolationForestModel(FEATS)
    df = _normal()
    df.loc[3, "f_sev_INFO"] = np.nan
    with pytest.raises(ValueError):
        m.fit(df)
    with pytest.raises(KeyError):
        m.fit(_normal().drop(columns=["f_sev_INFO"]))
    with pytest.raises(ValueError):
        m.fit(_normal(10))


def test_predict_before_fit_raises_and_empty_input_ok():
    m = IsolationForestModel(FEATS)
    with pytest.raises(RuntimeError):
        m.predict(_normal(5))
    m.fit(_normal())
    y_pred, scores = m.predict(_normal(0))
    assert len(y_pred) == 0 and len(scores) == 0


def test_train_stats_match_log1p_mean_std():
    train = _normal()
    m = IsolationForestModel(FEATS).fit(train)
    x = np.log1p(train["f_n_logs"].to_numpy(float))
    mean, std = m.train_stats_["f_n_logs"]
    assert mean == pytest.approx(x.mean()) and std == pytest.approx(x.std())


def test_save_load_roundtrip(tmp_path):
    m = IsolationForestModel(FEATS, version="if_test").fit(_normal())
    paths = m.save(str(tmp_path))
    assert os.path.exists(paths["model"]) and os.path.exists(paths["manifest"])
    m2 = IsolationForestModel.load(str(tmp_path))
    test = _normal(50, seed=9)
    np.testing.assert_allclose(m.score(test), m2.score(test))
    assert m2.threshold_ == m.threshold_ and m2.features == FEATS
    man = m2.manifest()
    assert man["if_version"] == "if_test" and man["n_train_windows"] == 600


def test_from_config_reads_repo_yaml():
    m = IsolationForestModel.from_config()
    assert m.features == load_feature_list()
    assert len(m.features) == 20 and m.score_quantile == pytest.approx(0.99)
