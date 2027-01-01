"""
test_isolation_forest.py — Kiểm thử đơn vị cho [H7] src/models/isolation_forest.py
Chạy: python -m pytest tests/test_isolation_forest.py -v
"""

import json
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


def test_window_sec_default_and_roundtrip(tmp_path):
    model = IsolationForestModel(FEATS).fit(_normal())
    assert model.window_sec == 300
    assert model.get_params()["window_sec"] == 300
    assert model.manifest()["window_sec"] == 300
    model.save(tmp_path)
    assert IsolationForestModel.load(tmp_path).window_sec == 300


def test_save_rejects_mutated_window_sec_preserving_artifacts(tmp_path):
    model = IsolationForestModel(FEATS, n_estimators=5).fit(_normal())
    model.save(tmp_path)
    original = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    model.window_sec = -1
    with pytest.raises(ValueError, match="window_sec"):
        model.save(tmp_path)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == original
    assert IsolationForestModel.load(tmp_path).window_sec == 300


def test_window_sec_from_config_and_override(tmp_path):
    config = tmp_path / "detection.yaml"
    config.write_text("alert_engine:\n  window_duration_sec: 600\n", encoding="utf-8")
    assert IsolationForestModel.from_config(FEATS, detection_config=config).window_sec == 600
    assert IsolationForestModel.from_config(FEATS, detection_config=config, window_sec=900).window_sec == 900
    assert IsolationForestModel.from_config().window_sec == 300


@pytest.mark.parametrize("bad", [0, -300, True, 300.5, np.timedelta64(300, "s")])
def test_rejects_invalid_window_sec(bad):
    with pytest.raises(ValueError, match="window_sec"):
        IsolationForestModel(FEATS, window_sec=bad)


def test_rejects_non_mapping_alert_engine(tmp_path):
    config = tmp_path / "detection.yaml"
    config.write_text("alert_engine: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="alert_engine"):
        IsolationForestModel.from_config(FEATS, detection_config=config)


@pytest.mark.parametrize(
    "top, param, expected",
    [(600, 300, None), (600, None, 600), (None, 600, 600), (None, None, 300)],
)
def test_load_window_sec_manifest_variants(tmp_path, top, param, expected):
    IsolationForestModel(FEATS, n_estimators=5).fit(_normal()).save(tmp_path)
    path = tmp_path / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for section, value in ((manifest, top), (manifest["params"], param)):
        if value is None:
            section.pop("window_sec", None)
        else:
            section["window_sec"] = value
    path.write_text(json.dumps(manifest), encoding="utf-8")
    if expected is None:
        with pytest.raises(ValueError, match="window_sec"):
            IsolationForestModel.load(tmp_path)
    else:
        assert IsolationForestModel.load(tmp_path).window_sec == expected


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
    m.fit(pd.concat([_normal(seed=0), _empty(30)], ignore_index=True))
    mean1 = m.train_stats_["f_n_logs"][0]
    t1, r1 = m.threshold_, m.train_range_
    assert m.n_train_ == 600 and m.n_train_skipped_empty_ == 30

    second = _normal(n=200, seed=5, start=5_000_000)
    second["f_n_logs"] = second["f_n_logs"] * 10
    m.fit(second)
    # trạng thái phải là của lần fit thứ 2, không cộng dồn / giữ lại từ lần 1
    assert m.n_train_ == 200 and m.n_train_skipped_empty_ == 0
    assert m.train_stats_["f_n_logs"][0] == pytest.approx(np.log1p(second["f_n_logs"].to_numpy(float)).mean())
    assert m.train_stats_["f_n_logs"][0] != pytest.approx(mean1)
    assert m.train_range_ != r1 and m.train_range_[0] == 5_000_000
    assert m.threshold_ != t1


def test_deterministic_with_same_seed():
    a = IsolationForestModel(FEATS, random_state=7).fit(_normal())
    b = IsolationForestModel(FEATS, random_state=7).fit(_normal())
    test = _normal(100, seed=3)
    np.testing.assert_allclose(a.score(test), b.score(test))


@pytest.mark.parametrize(
    "bad", [["y"], ["gt_is_alert"], ["ts_epoch"], ["ts_hour"], ["f_n_logs", "ts_utc_offset"], ["f_n_logs", "f_n_logs"], []]
)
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


# ---------------------------------------------------------------- regression (review PR #102)
@pytest.mark.parametrize("bad_value", [np.nan, -np.inf, np.inf, "abc"])
def test_invalid_empty_col_raises_not_treated_as_empty(bad_value):
    """NaN/-Inf/chuỗi ở f_n_logs phải báo lỗi, không được coi là cửa sổ rỗng (score 0, label 0)."""
    m = IsolationForestModel(FEATS).fit(_normal())
    test = _normal(10, seed=2).astype({"f_n_logs": object})
    test.loc[4, "f_n_logs"] = bad_value
    with pytest.raises(ValueError):
        m.predict(test)
    train = _normal().astype({"f_n_logs": object})
    train.loc[7, "f_n_logs"] = bad_value
    with pytest.raises(ValueError):
        IsolationForestModel(FEATS).fit(train)


def test_nan_in_other_feature_on_empty_row_raises():
    m = IsolationForestModel(FEATS).fit(_normal())
    test = pd.concat([_normal(5, seed=2), _empty(3)], ignore_index=True).astype({"f_sev_INFO": float})
    test.loc[6, "f_sev_INFO"] = np.nan  # dòng rỗng (f_n_logs == 0) nhưng có NaN
    with pytest.raises(ValueError):
        m.predict(test)
    train = pd.concat([_normal(), _empty(3)], ignore_index=True).astype({"f_sev_FATAL": float})
    train.loc[601, "f_sev_FATAL"] = np.inf
    with pytest.raises(ValueError):
        IsolationForestModel(FEATS).fit(train)


def test_missing_column_raises_even_for_empty_or_all_empty_input():
    m = IsolationForestModel(FEATS).fit(_normal())
    with pytest.raises(KeyError):
        m.predict(_normal(0).drop(columns=["f_sev_INFO"]))
    with pytest.raises(KeyError):
        m.predict(_empty(5).drop(columns=["f_sev_FATAL"]))
    with pytest.raises(KeyError):
        IsolationForestModel(FEATS).fit(_empty(100).drop(columns=["f_sev_INFO"]))


def test_save_unfitted_does_not_touch_existing_artifact(tmp_path):
    m = IsolationForestModel(FEATS).fit(_normal())
    paths = m.save(str(tmp_path))
    before = {k: open(v, "rb").read() for k, v in paths.items()}
    with pytest.raises(RuntimeError):
        IsolationForestModel(FEATS).save(str(tmp_path))
    after = {k: open(v, "rb").read() for k, v in paths.items()}
    assert before == after
    assert sorted(os.listdir(tmp_path)) == ["isolation_forest.joblib", "manifest.json"]  # không sót file .tmp
    np.testing.assert_allclose(IsolationForestModel.load(str(tmp_path)).score(_normal(20, seed=4)),
                               m.score(_normal(20, seed=4)))


def test_save_unfitted_into_new_dir_creates_nothing(tmp_path):
    target = tmp_path / "models" / "bgl"
    with pytest.raises(RuntimeError):
        IsolationForestModel(FEATS).save(str(target))
    assert not target.exists()


@pytest.mark.parametrize("q", [0.5, 0.9, 0.99])
def test_identical_windows_not_flagged_strict_tie_policy(q):
    """Train toàn cửa sổ giống hệt -> mọi điểm Train bằng ngưỡng; cửa sổ giống hệt không bị gắn cờ."""
    const = pd.DataFrame({"ts_epoch": 300 * np.arange(200), "f_n_logs": 100, "f_sev_FATAL": 0, "f_sev_INFO": 100, "y": 0})
    m = IsolationForestModel(FEATS, score_quantile=q).fit(const)
    y_pred, scores = m.predict(const.iloc[:100])
    assert np.all(scores == m.threshold_)
    assert y_pred.sum() == 0
    # Lưu ý: Train hằng số thì IF không tách được -> mọi điểm (kể cả cửa sổ rất lệch) cùng điểm số
    # và không bị gắn cờ. Đây là giới hạn của IF (H8 báo ở constant_break_features), không phải lỗi tie policy.


def test_score_equal_threshold_is_not_flagged():
    m = IsolationForestModel(FEATS).fit(_normal())
    test = _normal(40, seed=6)
    scores = m.score(test)
    m.threshold_ = float(scores[0])  # ép một điểm đúng bằng ngưỡng
    y_pred, _ = m.predict(test)
    assert y_pred[0] == 0
    assert np.array_equal(y_pred, (scores > m.threshold_).astype(int))
