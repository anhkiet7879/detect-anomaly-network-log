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
