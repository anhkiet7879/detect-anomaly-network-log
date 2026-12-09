import pytest

# repository.py import fastapi/psycopg; máy chưa cài requirements-api.txt thì bỏ qua.
pytest.importorskip("fastapi")
pytest.importorskip("psycopg")

from src.service.repository import AlertFilters, build_alert_list_query


def test_no_filters_uses_default_order_and_only_pagination_params():
    count_sql, list_sql, params = build_alert_list_query(AlertFilters())

    assert " WHERE " not in count_sql
    assert " WHERE " not in list_sql
    assert "ORDER BY ts_epoch DESC, alert_id DESC" in list_sql
    assert params == {"limit": 50, "offset": 0}
    assert "evidence" not in list_sql and "description" not in list_sql


def test_filters_are_parameterized_and_use_epoch_not_ts_utc():
    filters = AlertFilters(
        from_epoch=100,
        to_epoch=200,
        source="bgl-special",
        severity=["HIGH", "CRITICAL"],
        min_severity_score=3,
        detector="Detector-X",
        alert_type="TYPE-X",
        status=["OPEN", "ACK"],
        min_score=0.75,
        limit=25,
        offset=10,
    )
    count_sql, list_sql, params = build_alert_list_query(filters)

    for condition in (
        "ts_epoch >= %(from_epoch)s",
        "ts_epoch < %(to_epoch)s",
        "source = %(source)s",
        "severity = ANY(%(severity)s)",
        "severity_score >= %(min_severity_score)s",
        "detector = %(detector)s",
        "alert_type = %(alert_type)s",
        "status = ANY(%(status)s)",
        "score >= %(min_score)s",
    ):
        assert condition in count_sql
    assert "ts_utc" not in count_sql
    assert "bgl-special" not in count_sql + list_sql
    assert "Detector-X" not in count_sql + list_sql
    assert "TYPE-X" not in count_sql + list_sql
    assert params == {
        "limit": 25,
        "offset": 10,
        "from_epoch": 100,
        "to_epoch": 200,
        "source": "bgl-special",
        "detector": "Detector-X",
        "alert_type": "TYPE-X",
        "min_severity_score": 3,
        "min_score": 0.75,
        "severity": ["HIGH", "CRITICAL"],
        "status": ["OPEN", "ACK"],
    }


def test_severity_sort_is_whitelisted():
    _, list_sql, _ = build_alert_list_query(AlertFilters(sort="severity_desc"))

    assert "ORDER BY severity_score DESC, ts_epoch DESC, alert_id DESC" in list_sql


def test_unknown_sort_is_rejected():
    with pytest.raises(ValueError, match="sort|Sort|sắp xếp|sort"):
        build_alert_list_query(AlertFilters(sort="ts_epoch;DROP"))


from src.service.repository import build_alert_detail_query, build_feedback_update  # noqa: E402


def test_detail_query_selects_evidence_with_param():
    sql, params = build_alert_detail_query("alert-1")

    assert "evidence" in sql and "operator_note" in sql
    assert "WHERE alert_id = %(alert_id)s" in sql
    assert params == {"alert_id": "alert-1"}


def test_feedback_update_only_sets_sent_columns_and_reviewed_at():
    sql, params = build_feedback_update("alert-1", {"operator_label": "FALSE_POSITIVE"})

    assert "SET operator_label = %(operator_label)s, reviewed_at = CURRENT_TIMESTAMP" in sql
    assert "status =" not in sql
    assert "RETURNING" in sql
    assert params == {"alert_id": "alert-1", "operator_label": "FALSE_POSITIVE"}


@pytest.mark.parametrize("changes", [{}, {"score": 1.0}, {"evidence": {}}])
def test_feedback_update_rejects_empty_or_unknown_columns(changes):
    with pytest.raises(ValueError):
        build_feedback_update("alert-1", changes)
