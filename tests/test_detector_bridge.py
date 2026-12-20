"""Unit tests cho DetectorAlertPipeline (Task 3 — K11–K13 integration)."""

from __future__ import annotations

from decimal import Decimal
import random
from typing import List

import pandas as pd
import pytest

from src.alert.alert_factory import AlertFactory, validate_alert
from src.alert.dedup import AlertDeduplicator
from src.alert.evidence import validate_evidence
from src.pipeline.detector_bridge import DetectorAlertPipeline, classify_if_alert_type
from src.pipeline.model_bundle import BGLModelBundle

BASE_EPOCH = 1131566400


def _make_clean_train_df(n_windows: int = 80) -> pd.DataFrame:
    rng = random.Random(42)
    rows: List[dict] = []
    line_no = 1
    for w in range(n_windows):
        ts = BASE_EPOCH + w * 300
        # Tạo phân phối train có độ biến thiên tự nhiên trên nhiều cột Bộ A và mẫu Drain3
        n_main = rng.randint(4, 9) if w % 5 else rng.randint(2, 12)
        n_sec = rng.randint(3, 6) if w % 4 else rng.randint(1, 8)
        for j in range(n_main):
            rows.append(
                {
                    "line_no": line_no,
                    "ts_epoch": ts + j,
                    "node": f"R0{rng.randint(0, 4)}-M1-N{rng.randint(0, 5)}",
                    "component": rng.choice(["KERNEL", "APP", "MMCS"]),
                    "severity_raw": "INFO",
                    "message": "scheduled periodic health check passed code 0",
                    "gt_alert_type": "-",
                    "gt_is_alert": 0,
                }
            )
            line_no += 1
        for j in range(n_sec):
            rows.append(
                {
                    "line_no": line_no,
                    "ts_epoch": ts + 50 + j,
                    "node": "R00-M1-N0",
                    "component": "APP",
                    "severity_raw": "INFO",
                    "message": "secondary background sync complete 0",
                    "gt_alert_type": "-",
                    "gt_is_alert": 0,
                }
            )
            line_no += 1
        if w == 0:
            rows.append(
                {
                    "line_no": line_no,
                    "ts_epoch": ts + 100,
                    "node": "R00-M1-N0",
                    "component": "APP",
                    "severity_raw": "INFO",
                    "message": "rare calibration sequence initialization complete alpha",
                    "gt_alert_type": "-",
                    "gt_is_alert": 0,
                }
            )
            line_no += 1
    return pd.DataFrame(rows)


def _append_burst(rows: List[dict], ts: int, n: int, *, sev: str, comp: str, msg_prefix: str) -> None:
    for i in range(n):
        rows.append(
            {
                "ts_epoch": ts + (i % 60),
                "node": f"R99-N{i % 20}",
                "component": comp,
                "severity_raw": sev,
                "message": f"{msg_prefix} item {i}",
            }
        )


@pytest.fixture
def adjacent_fatal_windows():
    bundle = BGLModelBundle.fit_from_clean_train(_make_clean_train_df(20), min_train_rows=10)
    rows: List[dict] = []
    for ts in (BASE_EPOCH, BASE_EPOCH + 300):
        _append_burst(rows, ts, 4, sev="FATAL", comp="KERNEL", msg_prefix="kernel failure")
    return bundle, bundle.extract_windows(pd.DataFrame(rows), fill_empty=False)


@pytest.mark.parametrize("schema", ["Evidence Schema", "Alert Schema"])
def test_detect_rejects_invalid_second_raw_alert_before_merge(adjacent_fatal_windows, schema) -> None:
    class CorruptingFactory(AlertFactory):
        def from_detector_predictions(self, *args, **kwargs):
            alerts = super().from_detector_predictions(*args, **kwargs)
            if kwargs["detector"] == "Rule_FATAL":
                assert [a.ts_epoch for a in alerts] == [BASE_EPOCH, BASE_EPOCH + 300]
                if schema == "Evidence Schema":
                    alerts[1].evidence["features"]["gt_is_alert"] = 1
                else:
                    alerts[1].title = ""
            return alerts

    bundle, windows = adjacent_fatal_windows
    pipeline = DetectorAlertPipeline(bundle, factory=CorruptingFactory())
    with pytest.raises(ValueError, match=rf"\(raw\).*{schema}"):
        pipeline.detect(windows)


def test_detect_rejects_corruption_after_merge(adjacent_fatal_windows) -> None:
    class CorruptingDeduplicator(AlertDeduplicator):
        def deduplicate(self, alerts, **kwargs):
            merged = super().deduplicate(alerts, **kwargs)
            (fatal,) = [a for a in merged if a.detector == "Rule_FATAL"]
            assert fatal.evidence["deduplication"]["occurrence_count"] == 2
            fatal.title = ""
            return merged

    bundle, windows = adjacent_fatal_windows
    pipeline = DetectorAlertPipeline(bundle, deduplicator=CorruptingDeduplicator())
    with pytest.raises(ValueError, match=r"\(deduped\).*Alert Schema"):
        pipeline.detect(windows)


def test_classify_if_alert_type_cases() -> None:
    assert classify_if_alert_type({"top_features": [{"name": "f_tpl_12"}]}) == "IF_TEMPLATE_DRIFT"
    assert classify_if_alert_type({"top_features": [{"name": "f_n_new_tpl_lines"}]}) == "IF_TEMPLATE_DRIFT"
    assert classify_if_alert_type({"top_features": [{"name": "f_n_rare_tpl_lines"}]}) == "IF_TEMPLATE_DRIFT"
    assert (
        classify_if_alert_type(
            {"top_features": [], "constant_break_features": [{"name": "f_n_new_tpl_lines", "z": 0.0}]}
        )
        == "IF_TEMPLATE_DRIFT"
    )
    assert (
        classify_if_alert_type(
            {
                "top_features": [{"name": "f_n_logs", "z": 5.0}],
                "constant_break_features": [
                    {"name": "f_n_new_tpl_lines", "value": 100.0, "z": 0.0, "is_constant_break": True}
                ],
            }
        )
        == "IF_MULTIVARIATE"
    )
    assert (
        classify_if_alert_type(
            {
                "top_features": [{"name": "f_n_logs", "z": 5.0}],
                "constant_break_features": [
                    {"name": "f_sev_FATAL", "value": 10.0, "z": 0.0, "is_constant_break": True}
                ],
            }
        )
        == "IF_MULTIVARIATE"
    )
    assert classify_if_alert_type({"top_features": [{"name": "f_n_logs"}]}) == "IF_MULTIVARIATE"
    assert classify_if_alert_type({"top_features": [{"name": "f_sev_ERROR"}]}) == "IF_MULTIVARIATE"
    assert classify_if_alert_type({}) == "IF_MULTIVARIATE"


def test_all_five_detectors_fire_and_validate_contracts() -> None:
    train_df = _make_clean_train_df(n_windows=80)
    bundle = BGLModelBundle.fit_from_clean_train(train_df)
    pipeline = DetectorAlertPipeline(bundle)

    # Dùng các cửa sổ tách rời (> 15 phút) để kiểm tra cả 5 detector và playbook ánh xạ chuẩn
    t0 = BASE_EPOCH + 150 * 300
    rows: List[dict] = []
    # W1: FATAL + burst volume -> kích Rule_FATAL, Baseline_ZScore, Isolation_Forest
    _append_burst(rows, t0, 40, sev="FATAL", comp="KERNEL", msg_prefix="scheduled periodic health check passed code")
    # W2: Template mới lạ hoàn toàn -> kích Rule_NewTemplate
    _append_burst(rows, t0 + 10 * 300, 3, sev="INFO", comp="APP", msg_prefix="unseen optical transceiver sync mismatch")
    # W3: Bùng phát template hiếm (>= 10 dòng, cùng độ dài/cấu trúc token với mẫu hiếm trong train) -> kích Rule_RareTemplate
    for i in range(12):
        rows.append(
            {
                "ts_epoch": t0 + 20 * 300 + i,
                "node": f"R99-N{i % 4}",
                "component": "APP",
                "severity_raw": "INFO",
                "message": "rare calibration sequence initialization complete alpha",
            }
        )

    test_windows = bundle.extract_windows(pd.DataFrame(rows), fill_empty=False)
    result = pipeline.detect(test_windows)

    for det_name in ("Rule_FATAL", "Rule_NewTemplate", "Rule_RareTemplate", "Baseline_ZScore", "Isolation_Forest"):
        assert result.counts_by_detector[det_name] >= 1

    pb_map = {a.alert_type: a.playbook_id for a in result.deduped_alerts}
    assert pb_map["RULE_FATAL_LOG"] == "PB-001"
    assert pb_map["ZSCORE_LOG_VOLUME"] == "PB-002"
    assert pb_map["NEW_TEMPLATE"] == "PB-003"
    assert pb_map["RARE_TEMPLATE_BURST"] == "PB-003"

    # W1 có FATAL + Isolation_Forest trên cùng ts_epoch -> phải leo thang CRITICAL (K6/K7)
    w1_alerts = [a for a in result.deduped_alerts if a.ts_epoch == t0]
    assert any(a.detector == "Isolation_Forest" for a in w1_alerts)
    for alert in w1_alerts:
        assert alert.severity == "CRITICAL"
        assert alert.severity_score == 4
        assert "corroborating_detectors" in alert.evidence["context"]

    for alert in result.deduped_alerts:
        ok_a, err_a = validate_alert(alert)
        ok_e, err_e = validate_evidence(alert.evidence)
        assert ok_a, err_a
        assert ok_e, err_e
        assert "y" not in alert.evidence["features"]
        assert not any(k.startswith("gt_") for k in alert.evidence["features"])


def test_end_to_end_if_template_drift_classification() -> None:
    train_df = _make_clean_train_df(n_windows=120)
    bundle = BGLModelBundle.fit_from_clean_train(
        train_df,
        if_features=["f_n_logs", "f_tpl_1", "f_tpl_2", "f_sev_INFO"],
    )
    pipeline = DetectorAlertPipeline(bundle)

    t0 = BASE_EPOCH + 210 * 300
    rows: List[dict] = [
        {
            "ts_epoch": t0 + (i % 50),
            "node": f"R99-N{i % 3}",
            "component": "APP",
            "severity_raw": "INFO",
            "message": "secondary background sync complete 0",
        }
        for i in range(60)
    ]
    rows.append(
        {
            "ts_epoch": t0,
            "node": "R99-N0",
            "component": "KERNEL",
            "severity_raw": "INFO",
            "message": "scheduled periodic health check passed code 0",
        }
    )
    win = bundle.extract_windows(pd.DataFrame(rows), fill_empty=False)
    res = pipeline.detect(win)

    if_alerts = [a for a in res.deduped_alerts if a.detector == "Isolation_Forest"]
    assert len(if_alerts) == 1
    assert if_alerts[0].alert_type == "IF_TEMPLATE_DRIFT"
    assert if_alerts[0].playbook_id == "PB-004"


def test_cross_detector_three_plus_and_storm_dedup_suppression() -> None:
    train_df = _make_clean_train_df(n_windows=20)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)
    pipeline = DetectorAlertPipeline(bundle)

    t0 = BASE_EPOCH + 200 * 300
    # 1) Cửa sổ có >= 3 detector không FATAL / không IF vẫn leo thang CRITICAL (NewTemplate + RareTemplate + ZScore)
    # Force IF=0 ở cửa sổ này bằng cách tạo window tổng hợp từ 1 cửa sổ sạch kết hợp đếm template mới & hiếm
    clean_win = bundle.extract_windows(train_df.iloc[:2], fill_empty=False).iloc[[0]].copy()
    clean_win["ts_epoch"] = t0
    clean_win["f_n_logs"] = 5000
    clean_win["f_n_new_tpl_lines"] = 3
    clean_win["f_n_rare_tpl_lines"] = 12
    clean_win["f_sev_FATAL"] = 0
    # Giữ các cột IF còn lại giống mẫu sạch và ép threshold IF cao hơn tạm thời để cô lập rule >=3 detector
    orig_threshold = bundle.if_model.threshold_
    bundle.if_model.threshold_ = 999.0
    try:
        res_three = pipeline.detect(clean_win)
    finally:
        bundle.if_model.threshold_ = orig_threshold

    assert len(res_three.raw_alerts) == 3
    assert all(a.severity == "CRITICAL" for a in res_three.deduped_alerts)

    # 2) 4 cửa sổ liên tiếp cùng Rule_FATAL (20 phút, bước 5 phút <= dedup_window 15 phút) -> gộp thành 1 CRITICAL
    rows_storm: List[dict] = []
    for k in range(4):
        rows_storm.append(
            {
                "ts_epoch": t0 + k * 300,
                "node": "R02-M1-N0",
                "component": "KERNEL",
                "severity_raw": "FATAL",
                "message": "scheduled periodic health check passed code 0",
            }
        )
    storm_win = bundle.extract_windows(pd.DataFrame(rows_storm), fill_empty=False)
    # Chỉ giữ dòng Rule_FATAL bằng cách tắt IF/Zscore threshold tạm để kiểm tra riêng bão dedup
    bundle.if_model.threshold_ = 999.0
    orig_z_th = bundle.zscore_detector.threshold
    bundle.zscore_detector.threshold = 999.0
    try:
        storm_res = pipeline.detect(storm_win)
    finally:
        bundle.if_model.threshold_ = orig_threshold
        bundle.zscore_detector.threshold = orig_z_th

    assert storm_res.counts_by_detector["Rule_FATAL"] == 4
    assert len(storm_res.deduped_alerts) == 1
    merged = storm_res.deduped_alerts[0]
    assert merged.severity == "CRITICAL"
    assert merged.evidence["deduplication"]["occurrence_count"] == 4
    assert storm_res.dedup_stats.window_merged == 3
    assert storm_res.dedup_stats.suppression_rate == pytest.approx(0.75)
    assert storm_res.flagged_window_epochs == frozenset({t0 + k * 300 for k in range(4)})


def test_empty_windows_all_empty_and_set_a_only_fallback() -> None:
    train_df = _make_clean_train_df(n_windows=20)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)
    pipeline = DetectorAlertPipeline(bundle)

    # 1. DataFrame 0 dòng
    empty_win = bundle.extract_windows(train_df.iloc[:0])
    res_empty = pipeline.detect(empty_win)
    assert res_empty.raw_alerts == []
    assert res_empty.deduped_alerts == []
    assert res_empty.flagged_window_epochs == frozenset()

    # 2. Tất cả cửa sổ đều có f_n_logs == 0
    zero_win = bundle.extract_windows(train_df.iloc[:2], fill_empty=False).iloc[[0]].copy()
    for col in zero_win.columns:
        if col.startswith("f_"):
            zero_win[col] = 0
    res_zero = pipeline.detect(zero_win)
    assert res_zero.raw_alerts == []
    assert res_zero.deduped_alerts == []

    # 3. Bộ A only (thiếu f_n_new_tpl_lines / f_n_rare_tpl_lines)
    set_a_win = zero_win.drop(columns=["f_n_new_tpl_lines", "f_n_rare_tpl_lines"]).copy()
    set_a_win["f_n_logs"] = 5
    set_a_win["f_sev_FATAL"] = 2
    res_a = pipeline.detect(set_a_win)
    assert res_a.counts_by_detector["Rule_FATAL"] == 1
    assert res_a.counts_by_detector["Rule_NewTemplate"] == 0
    assert res_a.counts_by_detector["Rule_RareTemplate"] == 0

    with pytest.raises(KeyError):
        pipeline.detect(zero_win.drop(columns=["ts_epoch"]))

    bad_ts_bool = zero_win.copy()
    bad_ts_bool["ts_epoch"] = pd.Series([True], dtype="bool")
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_ts_bool)

    bad_ts_neg = zero_win.copy()
    bad_ts_neg["ts_epoch"] = -10
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_ts_neg)

    bad_ts_nan = zero_win.copy()
    bad_ts_nan["ts_epoch"] = float("nan")
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_ts_nan)

    bad_z_bool = zero_win.copy()
    bad_z_bool[bundle.zscore_detector.feature_col] = pd.Series([True], dtype="bool")
    with pytest.raises(ValueError, match=bundle.zscore_detector.feature_col):
        pipeline.detect(bad_z_bool)

    bad_z_nan = zero_win.copy()
    bad_z_nan[bundle.zscore_detector.feature_col] = float("nan")
    with pytest.raises(ValueError, match=bundle.zscore_detector.feature_col):
        pipeline.detect(bad_z_nan)

    bad_if_bool = zero_win.copy()
    bad_if_bool["f_sev_ERROR"] = pd.Series([True], dtype="bool")
    with pytest.raises(ValueError, match="f_sev_ERROR"):
        pipeline.detect(bad_if_bool)

    bad_if_dt = zero_win.copy()
    bad_if_dt["f_sev_ERROR"] = pd.to_datetime(["2025-01-01"])
    with pytest.raises(ValueError, match="f_sev_ERROR"):
        pipeline.detect(bad_if_dt)

    with pytest.raises(ValueError, match="source"):
        pipeline.detect(zero_win, source="")

    # Các cột f_* ngoài danh sách IF/Rule/Z-score (vd f_n_templates, f_tpl_1, f_tpl_new) cũng phải bị chặn
    bad_tpl_bool = zero_win.copy()
    bad_tpl_bool["f_n_templates"] = pd.Series([True], dtype="bool")
    with pytest.raises(ValueError, match="f_n_templates"):
        pipeline.detect(bad_tpl_bool)

    bad_tpl_inf = zero_win.copy()
    bad_tpl_inf["f_tpl_1"] = float("inf")
    with pytest.raises(ValueError, match="f_tpl_1"):
        pipeline.detect(bad_tpl_inf)

    bad_tpl_nan = zero_win.copy()
    bad_tpl_nan["f_tpl_new"] = float("nan")
    with pytest.raises(ValueError, match="f_tpl_new"):
        pipeline.detect(bad_tpl_nan)

    # Mixed Categorical chứa bool hoặc datetime cũng phải bị chặn
    two_win = pd.concat([zero_win, zero_win.assign(ts_epoch=int(zero_win["ts_epoch"].iloc[0]) + 300)], ignore_index=True)
    bad_cat_ts = two_win.copy()
    bad_cat_ts["ts_epoch"] = pd.Categorical([True, 1])
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_cat_ts)

    bad_cat_tpl = two_win.copy()
    bad_cat_tpl["f_n_templates"] = pd.Categorical([True, 1])
    with pytest.raises(ValueError, match="f_n_templates"):
        pipeline.detect(bad_cat_tpl)

    bad_cat_dt = zero_win.copy()
    bad_cat_dt["ts_epoch"] = pd.Categorical([pd.Timestamp("2025-01-01")])
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_cat_dt)

    bad_obj_complex = zero_win.copy()
    bad_obj_complex["f_tpl_1"] = pd.Series([1 + 2j], dtype=object)
    with pytest.raises(ValueError, match="f_tpl_1"):
        pipeline.detect(bad_obj_complex)

    bad_cat_complex = two_win.copy()
    bad_cat_complex["f_n_templates"] = pd.Categorical([1 + 2j, "2"])
    with pytest.raises(ValueError, match="f_n_templates"):
        pipeline.detect(bad_cat_complex)

    # ts_epoch thập phân hoặc vượt dải timestamp hợp lệ phải bị từ chối
    bad_frac_ts = two_win.copy()
    bad_frac_ts["ts_epoch"] = [float(BASE_EPOCH), float(BASE_EPOCH) + 300.8]
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_frac_ts)

    bad_overflow_ts = zero_win.copy()
    bad_overflow_ts["ts_epoch"] = 1e20
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_overflow_ts)

    bad_big_int_ts = zero_win.copy()
    bad_big_int_ts["ts_epoch"] = pd.Series([2**62], dtype="int64")
    with pytest.raises(ValueError, match="ts_epoch"):
        pipeline.detect(bad_big_int_ts)

    # Chuỗi số & Decimal có phần thập phân siêu nhỏ hoặc vượt MAX phải bị chặn chính xác (không làm tròn float64)
    for bad_val in (
        "1131566700.00000001",
        Decimal("1131566700.00000001"),
        "32503680000.000001",
        Decimal("32503680000.000001"),
        Decimal("1131566700.000000000000000000000000000001"),
        "1e20",
        "-1",
        Decimal("NaN"),
        Decimal("Infinity"),
    ):
        bad_exact_ts = zero_win.copy()
        bad_exact_ts["ts_epoch"] = pd.Series([bad_val], dtype="object")
        with pytest.raises(ValueError, match="ts_epoch"):
            pipeline.detect(bad_exact_ts)

    for ok_val in ("1131566700", Decimal("1131566700")):
        ok_exact_ts = zero_win.copy()
        ok_exact_ts["ts_epoch"] = pd.Series([ok_val], dtype="object")
        ok_res = pipeline.detect(ok_exact_ts)
        assert ok_res.raw_alerts == []


def test_prev_next_window_alert_uses_timestamp_adjacency() -> None:
    train_df = _make_clean_train_df(n_windows=80)
    bundle = BGLModelBundle.fit_from_clean_train(train_df)
    pipeline = DetectorAlertPipeline(bundle)

    t0 = BASE_EPOCH + 150 * 300
    # 1. Hai cửa sổ cách nhau 60 phút (fill_empty=False -> sát nhau theo chỉ số dòng nhưng KHÔNG liền kề)
    gap_rows: List[dict] = []
    _append_burst(gap_rows, t0, 40, sev="FATAL", comp="KERNEL", msg_prefix="scheduled periodic health check passed code")
    _append_burst(
        gap_rows,
        t0 + 3600,
        40,
        sev="FATAL",
        comp="KERNEL",
        msg_prefix="scheduled periodic health check passed code",
    )
    gap_res = pipeline.detect(bundle.extract_windows(pd.DataFrame(gap_rows), fill_empty=False))
    for det_name in ("Rule_FATAL", "Isolation_Forest"):
        det_alerts = [a for a in gap_res.raw_alerts if a.detector == det_name]
        assert len(det_alerts) == 2
        for alert in det_alerts:
            assert alert.evidence["context"]["prev_window_alert"] is False
            assert alert.evidence["context"]["next_window_alert"] is False

    # 2. Hai cửa sổ cách nhau đúng 5 phút (300s) -> liền kề thật trên trục thời gian
    adj_rows: List[dict] = []
    _append_burst(adj_rows, t0, 40, sev="FATAL", comp="KERNEL", msg_prefix="scheduled periodic health check passed code")
    _append_burst(
        adj_rows,
        t0 + 300,
        40,
        sev="FATAL",
        comp="KERNEL",
        msg_prefix="scheduled periodic health check passed code",
    )
    adj_res = pipeline.detect(bundle.extract_windows(pd.DataFrame(adj_rows), fill_empty=False))
    for det_name in ("Rule_FATAL", "Isolation_Forest"):
        by_ts = {a.ts_epoch: a for a in adj_res.raw_alerts if a.detector == det_name}
        assert set(by_ts) == {t0, t0 + 300}
        assert by_ts[t0].evidence["context"]["prev_window_alert"] is False
        assert by_ts[t0].evidence["context"]["next_window_alert"] is True
        assert by_ts[t0 + 300].evidence["context"]["prev_window_alert"] is True
        assert by_ts[t0 + 300].evidence["context"]["next_window_alert"] is False


def test_count_normalization_serialization_guards_and_thread_safety() -> None:
    import threading

    train_df = _make_clean_train_df(n_windows=20)
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)
    pipeline = DetectorAlertPipeline(bundle)

    base_win = bundle.extract_windows(train_df.iloc[:2], fill_empty=False).iloc[[0]].copy()
    for col in base_win.columns:
        if col.startswith("f_"):
            base_win[col] = 0
    base_win["ts_epoch"] = BASE_EPOCH + 180 * 300

    # 1. Chặn số thập phân & số âm trên các cột đếm f_* (kể cả khi không có alert nào kích hoạt)
    bad_count_cases = [
        ("f_n_logs", 1.2),
        ("f_n_logs", "10.5"),
        ("f_n_logs", Decimal("1.2")),
        ("f_n_logs", -5),
        ("f_tpl_1", -1),
        ("f_sev_FATAL", 1.5),
    ]
    for col, bad_val in bad_count_cases:
        if col not in base_win.columns:
            continue
        bad_win = base_win.copy()
        bad_win[col] = pd.Series([bad_val], dtype="object")
        with pytest.raises(ValueError, match=col):
            pipeline.detect(bad_win)

    bad_neg_alert = base_win.copy()
    bad_neg_alert["f_n_logs"] = -5
    bad_neg_alert["f_sev_FATAL"] = 2
    with pytest.raises(ValueError, match="f_n_logs"):
        pipeline.detect(bad_neg_alert)

    # 2. Chuẩn hóa Decimal / chuỗi số nguyên -> Evidence, to_json() và to_db_row() không crash TypeError
    norm_win = base_win.copy()
    norm_win["f_n_logs"] = pd.Series([Decimal("10")], dtype="object")
    norm_win["f_n_nodes"] = pd.Series(["10"], dtype="object")
    norm_win["f_sev_FATAL"] = pd.Series([Decimal("2")], dtype="object")
    norm_res = pipeline.detect(norm_win)
    assert norm_res.counts_by_detector["Rule_FATAL"] == 1
    fatal_alert = [a for a in norm_res.deduped_alerts if a.detector == "Rule_FATAL"][0]
    assert fatal_alert.evidence["window"]["total_logs"] == 10
    assert type(fatal_alert.evidence["features"]["f_n_logs"]) is int
    assert fatal_alert.evidence["features"]["f_n_logs"] == 10
    assert type(fatal_alert.evidence["features"]["f_n_nodes"]) is int
    assert fatal_alert.evidence["features"]["f_n_nodes"] == 10
    assert isinstance(fatal_alert.to_json(), str)
    assert isinstance(fatal_alert.to_db_row()["evidence"], str)

    # 3. Chặn DataFrame trùng tên cột và source không phải str
    dup_win = pd.concat([base_win, base_win[["f_n_logs"]]], axis=1)
    with pytest.raises(ValueError, match="trùng lặp"):
        pipeline.detect(dup_win)
    with pytest.raises(ValueError, match="source"):
        pipeline.detect(base_win, source=123)

    # 4. Gọi detect() đồng thời trên cùng 1 instance DetectorAlertPipeline không được trộn/mất alert
    win_a = norm_win.copy()
    win_b = norm_win.copy()
    win_b["ts_epoch"] = BASE_EPOCH + 190 * 300
    errors: List[BaseException] = []

    def _run(win: pd.DataFrame, src: str) -> None:
        try:
            for _ in range(10):
                res = pipeline.detect(win, source=src)
                assert res.counts_by_detector["Rule_FATAL"] == 1
                assert len(res.deduped_alerts) >= 1
                assert all(a.source == src for a in res.deduped_alerts)
        except BaseException as exc:  # pragma: no cover
            errors.append(exc)

    t1 = threading.Thread(target=_run, args=(win_a, "src_a"))
    t2 = threading.Thread(target=_run, args=(win_b, "src_b"))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    assert errors == []


def test_evidence_preserves_int_counts_when_dataframe_has_float_column() -> None:
    train_df = _make_clean_train_df(n_windows=80)
    bundle = BGLModelBundle.fit_from_clean_train(train_df)
    pipeline = DetectorAlertPipeline(bundle)

    t0 = BASE_EPOCH + 150 * 300
    rows: List[dict] = []
    _append_burst(rows, t0, 40, sev="FATAL", comp="KERNEL", msg_prefix="scheduled periodic health check passed code")
    win_df = bundle.extract_windows(pd.DataFrame(rows), fill_empty=False).select_dtypes(include="number").copy()
    win_df["aux_float"] = 1.5
    assert all(dt.kind in ("i", "u", "f") for dt in win_df.dtypes)
    assert win_df.iloc[0]["f_n_logs"].dtype == pd.Series([1.5]).dtype  # confirms iloc would upcast to float64

    res = pipeline.detect(win_df)
    assert res.counts_by_detector["Rule_FATAL"] >= 1
    assert res.counts_by_detector["Isolation_Forest"] >= 1
    for alert in res.raw_alerts:
        assert type(alert.evidence["features"]["f_n_logs"]) is int
        assert alert.evidence["features"]["f_n_logs"] == 40
        assert type(alert.evidence["features"]["f_sev_FATAL"]) is int
        assert alert.evidence["features"]["f_sev_FATAL"] == 40


def test_zscore_alert_type_mapping_and_if_top_k_timedelta_guard(tmp_path) -> None:
    import numpy as np
    import yaml

    train_df = _make_clean_train_df(n_windows=20)
    base_det_path = __file__.replace(r"tests\test_detector_bridge.py", r"config\detection.yaml").replace(
        "tests/test_detector_bridge.py", "config/detection.yaml"
    )
    det_cfg = yaml.safe_load(open(base_det_path, "r", encoding="utf-8"))

    # R2 (Phương án A): f_n_logs -> ZSCORE_LOG_VOLUME; các cột đơn lẻ khác (kể cả f_sev_*) bị từ chối rõ ràng
    bundle = BGLModelBundle.fit_from_clean_train(train_df, min_train_rows=10)
    pipeline = DetectorAlertPipeline(bundle)
    win = bundle.extract_windows(train_df.iloc[:2], fill_empty=False).iloc[[0]].copy()
    win["ts_epoch"] = BASE_EPOCH + 220 * 300
    win["f_n_logs"] = 5000
    win["y"] = 1
    res = pipeline.detect(win)
    z_alerts = [a for a in res.deduped_alerts if a.detector == "Baseline_ZScore"]
    assert len(z_alerts) == 1
    assert z_alerts[0].alert_type == "ZSCORE_LOG_VOLUME"
    assert z_alerts[0].playbook_id == "PB-002"

    for bad_z_col in ("f_sev_ERROR", "f_sev_FATAL", "f_sev_INFO", "f_comp_KERNEL"):
        unsup_cfg = dict(det_cfg, zscore=dict(det_cfg["zscore"], feature_col=bad_z_col))
        unsup_yaml = tmp_path / f"det_z_{bad_z_col}.yaml"
        unsup_yaml.write_text(yaml.safe_dump(unsup_cfg), encoding="utf-8")
        unsup_bundle = BGLModelBundle.fit_from_clean_train(train_df, detection_config=unsup_yaml, min_train_rows=10)
        with pytest.raises(ValueError, match=bad_z_col):
            DetectorAlertPipeline(unsup_bundle, detection_config_path=unsup_yaml)

    # R1 & C2: đổi feature_col/empty_col/features sau khi khởi tạo vẫn phải báo ValueError trước khi dùng/kiểm tra thiếu cột
    orig_z_col = bundle.zscore_detector.feature_col
    for mutated_col, df_in, expected in (
        ("f_comp_KERNEL", win.drop(columns=["f_comp_KERNEL"], errors="ignore"), "f_comp_KERNEL"),
        ("f_sev_FATAL", win.drop(columns=["f_sev_FATAL"], errors="ignore"), "f_sev_FATAL"),
        ("y", win, "y"),
    ):
        bundle.zscore_detector.feature_col = mutated_col
        try:
            with pytest.raises(ValueError, match=expected):
                pipeline.detect(df_in)
        finally:
            bundle.zscore_detector.feature_col = orig_z_col

    orig_empty_col = bundle.if_model.empty_col
    bundle.if_model.empty_col = "y"
    try:
        with pytest.raises(ValueError, match="y"):
            pipeline.detect(win)
    finally:
        bundle.if_model.empty_col = orig_empty_col

    orig_if_features = list(bundle.if_model.features)
    bundle.if_model.features = [*orig_if_features, "y"]
    try:
        with pytest.raises(ValueError, match="y"):
            pipeline.detect(win)
    finally:
        bundle.if_model.features = orig_if_features

    # R2 cũ: if_top_k phải từ chối np.timedelta64
    for td in (np.timedelta64(1, "ns"), np.timedelta64(1, "D")):
        with pytest.raises(ValueError, match="if_top_k"):
            DetectorAlertPipeline(bundle, if_top_k=td)
