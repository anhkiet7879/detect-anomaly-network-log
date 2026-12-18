from datetime import datetime, timezone

import pytest

# Test API cần requirements-api.txt; máy chưa cài thì bỏ qua thay vì vỡ lúc collect.
pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("psycopg")

import psycopg
from fastapi.testclient import TestClient

from src.service.main import create_app
from src.service.repository import get_alert_repository


SAMPLE = {
    "alert_id": "alert-1",
    "ts_epoch": 1118765100,
    "ts_utc": "2005-06-14T16:05:00Z",
    "source": "bgl",
    "detector": "Isolation_Forest",
    "alert_type": "IF_MULTIVARIATE",
    "severity": "HIGH",
    "severity_score": 3,
    "score": 0.892,
    "threshold": 0.634,
    "title": "Test alert",
    "playbook_id": "PB-004",
    "status": "OPEN",
    "operator_label": None,
    "evidence": {"should_not_be_returned": True},
    "description": "not in list response",
}


class FakeAlertRepository:
    def __init__(self, error=None):
        self.filters = None
        self.error = error

    def list_alerts(self, filters):
        self.filters = filters
        if self.error:
            raise self.error
        return 1, [SAMPLE]


@pytest.fixture
def api():
    app = create_app()
    repository = FakeAlertRepository()
    app.dependency_overrides[get_alert_repository] = lambda: repository
    with TestClient(app) as client:
        yield client, repository
    app.dependency_overrides.clear()


def test_list_shape_and_omits_evidence(api):
    client, _ = api

    response = client.get("/alerts")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"total", "limit", "offset", "items"}
    assert body["total"] == 1
    assert body["items"][0]["detector"] == "Isolation_Forest"
    assert "evidence" not in body["items"][0]
    assert "description" not in body["items"][0]


def test_utc_range_is_converted_to_epoch(api):
    client, repository = api

    response = client.get(
        "/alerts",
        params={"from": "2005-06-14T16:00:00Z", "to": "2005-06-14T17:00:00Z"},
    )

    assert response.status_code == 200
    assert repository.filters.from_epoch == int(
        datetime(2005, 6, 14, 16, 0, tzinfo=timezone.utc).timestamp()
    )
    assert repository.filters.to_epoch == int(
        datetime(2005, 6, 14, 17, 0, tzinfo=timezone.utc).timestamp()
    )


def test_offset_datetime_is_converted_to_utc_epoch(api):
    client, repository = api

    response = client.get("/alerts", params={"from": "2005-06-14T16:00:00+07:00"})

    assert response.status_code == 200
    expected = datetime(2005, 6, 14, 9, 0, tzinfo=timezone.utc).timestamp()
    assert repository.filters.from_epoch == int(expected)


def test_naive_datetime_is_rejected(api):
    client, _ = api

    response = client.get("/alerts", params={"from": "2005-06-14T16:00:00"})

    assert response.status_code == 422
    assert "from phải có múi giờ" in response.json()["detail"]


def test_from_must_precede_to(api):
    client, _ = api

    response = client.get(
        "/alerts",
        params={"from": "2005-06-14T17:00:00Z", "to": "2005-06-14T16:00:00Z"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 501},
        {"severity": "BAD"},
        {"sort": "ts_epoch;DROP"},
        {"min_severity_score": 5},
        {"offset": -1},
    ],
)
def test_invalid_query_parameters_are_rejected(api, params):
    client, _ = api

    assert client.get("/alerts", params=params).status_code == 422


def test_repeated_severity_parameters_are_passed_as_list(api):
    client, repository = api

    response = client.get("/alerts?severity=HIGH&severity=CRITICAL")

    assert response.status_code == 200
    assert repository.filters.severity == ["HIGH", "CRITICAL"]


def test_postgres_operational_error_returns_safe_503(api):
    client, repository = api
    repository.error = psycopg.OperationalError("password must not leak")

    response = client.get("/alerts")

    assert response.status_code == 503
    assert response.json() == {"detail": "Không kết nối được PostgreSQL"}
    assert "password" not in response.text


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_non_finite_min_score_is_rejected(api, value):
    client, repository = api

    response = client.get("/alerts", params={"min_score": value})

    assert response.status_code == 422
    assert repository.filters is None

def test_list_uses_default_filters(api):
    client, repository = api

    response = client.get("/alerts")

    assert response.status_code == 200
    filters = repository.filters

    assert filters.from_epoch is None
    assert filters.to_epoch is None
    assert filters.source is None
    assert filters.severity is None
    assert filters.min_severity_score is None
    assert filters.detector is None
    assert filters.alert_type is None
    assert filters.status is None
    assert filters.min_score is None
    assert filters.sort == "ts_desc"
    assert filters.limit == 50
    assert filters.offset == 0


def test_empty_alert_list_returns_empty_items(api):
    client, repository = api
    repository.list_alerts = lambda filters: (0, [])

    response = client.get("/alerts")

    assert response.status_code == 200
    body = response.json()

    assert body["total"] == 0
    assert body["items"] == []
    assert body["limit"] == 50
    assert body["offset"] == 0

def test_list_passes_filters_and_pagination(api):
    client, repository = api

    params = [
        ("source", "bgl"),
        ("detector", "Isolation_Forest"),
        ("alert_type", "IF_MULTIVARIATE"),
        ("status", "OPEN"),
        ("status", "ACK"),
        ("min_score", "0.75"),
        ("min_severity_score", "3"),
        ("sort", "severity_desc"),
        ("limit", "25"),
        ("offset", "10"),
    ]

    response = client.get("/alerts", params=params)

    assert response.status_code == 200

    filters = repository.filters
    assert filters.source == "bgl"
    assert filters.detector == "Isolation_Forest"
    assert filters.alert_type == "IF_MULTIVARIATE"
    assert filters.status == ["OPEN", "ACK"]
    assert filters.min_score == 0.75
    assert filters.min_severity_score == 3
    assert filters.sort == "severity_desc"
    assert filters.limit == 25
    assert filters.offset == 10

    body = response.json()
    assert body["limit"] == 25
    assert body["offset"] == 10
