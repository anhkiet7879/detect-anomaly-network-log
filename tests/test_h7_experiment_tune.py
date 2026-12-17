"""
test_h7_experiment_tune.py — Kiểm thử phần chọn tham số của scripts/h7_if_experiment.py (review PR #102).
Chạy: python -m pytest tests/test_h7_experiment_tune.py -v
"""

import importlib.util
import os

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_spec = importlib.util.spec_from_file_location("h7_if_experiment", os.path.join(ROOT, "scripts", "h7_if_experiment.py"))
h7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(h7)

FEATS = ["f_n_logs", "f_sev_FATAL", "f_sev_INFO"]


def _windows(n, seed=0, start=1_000_000):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "ts_epoch": start + 300 * np.arange(n),
            "f_n_logs": rng.integers(50, 500, n),
            "f_sev_FATAL": rng.integers(0, 2, n),
            "f_sev_INFO": rng.integers(40, 480, n),
            "y": 0,
            "gt_alert_lines": 0,
        }
    )


def test_clean_mask_uses_y_and_gt_columns():
    df = pd.DataFrame(
        {
            "y": [0, 1, 0, 0, 0, np.nan],
            "gt_alert_lines": [0, 0, 3, 0, 0, 0],
            "gt_is_alert": [0, 0, 0, 1, 0, 0],
        }
    )
    assert h7.clean_mask(df).tolist() == [True, False, False, False, True, False]
    # thiếu cột gt_* -> chỉ dựa vào y
    assert h7.clean_mask(df[["y"]]).tolist() == [True, False, True, True, True, False]


def test_tune_subtrain_excludes_gt_alert_rows(monkeypatch):
    raw = _windows(400)
    raw.loc[100:109, "gt_alert_lines"] = 5  # y vẫn 0 nhưng nhãn gốc báo alert
    raw.loc[380:385, "y"] = 1  # validation có alert
    seen = []
    orig_fit = h7.IsolationForestModel.fit

    def spy(self, df):
        seen.append(df.copy())
        return orig_fit(self, df)

    monkeypatch.setattr(h7.IsolationForestModel, "fit", spy)
    best, rows = h7.tune(raw, FEATS, gap_sec=0.0, seed=0)
    assert seen, "tune phải fit ít nhất một mô hình"
    for df in seen:
        assert (df["gt_alert_lines"] == 0).all() and (df["y"] == 0).all()
    assert rows and best["tuned"]


def test_tune_short_fold_returns_defaults_instead_of_crash():
    raw = _windows(60)
    raw.loc[:40, ["f_n_logs", "f_sev_FATAL", "f_sev_INFO"]] = 0  # gần hết là cửa sổ rỗng
    raw.loc[55:59, "y"] = 1
    best, rows = h7.tune(raw, FEATS, gap_sec=0.0, seed=0)
    assert rows == [] and best["tuned"] is False
    assert best["n_estimators"] == 100 and best["score_quantile"] == pytest.approx(0.99)
