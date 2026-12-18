import pytest

from src.service.alert_links import build_loki_query


def base_alert(**overrides):
    alert = {"alert_id": "a1", "ts_epoch": 1118765100, "source": "bgl", "evidence": {}}
    alert.update(overrides)
    return alert


def test_single_window_uses_evidence_window():
    alert = base_alert(evidence={"window": {"ts_epoch": 1118765100, "duration_sec": 300}})

    query = build_loki_query(alert)

    assert query == {
        "logql": '{source="bgl"}',
        "start": "2005-06-14T16:05:00Z",
        "end": "2005-06-14T16:10:00Z",
        "start_epoch": 1118765100,
        "end_epoch": 1118765400,
    }


def test_missing_evidence_falls_back_to_alert_ts_and_300s():
    query = build_loki_query(base_alert(evidence=None))

    assert query["start_epoch"] == 1118765100
    assert query["end_epoch"] == 1118765400


def test_deduplicated_incident_covers_first_to_last_window():
    alert = base_alert(
        evidence={
            "window": {"ts_epoch": 1118765100, "duration_sec": 300},
            "deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 1118766000},
        }
    )

    query = build_loki_query(alert)

    assert query["start_epoch"] == 1118765100
    assert query["end_epoch"] == 1118766300


@pytest.mark.parametrize("bad_source", ['bgl"} or {x="1', "", "a b"])
def test_unsafe_source_is_rejected(bad_source):
    with pytest.raises(ValueError):
        build_loki_query(base_alert(source=bad_source))


# ---------------------------------------------------------------- regression (Phước, review #102 / PR #103)
def _bounds(alert):
    q = build_loki_query(alert)
    return q["start_epoch"], q["end_epoch"]


@pytest.mark.parametrize("bad_duration", [300.5, 0, -5, "300", True, None])
def test_invalid_duration_falls_back_to_300_not_truncated(bad_duration):
    """Giống SQL alert_loki_bounds: duration không phải giây nguyên dương -> 300 s (bản cũ cắt 300.5 -> 300, 0 -> 300 nhưng 0.9 -> 0)."""
    alert = base_alert(evidence={"window": {"ts_epoch": 1118765100, "duration_sec": bad_duration}})
    assert _bounds(alert) == (1118765100, 1118765400)


def test_fractional_duration_below_one_not_truncated_to_zero():
    alert = base_alert(evidence={"window": {"ts_epoch": 1118765100, "duration_sec": 0.9}})
    assert _bounds(alert) == (1118765100, 1118765400)


def test_whole_float_values_accepted():
    alert = base_alert(evidence={"window": {"ts_epoch": 1118765100.0, "duration_sec": 600.0}})
    assert _bounds(alert) == (1118765100, 1118765700)


@pytest.mark.parametrize("bad_ts", [1118765100.5, "1118765100", True, 253402300800])
def test_invalid_window_epoch_falls_back_to_alert_ts(bad_ts):
    alert = base_alert(ts_epoch=1118764800, evidence={"window": {"ts_epoch": bad_ts, "duration_sec": 300}})
    assert _bounds(alert) == (1118764800, 1118765100)


@pytest.mark.parametrize(
    "dedup",
    [
        {"first_ts_epoch": 1118766000, "last_ts_epoch": 1118765100},  # đảo thứ tự
        {"first_ts_epoch": 1118765100.5, "last_ts_epoch": 1118766000},  # không nguyên
        {"first_ts_epoch": "1118765100", "last_ts_epoch": 1118766000},  # sai kiểu
        {"first_ts_epoch": 1118765100},  # thiếu last
    ],
)
def test_invalid_dedup_uses_single_window(dedup):
    alert = base_alert(evidence={"window": {"ts_epoch": 1118765100, "duration_sec": 300}, "deduplication": dedup})
    assert _bounds(alert) == (1118765100, 1118765400)


def test_dedup_range_also_covers_representative_window_outside_it():
    alert = base_alert(
        evidence={
            "window": {"ts_epoch": 1118767200, "duration_sec": 300},
            "deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 1118766000},
        }
    )
    assert _bounds(alert) == (1118765100, 1118767500)


@pytest.mark.parametrize(
    "alert_ts, window_ts",
    [
        (253402300799, None),  # năm 9999: trong khoảng datetime nhưng vượt giới hạn ns int64 của Loki
        (253402300800, 253402300800),  # vượt cả datetime
        (9223372036, None),  # end = start + 300 vượt giới hạn Loki
        (-9223372037, None),
    ],
)
def test_out_of_loki_range_raises_value_error(alert_ts, window_ts):
    window = {"duration_sec": 300}
    if window_ts is not None:
        window["ts_epoch"] = window_ts
    with pytest.raises(ValueError):
        build_loki_query(base_alert(ts_epoch=alert_ts, evidence={"window": window}))


def test_loki_range_edges_and_iso_format():
    q = build_loki_query(base_alert(ts_epoch=9223371736, evidence=None))
    assert (q["start_epoch"], q["end_epoch"]) == (9223371736, 9223372036)
    assert q["end"] == "2262-04-11T23:47:16Z"
    q = build_loki_query(base_alert(ts_epoch=-9223372036, evidence=None))
    assert q["start"] == "1677-09-21T00:12:44Z"


def test_iso_utc_does_not_use_fromtimestamp(monkeypatch):
    """Windows: datetime.fromtimestamp ném OSError với mốc âm/rất lớn -> HTTP 500. Hàm mới không dùng nó."""
    import src.service.alert_links as links

    class _NoFromTimestamp(links.datetime):
        @classmethod
        def fromtimestamp(cls, *a, **k):
            raise OSError(22, "Invalid argument")

    monkeypatch.setattr(links, "datetime", _NoFromTimestamp)
    q = build_loki_query(base_alert(ts_epoch=-86400, evidence=None))
    assert q["start"] == "1969-12-31T00:00:00Z"


def test_alert_ts_out_of_utc_range_still_uses_valid_dedup():
    # Review #105 (Kiệt): không có window.ts_epoch, alerts.ts_epoch ngoài khoảng UTC,
    # nhưng dedup hợp lệ -> giống SQL (least/greatest bỏ qua NULL): [first, last + 300).
    alert = {
        "source": "bgl",
        "ts_epoch": 253402300800,
        "evidence": {"deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 1118766000}},
    }
    q = build_loki_query(alert)
    assert (q["start_epoch"], q["end_epoch"]) == (1118765100, 1118766300)


def test_no_valid_start_and_no_valid_dedup_raises():
    alert = {
        "source": "bgl",
        "ts_epoch": 253402300800,
        "evidence": {"deduplication": {"first_ts_epoch": 1118766000, "last_ts_epoch": 1118765100}},
    }
    with pytest.raises(ValueError):
        build_loki_query(alert)


# Review #105 (Khang): số thập phân trong JSONB phải được so sánh chính xác như numeric bên SQL.
@pytest.mark.parametrize("raw", ["1118765100.00000001", "1118765099.99999999"])
def test_high_precision_window_epoch_is_not_whole_second(raw):
    import json
    evidence = json.loads('{"window": {"ts_epoch": %s, "duration_sec": 300}}' % raw,
                          parse_float=__import__("decimal").Decimal)
    q = build_loki_query({"source": "bgl", "ts_epoch": 1118765400, "evidence": evidence})
    assert (q["start_epoch"], q["end_epoch"]) == (1118765400, 1118765700)


def test_high_precision_duration_falls_back_to_300():
    from decimal import Decimal
    evidence = {"window": {"ts_epoch": 1118765400, "duration_sec": Decimal("600.00000000000001")}}
    q = build_loki_query({"source": "bgl", "ts_epoch": 1118765400, "evidence": evidence})
    assert q["end_epoch"] - q["start_epoch"] == 300


@pytest.mark.parametrize("raw", ["1118765100.0", "1118765100.000000000000", "1.1187651E+9"])
def test_decimal_whole_values_accepted(raw):
    from decimal import Decimal
    evidence = {"window": {"ts_epoch": Decimal(raw), "duration_sec": Decimal("300.0")}}
    q = build_loki_query({"source": "bgl", "ts_epoch": 0, "evidence": evidence})
    assert (q["start_epoch"], q["end_epoch"]) == (1118765100, 1118765400)


def test_jsonb_loads_keeps_digits_and_plain_numbers_restores_float():
    from decimal import Decimal

    from src.service.alert_links import JSONB_LOADS, plain_json_numbers
    ev = JSONB_LOADS('{"a": 1118765100.00000001, "b": [300, 2.5], "c": {"d": "x"}}')
    assert ev["a"] == Decimal("1118765100.00000001") and isinstance(ev["b"][0], int)
    plain = plain_json_numbers(ev)
    assert plain == {"a": 1118765100.0, "b": [300, 2.5], "c": {"d": "x"}}
    assert type(plain["a"]) is float and type(plain["b"][0]) is int
