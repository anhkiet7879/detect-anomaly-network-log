"""Unit tests cho BGLModelBundle (Task 2 — Train/Inference artifact persistence & Zero Data Leakage)."""

from __future__ import annotations

from decimal import Decimal
import json
import os
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
import pytest
import yaml

from src.models.isolation_forest import IsolationForestModel
from src.pipeline.model_bundle import MAX_VALID_TS_EPOCH, BGLModelBundle

BASE_EPOCH = 1131566400  # 2005-11-09T20:00:00Z (chia hết cho 300)


def _make_clean_train_lines(n_windows: int = 20, lines_per_win: int = 3) -> pd.DataFrame:
    rows: List[dict] = []
    line_no = 1
    for w in range(n_windows):
        ts = BASE_EPOCH + w * 300
        for j in range(lines_per_win):
            rows.append(
                {
                    "line_no": line_no,
                    "ts_epoch": ts + j * 10,
                    "node": f"R02-M1-N{(w + j) % 4}",
                    "component": "KERNEL" if j % 2 == 0 else "APP",
                    "severity_raw": "INFO",
                    "message": f"normal heartbeat ok node {(w + j) % 4} seq {line_no}",
                    "gt_alert_type": "-",
                    "gt_is_alert": 0,
                }
            )
            line_no += 1
    return pd.DataFrame(rows)


def _fit_custom_window_bundle(tmp_path):
    config = tmp_path / "detection.yaml"
    config.write_text("alert_engine:\n  window_duration_sec: 600\n", encoding="utf-8")
    return BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(), detection_config=config, min_train_rows=10)


@pytest.mark.parametrize("window_sec", [300, 600])
def test_bundle_and_if_window_sec_roundtrip(tmp_path, window_sec) -> None:
    if window_sec == 600:
        bundle = _fit_custom_window_bundle(tmp_path)
    else:
        bundle = BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(), min_train_rows=10)
    target = tmp_path / "bundle"
    saved = bundle.save(target)
    manifest = json.loads(Path(saved["bundle_manifest"]).read_text(encoding="utf-8"))
    if_manifest = json.loads(Path(saved["manifest"]).read_text(encoding="utf-8"))
    assert manifest["window_sec"] == if_manifest["window_sec"] == if_manifest["params"]["window_sec"] == window_sec
    loaded = BGLModelBundle.load(target)
    assert loaded.window_sec == loaded.if_model.window_sec == window_sec


def test_bundle_load_rejects_window_sec_mismatch(tmp_path) -> None:
    bundle = _fit_custom_window_bundle(tmp_path)
    target = tmp_path / "bundle"
    path = Path(bundle.save(target)["bundle_manifest"])
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["window_sec"] = 300
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="window_sec"):
        BGLModelBundle.load(target)


def test_legacy_if_inherits_custom_bundle_window_sec(tmp_path) -> None:
    bundle = _fit_custom_window_bundle(tmp_path)
    target = tmp_path / "bundle"
    path = Path(bundle.save(target)["manifest"])
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest.pop("window_sec", None)
    manifest["params"].pop("window_sec", None)
    path.write_text(json.dumps(manifest), encoding="utf-8")
    loaded = BGLModelBundle.load(target)
    assert loaded.window_sec == loaded.if_model.window_sec == 600


def test_bundle_init_rejects_window_sec_mismatch() -> None:
    bundle = BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(), min_train_rows=10)
    with pytest.raises(ValueError, match="window_sec"):
        BGLModelBundle(
            extractor=bundle.extractor,
            zscore_detector=bundle.zscore_detector,
            if_model=bundle.if_model,
            components=bundle.components,
            train_counts=bundle.train_counts,
            win_sec=600,
            rare_max=bundle.rare_max,
        )


def test_bundle_save_rejects_mutated_if_window_sec_before_writing(tmp_path) -> None:
    bundle = BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(), min_train_rows=10)
    bundle.if_model.window_sec = 600
    target = tmp_path / "bundle"
    with pytest.raises(ValueError, match="window_sec"):
        bundle.save(target)
    assert not target.exists()


def test_bundle_save_rejects_float_win_sec_preserving_published_version(tmp_path) -> None:
    bundle = BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(), min_train_rows=10)
    target = tmp_path / "bundle"
    saved = bundle.save(target)
    current = Path(saved["current"]).read_bytes()
    versions = set((target / "versions").iterdir())
    bundle.win_sec = 300.0
    with pytest.raises(ValueError, match="win_sec"):
        bundle.save(target)
    assert Path(saved["current"]).read_bytes() == current
    assert set((target / "versions").iterdir()) == versions
    loaded = BGLModelBundle.load(target)
    assert loaded.window_sec == loaded.if_model.window_sec == 300


def test_bundle_save_normalizes_numpy_window_durations(tmp_path) -> None:
    bundle = BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(), min_train_rows=10)
    bundle.win_sec = np.int64(300)
    bundle.if_model.window_sec = np.int64(300)
    target = tmp_path / "bundle"
    bundle.save(target)
    loaded = BGLModelBundle.load(target)
    assert loaded.window_sec == loaded.if_model.window_sec == 300


@pytest.fixture(scope="module")
def label_bundle():
    return BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(), min_train_rows=10)


def _labeled_pair(flags):
    lines = _make_clean_train_lines(n_windows=1, lines_per_win=2)
    lines["gt_alert_type"] = ["KERNDTLB", "-"]
    lines["gt_is_alert"] = flags
    return lines


@pytest.mark.parametrize(
    "flags",
    [
        pd.array([pd.NA, False], dtype="boolean"),
        np.array([np.nan, 0.0]),
        pd.array([pd.NA, 0.0], dtype="Float64"),
        pd.array([pd.NA, 0], dtype="Int64"),
        np.array([None, False], dtype=object),
        pd.Categorical([None, False]),
        pd.array([pd.NA, "0"], dtype="string"),
    ],
    ids=["boolean", "float64", "Float64", "Int64", "object", "categorical", "string"],
)
def test_extract_windows_infers_missing_gt_per_row(label_bundle, flags) -> None:
    windows = label_bundle.extract_windows(_labeled_pair(flags), fill_empty=False)
    assert list(windows[["y", "gt_alert_lines", "gt_alert_types"]].itertuples(index=False, name=None)) == [
        (1, 1, "KERNDTLB")
    ]


def test_extract_windows_preserves_explicit_gt_flags(label_bundle) -> None:
    lines = _labeled_pair([False, False])
    window = label_bundle.extract_windows(lines, fill_empty=False).iloc[0]
    assert (window.y, window.gt_alert_lines, window.gt_alert_types) == (0, 0, "")
    lines["gt_alert_type"] = "-"
    lines["gt_is_alert"] = pd.array([True, pd.NA], dtype="boolean")
    assert label_bundle.extract_windows(lines, fill_empty=False).loc[0, "gt_alert_lines"] == 1


@pytest.mark.parametrize(
    "bad",
    [
        -1, -1.0, "-1", Decimal("-1"),
        0.8, 1.5, "0.8", Decimal("0.8"), "1e-400",
        2, 2.0, "2", Decimal("2"),
        float("inf"), float("-inf"), "abc", "",
    ],
    ids=repr,
)
def test_extract_windows_rejects_non_binary_gt(label_bundle, bad) -> None:
    with pytest.raises(ValueError, match="gt_is_alert"):
        label_bundle.extract_windows(_labeled_pair([1, bad]), fill_empty=False)


@pytest.mark.parametrize("dtype", ["Int64", "UInt64", "Float64", "category"])
def test_extract_windows_rejects_invalid_extension_gt(label_bundle, dtype) -> None:
    with pytest.raises(ValueError, match="gt_is_alert"):
        label_bundle.extract_windows(_labeled_pair(pd.array([pd.NA, 2], dtype=dtype)), fill_empty=False)


@pytest.mark.parametrize("dtype", ["datetime64[ns]", "timedelta64[ns]", "complex128"])
@pytest.mark.parametrize("categorical", [False, True])
@pytest.mark.parametrize("empty", [False, True])
def test_extract_windows_rejects_disallowed_gt_dtype(label_bundle, dtype, categorical, empty) -> None:
    flags = np.array([0, 1], dtype=dtype)
    lines = _labeled_pair(pd.Categorical(flags) if categorical else flags)
    if empty:
        lines = lines.iloc[:0]
    with pytest.raises(ValueError, match="gt_is_alert"):
        label_bundle.extract_windows(lines, fill_empty=False)


def test_fit_from_clean_train_rejects_dirty_or_empty_data() -> None:
    empty_df = _make_clean_train_lines(n_windows=1).iloc[:0]
    with pytest.raises(ValueError, match="rỗng"):
        BGLModelBundle.fit_from_clean_train(empty_df)

    with pytest.raises(KeyError, match="message"):
        BGLModelBundle.fit_from_clean_train(_make_clean_train_lines(n_windows=5).drop(columns=["message"]))

    dirty_gt = _make_clean_train_lines(n_windows=8)
    dirty_gt.loc[3, "gt_is_alert"] = 1
    with pytest.raises(ValueError, match="gt_is_alert"):
        BGLModelBundle.fit_from_clean_train(dirty_gt, min_train_rows=5)

    dirty_na = _make_clean_train_lines(n_windows=8)
    dirty_na["gt_is_alert"] = pd.Series([0] * len(dirty_na), dtype="Int64")
    dirty_na.loc[2, "gt_is_alert"] = pd.NA
    with pytest.raises(ValueError, match="gt_is_alert"):
        BGLModelBundle.fit_from_clean_train(dirty_na, min_train_rows=5)

    dirty_y = _make_clean_train_lines(n_windows=8).drop(columns=["gt_is_alert"])
    dirty_y["y"] = 0
    dirty_y.loc[0, "y"] = 1
    with pytest.raises(ValueError, match="y"):
        BGLModelBundle.fit_from_clean_train(dirty_y, min_train_rows=5)


def test_bundle_save_load_roundtrip_and_oov_immutability(tmp_path) -> None:
    train_df = _make_clean_train_lines(n_windows=15, lines_per_win=3)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)
    fp_before = bundle.extractor.fingerprint()

    bundle_dir = tmp_path / "models" / "bgl"
    saved = bundle.save(bundle_dir)
    for key in ("bundle_manifest", "drain3_config", "drain3_state", "zscore", "model", "manifest", "current"):
        assert os.path.isfile(saved[key])

    loaded = BGLModelBundle.load(bundle_dir)
    assert loaded.extractor.inference_only is True
    assert loaded.extractor.fingerprint() == fp_before
    assert loaded.components == bundle.components
    assert loaded.train_counts == bundle.train_counts
    assert loaded.zscore_detector.median_ == pytest.approx(bundle.zscore_detector.median_)
    assert loaded.zscore_detector.mad_ == pytest.approx(bundle.zscore_detector.mad_)
    assert loaded.zscore_detector.threshold == pytest.approx(bundle.zscore_detector.threshold)
    assert loaded.if_model.threshold_ == pytest.approx(bundle.if_model.threshold_)
    assert loaded.if_model.features == bundle.if_model.features
    assert loaded.if_model.train_stats_ == bundle.if_model.train_stats_

    with pytest.raises(RuntimeError, match="inference_only"):
        loaded.extractor.learn("unseen diagnostic line should not mutate tree")

    test_df = pd.DataFrame(
        [
            {
                "ts_epoch": BASE_EPOCH + 100 * 300,
                "node": "R99-M0-N0",
                "component": "KERNEL",
                "severity_raw": "INFO",
                "message": "normal heartbeat ok node 1 seq 99",
            },
            {
                "ts_epoch": BASE_EPOCH + 100 * 300 + 30,
                "node": "R99-M0-N1",
                "component": "UNSEEN_COMP",
                "severity_raw": "FATAL",
                "message": "completely unprecedented quantum memory parity fault at slot 7",
            },
        ]
    )
    win_a = bundle.extract_windows(test_df)
    win_b = loaded.extract_windows(test_df)
    pd.testing.assert_frame_equal(win_a, win_b)

    assert len(win_b) == 1
    assert int(win_b.loc[0, "f_n_new_tpl_lines"]) >= 1
    assert loaded.extractor.fingerprint() == fp_before

    y1, s1 = bundle.if_model.predict(win_a)
    y2, s2 = loaded.if_model.predict(win_b)
    np.testing.assert_array_equal(y1, y2)
    np.testing.assert_allclose(s1, s2)


def test_bundle_empty_windows_missing_columns_and_cwd_resolution(tmp_path, monkeypatch) -> None:
    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)
    monkeypatch.chdir(tmp_path)

    bundle = BGLModelBundle.fit_from_clean_train(
        train_df,
        drain3_config="config/drain3.ini",
        detection_config="config/detection.yaml",
        experiment_config="config/experiment.yaml",
        min_train_rows=10,
    )

    empty_lines = train_df.iloc[:0][["ts_epoch", "node", "component", "severity_raw", "message"]].copy()
    empty_win = bundle.extract_windows(empty_lines)
    assert empty_win.empty
    assert empty_win["ts_epoch"].dtype == np.dtype("int64")
    assert {"ts_epoch", "f_n_logs", "f_n_new_tpl_lines", "f_n_rare_tpl_lines"}.issubset(empty_win.columns)

    # Cột ts_epoch rỗng dạng datetime64 / object không được gây TypeError khi chia cửa sổ
    empty_dt = pd.DataFrame(
        {
            "ts_epoch": pd.Series([], dtype="datetime64[ns, UTC]"),
            "node": pd.Series([], dtype="object"),
            "component": pd.Series([], dtype="object"),
            "severity_raw": pd.Series([], dtype="object"),
            "message": pd.Series([], dtype="object"),
        }
    )
    empty_dt_snap = empty_dt.copy()
    dt_win = bundle.extract_windows(empty_dt)
    assert dt_win.empty
    assert dt_win["ts_epoch"].dtype == np.dtype("int64")
    pd.testing.assert_frame_equal(empty_dt, empty_dt_snap)

    with pytest.raises(KeyError):
        bundle.extract_windows(empty_lines.drop(columns=["message"]))

    bundle_dir = tmp_path / "broken_bundle"
    saved_broken = bundle.save(bundle_dir)
    os.remove(saved_broken["drain3_state"])
    with pytest.raises(FileNotFoundError, match="drain3_state.bin"):
        BGLModelBundle.load(bundle_dir)


def test_zscore_rejects_label_columns_and_save_is_cwd_safe(tmp_path, monkeypatch) -> None:
    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)

    # 1. fit_from_clean_train phải chặn zscore.feature_col là nhãn (gt_alert_lines / y)
    base_det_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "detection.yaml")
    with open(base_det_path, "r", encoding="utf-8") as f:
        det_cfg = yaml.safe_load(f)
    for bad_col in ("gt_alert_lines", "y"):
        bad_cfg = dict(det_cfg)
        bad_cfg["zscore"] = dict(det_cfg["zscore"], feature_col=bad_col)
        bad_yaml = tmp_path / f"detection_{bad_col}.yaml"
        bad_yaml.write_text(yaml.safe_dump(bad_cfg), encoding="utf-8")
        with pytest.raises(ValueError, match=bad_col):
            BGLModelBundle.fit_from_clean_train(train_df, detection_config=bad_yaml, min_train_rows=10)

    # 2. Fit bằng đường dẫn tương đối từ repo root, sau đó đổi CWD rồi mới save()
    bundle = BGLModelBundle.fit_from_clean_train(
        train_df,
        drain3_config="config/drain3.ini",
        min_train_rows=10,
    )
    assert os.path.isabs(bundle.extractor.config_path)

    other_cwd = tmp_path / "other_cwd"
    other_cwd.mkdir()
    monkeypatch.chdir(other_cwd)

    saved_dir = tmp_path / "saved_bundle"
    saved_info = bundle.save(saved_dir)
    assert os.path.isfile(saved_info["bundle_manifest"])
    assert os.path.isfile(saved_info["drain3_config"])
    assert os.path.isfile(saved_info["current"])

    # 3. Nếu drain3.ini không đọc được lúc save() thì fail-fast trước khi ghi artifact IF
    bundle.extractor.config_path = str(tmp_path / "missing_drain3.ini")
    partial_dir = tmp_path / "should_stay_empty"
    with pytest.raises(FileNotFoundError):
        bundle.save(partial_dir)
    assert not partial_dir.exists()

    # 4. load() phải chặn zscore_baseline.json bị sửa trỏ sang cột nhãn
    zscore_path = saved_info["zscore"]
    orig_z_text = open(zscore_path, "r", encoding="utf-8").read()
    z_data = json.loads(orig_z_text)
    z_data["feature_col"] = "y"
    open(zscore_path, "w", encoding="utf-8").write(json.dumps(z_data))
    with pytest.raises(ValueError, match="y"):
        BGLModelBundle.load(saved_dir)
    open(zscore_path, "w", encoding="utf-8").write(orig_z_text)

    # 5. load() và __init__() phải chặn IsolationForestModel.empty_col trỏ sang cột nhãn
    if_manifest_path = saved_info["manifest"]
    orig_if_text = open(if_manifest_path, "r", encoding="utf-8").read()
    for bad_empty_col in ("y", "gt_alert_lines"):
        tampered = json.loads(orig_if_text)
        tampered["params"]["empty_col"] = bad_empty_col
        open(if_manifest_path, "w", encoding="utf-8").write(json.dumps(tampered))
        with pytest.raises(ValueError, match=bad_empty_col):
            BGLModelBundle.load(saved_dir)
    open(if_manifest_path, "w", encoding="utf-8").write(orig_if_text)

    reloaded = BGLModelBundle.load(saved_dir)
    reloaded.if_model.empty_col = "y"
    with pytest.raises(ValueError, match="y"):
        BGLModelBundle(
            extractor=reloaded.extractor,
            zscore_detector=reloaded.zscore_detector,
            if_model=reloaded.if_model,
            components=reloaded.components,
            train_counts=reloaded.train_counts,
            win_sec=reloaded.win_sec,
            rare_max=reloaded.rare_max,
            versions=reloaded.versions,
            source=reloaded.source,
        )

    # 6. load() bằng đường dẫn tương đối -> đổi CWD -> save() sang nơi khác vẫn hợp lệ
    monkeypatch.chdir(tmp_path)
    rel_loaded = BGLModelBundle.load("saved_bundle")
    assert os.path.isabs(rel_loaded.extractor.config_path)
    monkeypatch.chdir(other_cwd)
    resaved_dir = tmp_path / "resaved_bundle"
    resaved_info = rel_loaded.save(resaved_dir)
    assert os.path.isfile(resaved_info["drain3_config"])
    assert os.path.isfile(resaved_info["bundle_manifest"])
    assert os.path.isfile(resaved_info["current"])

    # 7. extract_windows() an toàn với cột Categorical chứa NaN/None (giá trị thay thế không nằm trong categories)
    cat_lines = pd.DataFrame(
        {
            "ts_epoch": [BASE_EPOCH + 100 * 300, BASE_EPOCH + 100 * 300 + 10],
            "node": pd.Categorical(["R02-M1-N0", None]),
            "component": pd.Categorical(["KERNEL", None]),
            "severity_raw": pd.Categorical(["INFO", None]),
            "message": pd.Categorical(["normal heartbeat ok node 0 seq 1", None]),
            "gt_alert_type": pd.Categorical(["ALERT_X", None]),
        }
    )
    cat_win = rel_loaded.extract_windows(cat_lines, fill_empty=False)
    assert len(cat_win) == 1
    assert int(cat_win.loc[0, "f_n_logs"]) == 2


def test_epoch_bounds_and_oom_guard_on_train_and_inference() -> None:
    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)

    def _single_line_df(ts_values) -> pd.DataFrame:
        n = len(ts_values)
        return pd.DataFrame(
            {
                "ts_epoch": ts_values,
                "node": ["R02-M1-N0"] * n,
                "component": ["KERNEL"] * n,
                "severity_raw": ["INFO"] * n,
                "message": ["normal heartbeat ok node 0 seq 1"] * n,
            }
        )

    bad_inference_cases = [
        [1e20],
        [-1],
        [BASE_EPOCH, 2**62],
        pd.Series(["32503680000.000001"], dtype="object"),
        pd.Series([Decimal("32503680000.000001")], dtype="object"),
        pd.Series(["1969-12-31T23:59:59Z"], dtype="object"),
        pd.Series(["3001-01-01T00:00:00Z"], dtype="object"),
        [0, MAX_VALID_TS_EPOCH],
        # C1: không trộn số / chuỗi số với datetime trong cùng cột
        pd.Series(["20051109200000", pd.Timestamp("2005-11-09 20:00:10+00:00")], dtype="object"),
        pd.Series([pd.Timestamp("2005-11-09 20:00:10+00:00"), "20051109200000"], dtype="object"),
        pd.Series([BASE_EPOCH, pd.Timestamp("2005-11-09 20:00:10+00:00")], dtype="object"),
        # R1: từ chối chuỗi thời gian tương đối hoặc thiếu ngày/giờ
        pd.Series(["now"], dtype="object"),
        pd.Series(["today"], dtype="object"),
        pd.Series(["yesterday"], dtype="object"),
        pd.Series(["14:35:12"], dtype="object"),
        pd.Series(["2005-11-09"], dtype="object"),
        pd.Series(["2005-02-30T00:00:00Z"], dtype="object"),
        # R1 (vòng 6): từ chối UTC offset không hợp lệ (Python 3.11 tự chuẩn hóa +00:60 -> +01:00)
        pd.Series(["2005-11-09T20:00:00+00:60"], dtype="object"),
        pd.Series(["2005-11-09T20:00:00-00:60"], dtype="object"),
        pd.Series(["2005-11-09T20:00:00+24:00"], dtype="object"),
    ]
    for ts_vals in bad_inference_cases:
        with pytest.raises(ValueError, match="ts_epoch|cửa sổ"):
            bundle.extract_windows(_single_line_df(ts_vals), fill_empty=True)

    # Đầu vào fit_from_clean_train cũng phải bị chặn sớm trước build_windows()
    for bad_ts in ([1e20], [-1], [BASE_EPOCH, 2**62]):
        bad_train = train_df.copy()
        if any(isinstance(v, float) for v in bad_ts):
            bad_train["ts_epoch"] = bad_train["ts_epoch"].astype("float64")
        if len(bad_ts) == 1:
            bad_train.loc[0, "ts_epoch"] = bad_ts[0]
        else:
            bad_train.loc[0, "ts_epoch"] = bad_ts[0]
            bad_train.loc[1, "ts_epoch"] = bad_ts[1]
        with pytest.raises(ValueError, match="ts_epoch|cửa sổ"):
            BGLModelBundle.fit_from_clean_train(bad_train, min_train_rows=10)

    mixed_train = train_df.copy()
    mixed_train["ts_epoch"] = mixed_train["ts_epoch"].astype("object")
    mixed_train.loc[0, "ts_epoch"] = "20051109200000"
    mixed_train.loc[1, "ts_epoch"] = pd.Timestamp("2005-11-09 20:00:10+00:00")
    with pytest.raises(ValueError, match="ts_epoch"):
        BGLModelBundle.fit_from_clean_train(mixed_train, min_train_rows=10)

    for bad_offset in (
        "2005-11-09T20:00:00+00:60",
        "2005-11-09T20:00:00-00:60",
        "2005-11-09T20:00:00+24:00",
    ):
        bad_offset_train = train_df.copy()
        bad_offset_train["ts_epoch"] = bad_offset_train["ts_epoch"].astype("object")
        bad_offset_train.loc[0, "ts_epoch"] = bad_offset
        with pytest.raises(ValueError, match="ts_epoch"):
            BGLModelBundle.fit_from_clean_train(bad_offset_train, min_train_rows=10)

    # Đầu vào hợp lệ dạng float thập phân và chuỗi ISO-8601 tuyệt đối (có offset / nano) vẫn hoạt động
    frac_win = bundle.extract_windows(_single_line_df([BASE_EPOCH + 0.75]), fill_empty=False)
    assert len(frac_win) == 1
    assert int(frac_win.loc[0, "ts_epoch"]) == BASE_EPOCH

    for valid_iso in (
        "2005-11-09T20:00:00Z",
        "2005-11-09 20:00:00.123456789Z",
        "2005-11-10T03:00:00+07:00",
    ):
        iso_win = bundle.extract_windows(
            _single_line_df(pd.Series([valid_iso], dtype="object")),
            fill_empty=False,
        )
        assert len(iso_win) == 1
        assert int(iso_win.loc[0, "ts_epoch"]) == BASE_EPOCH


def test_save_is_atomic_on_mid_write_failure_preserving_existing_bundle(tmp_path, monkeypatch) -> None:
    train_v1 = _make_clean_train_lines(n_windows=12, lines_per_win=2)
    bundle_v1 = BGLModelBundle.fit_from_clean_train(train_v1, min_train_rows=10)
    target_dir = tmp_path / "models" / "bgl"
    saved_v1 = bundle_v1.save(target_dir)
    assert os.path.abspath(saved_v1["current"]) == os.path.abspath(target_dir / "CURRENT")
    v1_id = (target_dir / "CURRENT").read_text(encoding="utf-8").strip()
    versions_dir = target_dir / "versions"
    assert (versions_dir / v1_id).is_dir()

    fp_v1 = bundle_v1.extractor.fingerprint()
    probe = pd.DataFrame(
        [
            {
                "ts_epoch": BASE_EPOCH + 200 * 300,
                "node": "R02-M1-N0",
                "component": "KERNEL",
                "severity_raw": "INFO",
                "message": "normal heartbeat ok node 0 seq 1",
            }
        ]
    )
    win_v1 = bundle_v1.extract_windows(probe, fill_empty=False)
    y_v1, s_v1 = bundle_v1.if_model.predict(win_v1)

    train_v2 = _make_clean_train_lines(n_windows=18, lines_per_win=3)
    train_v2["message"] = "updated service telemetry event alpha " + train_v2["line_no"].astype(str)
    bundle_v2 = BGLModelBundle.fit_from_clean_train(train_v2, min_train_rows=10)
    fp_v2 = bundle_v2.extractor.fingerprint()
    assert fp_v2 != fp_v1

    # 1. Lỗi ở pha stage (miner.save_state) -> CURRENT giữ nguyên v1, không còn rác
    def _boom(*_args, **_kwargs) -> None:
        raise IOError("disk full")

    monkeypatch.setattr(bundle_v2.extractor.miner, "save_state", _boom)
    with pytest.raises(IOError, match="disk full"):
        bundle_v2.save(target_dir)
    monkeypatch.undo()

    assert (target_dir / "CURRENT").read_text(encoding="utf-8").strip() == v1_id
    assert os.listdir(versions_dir) == [v1_id]
    reloaded_v1 = BGLModelBundle.load(target_dir)
    assert reloaded_v1.extractor.fingerprint() == fp_v1
    assert reloaded_v1.if_model.threshold_ == pytest.approx(bundle_v1.if_model.threshold_)
    win_reloaded = reloaded_v1.extract_windows(probe, fill_empty=False)
    y_r, s_r = reloaded_v1.if_model.predict(win_reloaded)
    np.testing.assert_array_equal(y_r, y_v1)
    np.testing.assert_allclose(s_r, s_v1)

    # 2. Lỗi ở pha os.replace(tmp_ptr, CURRENT) -> CURRENT vẫn trỏ v1, dọn sạch tmp_ptr và version_dir lỗi
    real_replace = os.replace

    def _fail_ptr_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        if os.path.basename(os.fspath(dst)) == "CURRENT":
            raise PermissionError("pointer swap blocked")
        real_replace(src, dst)

    monkeypatch.setattr(os, "replace", _fail_ptr_replace)
    with pytest.raises(PermissionError, match="pointer swap blocked"):
        bundle_v2.save(target_dir)
    monkeypatch.undo()

    assert (target_dir / "CURRENT").read_text(encoding="utf-8").strip() == v1_id
    assert os.listdir(versions_dir) == [v1_id]
    assert not [n for n in os.listdir(target_dir) if n.startswith("CURRENT.") and n.endswith(".tmp")]
    assert BGLModelBundle.load(target_dir).extractor.fingerprint() == fp_v1

    # 3. C1: save() không xóa phiên bản cũ hay dữ liệu nằm trong v_*/.tmp_* của bên khác
    v_backup_dir = versions_dir / "v_backup"
    v_backup_dir.mkdir()
    backup_note = v_backup_dir / "notes.txt"
    backup_note.write_text("keep v_backup note", encoding="utf-8")
    tmp_other_dir = versions_dir / ".tmp_other"
    tmp_other_dir.mkdir()
    tmp_note = tmp_other_dir / "notes.txt"
    tmp_note.write_text("keep tmp_other note", encoding="utf-8")
    assert BGLModelBundle.load(target_dir).extractor.fingerprint() == fp_v1

    saved_v2 = bundle_v2.save(target_dir)
    v2_id = (target_dir / "CURRENT").read_text(encoding="utf-8").strip()
    assert v2_id != v1_id
    assert os.path.dirname(os.path.abspath(saved_v2["manifest"])) == os.path.abspath(versions_dir / v2_id)
    assert (versions_dir / v1_id).is_dir()
    assert backup_note.read_text(encoding="utf-8") == "keep v_backup note"
    assert tmp_note.read_text(encoding="utf-8") == "keep tmp_other note"
    assert BGLModelBundle.load(target_dir).extractor.fingerprint() == fp_v2

    # 3b. C2: ghi đồng thời 2 luồng và đọc liên tục không làm mất phiên bản đang hoạt động
    import threading

    errors: List[BaseException] = []
    stop_event = threading.Event()

    def _writer(b: BGLModelBundle) -> None:
        try:
            for _ in range(4):
                b.save(target_dir)
        except BaseException as exc:  # pragma: no cover
            errors.append(exc)

    def _reader() -> None:
        try:
            while not stop_event.is_set():
                fp = BGLModelBundle.load(target_dir).extractor.fingerprint()
                assert fp in (fp_v1, fp_v2)
        except BaseException as exc:  # pragma: no cover
            errors.append(exc)

    t_r = threading.Thread(target=_reader)
    t_w1 = threading.Thread(target=_writer, args=(bundle_v1,))
    t_w2 = threading.Thread(target=_writer, args=(bundle_v2,))
    t_r.start()
    t_w1.start()
    t_w2.start()
    t_w1.join()
    t_w2.join()
    stop_event.set()
    t_r.join()
    assert errors == []
    assert BGLModelBundle.load(target_dir).extractor.fingerprint() in (fp_v1, fp_v2)

    # 4. Self-overwrite liên tiếp sau khi load() phải thành công (cập nhật config_path sang version mới)
    self_loaded = BGLModelBundle.load(target_dir)
    expected_fp = self_loaded.extractor.fingerprint()
    assert expected_fp in (fp_v1, fp_v2)
    self_loaded.save(target_dir)
    self_loaded.save(target_dir)
    assert BGLModelBundle.load(target_dir).extractor.fingerprint() == expected_fp

    # 5. C2: Từ chối ghi đè nếu target_dir hoặc versions/ chứa dữ liệu ngoài phạm vi bundle
    notes_file = target_dir / "notes.txt"
    notes_file.write_text("keep me safe", encoding="utf-8")
    with pytest.raises(ValueError, match="notes.txt"):
        bundle_v1.save(target_dir)
    assert notes_file.read_text(encoding="utf-8") == "keep me safe"
    assert BGLModelBundle.load(target_dir).extractor.fingerprint() == expected_fp
    notes_file.unlink()

    extra_dir = target_dir / "extra"
    extra_dir.mkdir()
    (extra_dir / "data.txt").write_text("keep dir", encoding="utf-8")
    with pytest.raises(ValueError, match="extra"):
        bundle_v1.save(target_dir)
    assert (extra_dir / "data.txt").read_text(encoding="utf-8") == "keep dir"
    (extra_dir / "data.txt").unlink()
    extra_dir.rmdir()

    ver_notes = versions_dir / "notes.txt"
    ver_notes.write_text("keep me in versions", encoding="utf-8")
    with pytest.raises(ValueError, match="notes.txt"):
        bundle_v1.save(target_dir)
    assert ver_notes.read_text(encoding="utf-8") == "keep me in versions"
    ver_notes.unlink()

    # 6. Chặn path traversal trong CURRENT
    orig_ptr = (target_dir / "CURRENT").read_text(encoding="utf-8")
    (target_dir / "CURRENT").write_text("../outside\n", encoding="utf-8")
    with pytest.raises(ValueError, match="CURRENT"):
        BGLModelBundle.load(target_dir)
    (target_dir / "CURRENT").write_text(orig_ptr, encoding="utf-8")

    # 7. Tương thích ngược bundle phẳng 6 file cũ và nâng cấp lên layout CURRENT khi save()
    active_id = (target_dir / "CURRENT").read_text(encoding="utf-8").strip()
    legacy_dir = tmp_path / "legacy_flat"
    legacy_dir.mkdir()
    for name in (
        "bundle_manifest.json",
        "drain3.ini",
        "drain3_state.bin",
        "zscore_baseline.json",
        "isolation_forest.joblib",
        "manifest.json",
    ):
        src_file = versions_dir / active_id / name
        (legacy_dir / name).write_bytes(src_file.read_bytes())
    legacy_loaded = BGLModelBundle.load(legacy_dir)
    assert legacy_loaded.extractor.fingerprint() == expected_fp
    legacy_loaded.save(legacy_dir)
    assert (legacy_dir / "CURRENT").is_file()
    assert BGLModelBundle.load(legacy_dir).extractor.fingerprint() == expected_fp


def test_fail_fast_before_drain3_for_window_span_and_forbidden_if_features(monkeypatch) -> None:
    from src.templates.log_template_extractor import LogTemplateExtractor

    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)

    def _must_not_run(*_args, **_kwargs):
        raise AssertionError("Drain3 không được chạy khi dữ liệu đã vi phạm fail-fast")

    monkeypatch.setattr(LogTemplateExtractor, "fit_transform", _must_not_run)
    monkeypatch.setattr(bundle.extractor, "transform", _must_not_run)

    oom_df = train_df.copy()
    oom_df.loc[0, "ts_epoch"] = 0
    oom_df.loc[1, "ts_epoch"] = MAX_VALID_TS_EPOCH
    with pytest.raises(ValueError, match="cửa sổ"):
        bundle.extract_windows(oom_df, fill_empty=True)
    with pytest.raises(ValueError, match="cửa sổ"):
        BGLModelBundle.fit_from_clean_train(oom_df, min_train_rows=10)

    for bad_feats in (["f_n_logs", "GT_is_alert"], ["f_n_logs", " y "]):
        with pytest.raises(ValueError, match="nhãn/định danh"):
            BGLModelBundle.fit_from_clean_train(train_df, if_features=bad_feats, min_train_rows=10)


def test_save_collision_config_drift_and_toctou_safety(tmp_path, monkeypatch) -> None:
    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)
    base_drain_ini = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "drain3.ini")
    local_drain_ini = tmp_path / "drain3.ini"
    local_drain_ini.write_bytes(open(base_drain_ini, "rb").read())

    bundle = BGLModelBundle.fit_from_clean_train(
        train_df,
        drain3_config=local_drain_ini,
        min_train_rows=10,
    )
    target_dir = tmp_path / "models" / "bgl"
    bundle.save(target_dir)
    versions_dir = target_dir / "versions"

    # 1. C1: Nếu os.rename(staging_dir, candidate_version_dir) gặp FileExistsError, không được xóa thư mục sẵn có
    real_rename = os.rename
    existing_marker: dict[str, os.PathLike[str]] = {}

    def _collide_rename(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        if os.path.basename(os.fspath(dst)).startswith("v_"):
            os.makedirs(dst, exist_ok=True)
            marker = os.path.join(os.fspath(dst), "existing.txt")
            with open(marker, "w", encoding="utf-8") as f:
                f.write("owned by other writer")
            existing_marker["path"] = marker
            raise FileExistsError("version already exists")
        real_rename(src, dst)

    monkeypatch.setattr(os, "rename", _collide_rename)
    with pytest.raises(FileExistsError, match="version already exists"):
        bundle.save(target_dir)
    monkeypatch.undo()

    assert os.path.isfile(existing_marker["path"])
    assert open(existing_marker["path"], "r", encoding="utf-8").read() == "owned by other writer"
    assert not [n for n in os.listdir(versions_dir) if n.startswith(".tmp_")]

    # 2. R1: Giả lập TOCTOU mục tạm biến mất ngay sau os.listdir() -> không được báo ValueError giả
    real_listdir = os.listdir

    def _raced_listdir(path: str | os.PathLike[str]):
        entries = list(real_listdir(path))
        p = os.path.abspath(os.fspath(path))
        if p == os.path.abspath(target_dir):
            entries.append("CURRENT.raced.tmp")
        elif p == os.path.abspath(versions_dir):
            entries.append(".tmp_raced")
        return entries

    monkeypatch.setattr(os, "listdir", _raced_listdir)
    bundle.save(target_dir)
    monkeypatch.undo()

    # 3. C2: Sửa drain3.ini sau khi fit (vd compress_state False -> True) -> save() phải từ chối
    orig_ini_text = local_drain_ini.read_text(encoding="utf-8")
    if "compress_state = False" in orig_ini_text:
        mutated_ini = orig_ini_text.replace("compress_state = False", "compress_state = True", 1)
    else:
        mutated_ini = orig_ini_text + "\n# mutated after fit\n"
    local_drain_ini.write_text(mutated_ini, encoding="utf-8")
    drift_out_dir = tmp_path / "drifted_bundle"
    with pytest.raises(ValueError, match="Drain3"):
        bundle.save(drift_out_dir)
    assert not drift_out_dir.exists()


def test_same_instance_concurrent_save_and_strict_leakage_and_manifest_guards(tmp_path) -> None:
    import threading

    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)
    fp = bundle.extractor.fingerprint()

    # 1. C1 (R8) / Critical #2: 2 luồng lưu đồng thời trên cùng 1 instance BGLModelBundle
    dir_a = tmp_path / "same_inst_a"
    dir_b = tmp_path / "same_inst_b"
    errors: List[BaseException] = []

    def _save_loop(dest) -> None:
        try:
            for _ in range(4):
                bundle.save(dest)
        except BaseException as exc:  # pragma: no cover
            errors.append(exc)

    t1 = threading.Thread(target=_save_loop, args=(dir_a,))
    t2 = threading.Thread(target=_save_loop, args=(dir_b,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    assert errors == []
    assert BGLModelBundle.load(dir_a).extractor.fingerprint() == fp
    assert BGLModelBundle.load(dir_b).extractor.fingerprint() == fp

    # 2. C2 (R8) / Critical #4: chặn gt_alert_type / is_anomaly / gt_alert_lines / gt_alert_types / total_alerts_gt
    for bad_col, bad_val in (
        ("gt_alert_type", "KERNDTLB"),
        ("gt_alert_type", None),
        ("gt_alert_type", ""),
        ("is_anomaly", 1),
        ("gt_alert_lines", 1),
        ("gt_alert_types", "KERNDTLB"),
    ):
        dirty = train_df.drop(columns=["gt_is_alert"]).copy()
        if bad_col == "gt_alert_type":
            dirty["gt_alert_type"] = "-"
        dirty.loc[0, bad_col] = bad_val
        with pytest.raises(ValueError, match=bad_col):
            BGLModelBundle.fit_from_clean_train(dirty, min_train_rows=10)

    normal_train = train_df.copy()
    normal_train["gt_alert_type"] = "NORMAL"
    assert BGLModelBundle.fit_from_clean_train(normal_train, min_train_rows=10).extractor.inference_only is True

    with pytest.raises(ValueError, match="total_alerts_gt"):
        BGLModelBundle.fit_from_clean_train(train_df, if_features=["f_n_logs", "total_alerts_gt"], min_train_rows=10)

    base_det_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "detection.yaml")
    det_cfg = yaml.safe_load(open(base_det_path, "r", encoding="utf-8"))
    bad_z_cfg = dict(det_cfg, zscore=dict(det_cfg["zscore"], feature_col="total_alerts_gt"))
    bad_z_yaml = tmp_path / "det_total_alerts_gt.yaml"
    bad_z_yaml.write_text(yaml.safe_dump(bad_z_cfg), encoding="utf-8")
    with pytest.raises(ValueError, match="total_alerts_gt"):
        BGLModelBundle.fit_from_clean_train(train_df, detection_config=bad_z_yaml, min_train_rows=10)

    bad_bool_cfg = dict(det_cfg, alert_engine=dict(det_cfg["alert_engine"], window_duration_sec=True))
    bad_bool_yaml = tmp_path / "det_bool_win.yaml"
    bad_bool_yaml.write_text(yaml.safe_dump(bad_bool_cfg), encoding="utf-8")
    with pytest.raises(ValueError, match="window_duration_sec"):
        BGLModelBundle.fit_from_clean_train(train_df, detection_config=bad_bool_yaml, min_train_rows=10)

    # 3. Important #5/#6/#7: bool JSON, components="KERNEL", full_search_strategy sai, CURRENT là thư mục, cột trùng
    with pytest.raises(ValueError, match="components"):
        BGLModelBundle(
            extractor=bundle.extractor,
            zscore_detector=bundle.zscore_detector,
            if_model=bundle.if_model,
            components="KERNEL",
            train_counts=bundle.train_counts,
            win_sec=bundle.win_sec,
            rare_max=bundle.rare_max,
        )

    saved_info = bundle.save(tmp_path / "strict_bundle")
    zscore_path = saved_info["zscore"]
    orig_z = open(zscore_path, "r", encoding="utf-8").read()
    z_obj = json.loads(orig_z)
    z_obj["threshold"] = True
    open(zscore_path, "w", encoding="utf-8").write(json.dumps(z_obj))
    with pytest.raises(ValueError, match="threshold"):
        BGLModelBundle.load(tmp_path / "strict_bundle")
    open(zscore_path, "w", encoding="utf-8").write(orig_z)

    man_path = saved_info["bundle_manifest"]
    orig_m = open(man_path, "r", encoding="utf-8").read()
    m_obj = json.loads(orig_m)
    m_obj["full_search_strategy"] = "bogus"
    open(man_path, "w", encoding="utf-8").write(json.dumps(m_obj))
    with pytest.raises(ValueError, match="full_search_strategy"):
        BGLModelBundle.load(tmp_path / "strict_bundle")
    open(man_path, "w", encoding="utf-8").write(orig_m)

    cur_dir_bundle = tmp_path / "current_is_dir"
    (cur_dir_bundle / "CURRENT").mkdir(parents=True)
    with pytest.raises(ValueError, match="CURRENT"):
        BGLModelBundle.load(cur_dir_bundle)

    dup_df = pd.concat([train_df, train_df[["ts_epoch"]]], axis=1)
    with pytest.raises(ValueError, match="trùng lặp"):
        BGLModelBundle.fit_from_clean_train(dup_df, min_train_rows=10)
    with pytest.raises(ValueError, match="trùng lặp"):
        bundle.extract_windows(dup_df, fill_empty=False)


def test_load_rejects_boolean_if_manifest_threshold(tmp_path) -> None:
    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)
    bundle_dir = tmp_path / "if_bool_threshold"
    saved = bundle.save(bundle_dir)

    if_manifest_path = saved["manifest"]
    if_dir = os.path.dirname(if_manifest_path)
    for bad_threshold in (True, False, "0.5", None, float("nan"), float("inf"), float("-inf"), 10**400):
        with open(if_manifest_path, "r", encoding="utf-8") as f:
            man = json.load(f)
        man["threshold"] = bad_threshold
        with open(if_manifest_path, "w", encoding="utf-8") as f:
            json.dump(man, f)

        with pytest.raises(ValueError, match="threshold"):
            IsolationForestModel.load(if_dir)
        with pytest.raises(ValueError, match="threshold"):
            BGLModelBundle.load(bundle_dir)

    with open(if_manifest_path, "r", encoding="utf-8") as f:
        man = json.load(f)
    man["threshold"] = 1
    with open(if_manifest_path, "w", encoding="utf-8") as f:
        json.dump(man, f)
    loaded_if = IsolationForestModel.load(if_dir)
    loaded_bundle = BGLModelBundle.load(bundle_dir)
    assert type(loaded_if.threshold_) is float and loaded_if.threshold_ == 1.0
    assert type(loaded_bundle.if_model.threshold_) is float and loaded_bundle.if_model.threshold_ == 1.0


def test_clean_train_exact_labels_if_yaml_bool_source_and_manifest_fields(tmp_path) -> None:
    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)

    # C1: total_alerts_gt và label != 0 phải bị từ chối
    for col in ("total_alerts_gt", "label"):
        dirty = train_df.drop(columns=["gt_is_alert"]).copy()
        dirty[col] = 0
        dirty.loc[0, col] = 1
        with pytest.raises(ValueError, match=col):
            BGLModelBundle.fit_from_clean_train(dirty, min_train_rows=10)

    # F3: "1e-400" và Decimal("1e-400") không được underflow về 0
    for tiny in ("1e-400", Decimal("1e-400")):
        dirty = train_df.drop(columns=["gt_is_alert"]).copy()
        dirty["y"] = pd.Series([0] * len(dirty), dtype="object")
        dirty.loc[1, "y"] = tiny
        with pytest.raises(ValueError, match="y"):
            BGLModelBundle.fit_from_clean_train(dirty, min_train_rows=10)

    clean_mixed = train_df.drop(columns=["gt_is_alert"]).copy()
    clean_mixed["y"] = pd.Series(["0"] * len(clean_mixed), dtype="object")
    clean_mixed.loc[0, "y"] = Decimal("0")
    clean_mixed["is_anomaly"] = False
    bundle = BGLModelBundle.fit_from_clean_train(clean_mixed, min_train_rows=10)

    # F2: YAML bool cho n_estimators / random_state và min_train_rows=True phải bị từ chối
    base_det_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "detection.yaml")
    det_cfg = yaml.safe_load(open(base_det_path, "r", encoding="utf-8"))
    for key, bad_val in (("n_estimators", True), ("random_state", False)):
        bad_cfg = dict(det_cfg, isolation_forest=dict(det_cfg["isolation_forest"], **{key: bad_val}))
        bad_yaml = tmp_path / f"det_if_bool_{key}.yaml"
        bad_yaml.write_text(yaml.safe_dump(bad_cfg), encoding="utf-8")
        with pytest.raises(ValueError, match=key):
            BGLModelBundle.fit_from_clean_train(train_df, detection_config=bad_yaml, min_train_rows=10)
        with pytest.raises(ValueError, match=key):
            IsolationForestModel.from_config(features=["f_n_logs"], detection_config=str(bad_yaml))
    with pytest.raises(ValueError, match="min_train_rows"):
        BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=True)

    # F4: source sai kiểu/rỗng bị chặn ngay ở fit, __init__ và load
    for bad_src in (123, "", "   ", None):
        with pytest.raises(ValueError, match="source"):
            BGLModelBundle.fit_from_clean_train(train_df, source=bad_src, min_train_rows=10)
        with pytest.raises(ValueError, match="source"):
            BGLModelBundle(
                extractor=bundle.extractor,
                zscore_detector=bundle.zscore_detector,
                if_model=bundle.if_model,
                components=bundle.components,
                train_counts=bundle.train_counts,
                win_sec=bundle.win_sec,
                rare_max=bundle.rare_max,
                source=bad_src,
            )

    # R1: bundle_manifest.json có window_sec, train_range_epoch, n_train_lines, n_train_windows
    bundle_dir = tmp_path / "manifest_v1"
    saved = bundle.save(bundle_dir)
    man_path = saved["bundle_manifest"]
    man = json.loads(open(man_path, "r", encoding="utf-8").read())
    assert man["window_sec"] == 300
    assert "win_sec" not in man
    assert man["train_range_epoch"] == [int(train_df["ts_epoch"].min()), int(train_df["ts_epoch"].max())]
    assert man["n_train_lines"] == len(train_df)
    assert man["n_train_windows"] == 12

    loaded = BGLModelBundle.load(bundle_dir)
    assert loaded.window_sec == 300
    assert loaded.train_range_epoch == (int(train_df["ts_epoch"].min()), int(train_df["ts_epoch"].max()))
    assert loaded.n_train_lines == len(train_df)
    assert loaded.n_train_windows == 12

    # F4 trên JSON manifest
    orig_man_text = open(man_path, "r", encoding="utf-8").read()
    for bad_src in (123, None, ""):
        tampered = json.loads(orig_man_text)
        tampered["source"] = bad_src
        open(man_path, "w", encoding="utf-8").write(json.dumps(tampered))
        with pytest.raises(ValueError, match="source"):
            BGLModelBundle.load(bundle_dir)

    # R1 tương thích ngược win_sec cũ và chặn xung đột window_sec != win_sec
    legacy = json.loads(orig_man_text)
    legacy["win_sec"] = legacy.pop("window_sec")
    open(man_path, "w", encoding="utf-8").write(json.dumps(legacy))
    assert BGLModelBundle.load(bundle_dir).window_sec == 300

    conflict = json.loads(orig_man_text)
    conflict["win_sec"] = 60
    open(man_path, "w", encoding="utf-8").write(json.dumps(conflict))
    with pytest.raises(ValueError, match="window_sec"):
        BGLModelBundle.load(bundle_dir)
    open(man_path, "w", encoding="utf-8").write(orig_man_text)

    # OverflowError trên số nguyên quá lớn trong zscore_baseline.json phải thành ValueError
    z_path = saved["zscore"]
    orig_z_text = open(z_path, "r", encoding="utf-8").read()
    z_big = json.loads(orig_z_text)
    z_big["threshold"] = 10**400
    open(z_path, "w", encoding="utf-8").write(json.dumps(z_big))
    with pytest.raises(ValueError, match="threshold"):
        BGLModelBundle.load(bundle_dir)


def test_categorical_bool_clean_train_timedelta_and_invalid_if_yaml(tmp_path) -> None:
    train_df = _make_clean_train_lines(n_windows=12, lines_per_win=2)

    # C1: nhãn boolean dạng Categorical (toàn False / có True / có pd.NA)
    clean_cat = train_df.copy()
    clean_cat["gt_is_alert"] = pd.Categorical([False] * len(clean_cat))
    bundle = BGLModelBundle.fit_from_clean_train(clean_cat, min_train_rows=10)

    dirty_cat_true = train_df.copy()
    vals_true = [False] * len(dirty_cat_true)
    vals_true[0] = True
    dirty_cat_true["gt_is_alert"] = pd.Categorical(vals_true)
    with pytest.raises(ValueError, match="gt_is_alert"):
        BGLModelBundle.fit_from_clean_train(dirty_cat_true, min_train_rows=10)

    dirty_cat_na = train_df.copy()
    vals_na: List[object] = [False] * len(dirty_cat_na)
    vals_na[0] = None
    dirty_cat_na["gt_is_alert"] = pd.Categorical(vals_na)
    with pytest.raises(ValueError, match="gt_is_alert"):
        BGLModelBundle.fit_from_clean_train(dirty_cat_na, min_train_rows=10)

    # R1: np.timedelta64 phải bị từ chối ở cả IsolationForestModel và BGLModelBundle
    for td in (np.timedelta64(1, "ns"), np.timedelta64(1, "D")):
        for kwargs, match in (
            ({"n_estimators": td}, "n_estimators"),
            ({"random_state": td}, "random_state"),
            ({"min_train_rows": td}, "min_train_rows"),
            ({"contamination": td}, "contamination"),
            ({"score_quantile": td}, "score_quantile"),
        ):
            with pytest.raises(ValueError, match=match):
                IsolationForestModel(["f_n_logs"], **kwargs)
        with pytest.raises(ValueError, match="min_train_rows"):
            BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=td)
        with pytest.raises(ValueError, match="win_sec"):
            BGLModelBundle(
                extractor=bundle.extractor,
                zscore_detector=bundle.zscore_detector,
                if_model=bundle.if_model,
                components=bundle.components,
                train_counts=bundle.train_counts,
                win_sec=td,
                rare_max=bundle.rare_max,
            )

    # R2: isolation_forest: false / [] không được âm thầm rơi về cấu hình mặc định
    base_det_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "detection.yaml")
    det_cfg = yaml.safe_load(open(base_det_path, "r", encoding="utf-8"))
    for idx, bad_section in enumerate((False, [])):
        bad_cfg = dict(det_cfg, isolation_forest=bad_section)
        bad_yaml = tmp_path / f"det_bad_if_{idx}.yaml"
        bad_yaml.write_text(yaml.safe_dump(bad_cfg), encoding="utf-8")
        with pytest.raises(ValueError, match="isolation_forest"):
            BGLModelBundle.fit_from_clean_train(train_df, detection_config=bad_yaml, min_train_rows=10)
        with pytest.raises(ValueError, match="isolation_forest"):
            IsolationForestModel.from_config(features=["f_n_logs"], detection_config=str(bad_yaml))

    # R1: extract_windows phải xử lý an toàn cột gt_is_alert kiểu nullable boolean có pd.NA
    infer_df = train_df.iloc[:2].copy()
    infer_df["gt_is_alert"] = pd.array([True, pd.NA], dtype="boolean")
    infer_win = bundle.extract_windows(infer_df, fill_empty=False)
    assert int(infer_win.loc[0, "gt_alert_lines"]) == 1

    # C1 mới: thiếu gt_is_alert nhưng có gt_alert_type="KERNDTLB" phải suy ra cờ alert thay vì y=0
    type_only_df = train_df.iloc[:2].drop(columns=["gt_is_alert"]).copy()
    type_only_df["gt_alert_type"] = ["KERNDTLB", "-"]
    type_only_win = bundle.extract_windows(type_only_df, fill_empty=False)
    assert int(type_only_win.loc[0, "y"]) == 1
    assert int(type_only_win.loc[0, "gt_alert_lines"]) == 1
    assert type_only_win.loc[0, "gt_alert_types"] == "KERNDTLB"
