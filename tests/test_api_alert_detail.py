from datetime import datetime, timezone

import pytest

# Test API cần requirements-api.txt; máy chưa cài thì bỏ qua thay vì vỡ lúc collect.
pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("psycopg")
import psycopg

from fastapi.testclient import TestClient

from src.service.main import create_app
from src.service.playbooks import NullPlaybookProvider, get_playbook_provider
from src.service.repository import get_alert_repository


def make_row(**overrides):
    row = {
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
        "description": "Mô tả",
        "evidence": {"window": {"ts_epoch": 1118765100, "duration_sec": 300}},
        "dedup_key": "bgl:Isolation_Forest:IF_MULTIVARIATE",
        "created_at": datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
        "operator_note": None,
        "reviewed_at": None,
    }
    row.update(overrides)
    return row


class FakeRepository:
    def __init__(self, rows):
        self.rows = {row["alert_id"]: row for row in rows}
        self.updates = []

    def get_alert(self, alert_id):
        return self.rows.get(alert_id)

    def update_feedback(self, alert_id, changes):
        self.updates.append((alert_id, changes))
        row = self.rows.get(alert_id)
        if row is None:
            return None
        row.update(changes)
        row["reviewed_at"] = datetime(2026, 12, 9, 13, 0, tzinfo=timezone.utc)
        return row


class FakePlaybooks:
    def get(self, playbook_id):
        if playbook_id == "PB-004":
            return {"playbook_id": "PB-004", "title": "Isolation Forest", "markdown_body": "## 1."}
        return None


@pytest.fixture
def api():
    app = create_app()
    repository = FakeRepository([make_row(), make_row(alert_id="alert-2", playbook_id="PB-999")])
    app.dependency_overrides[get_alert_repository] = lambda: repository
    app.dependency_overrides[get_playbook_provider] = lambda: FakePlaybooks()
    with TestClient(app) as client:
        yield client, repository, app
    app.dependency_overrides.clear()


def test_detail_returns_evidence_playbook_and_loki_query(api):
    client, _, _ = api

    response = client.get("/alerts/alert-1")

    assert response.status_code == 200
    body = response.json()
    assert body["evidence"]["window"]["duration_sec"] == 300
    assert body["description"] == "Mô tả"
    assert body["playbook"]["playbook_id"] == "PB-004"
    assert body["loki_query"]["logql"] == '{source="bgl"}'
    assert body["loki_query"]["start"] == "2005-06-14T16:05:00Z"
    assert body["loki_query"]["end"] == "2005-06-14T16:10:00Z"


def test_unknown_playbook_gives_null_but_alert_still_returned(api):
    client, _, _ = api

    body = client.get("/alerts/alert-2").json()

    assert body["playbook_id"] == "PB-999"
    assert body["playbook"] is None


def test_without_playbook_loader_playbook_is_null(api):
    client, _, app = api
    app.dependency_overrides[get_playbook_provider] = lambda: NullPlaybookProvider()

    assert client.get("/alerts/alert-1").json()["playbook"] is None


def test_unknown_alert_returns_404(api):
    client, _, _ = api

    assert client.get("/alerts/missing").status_code == 404


def test_too_long_alert_id_returns_422(api):
    client, _, _ = api

    assert client.get("/alerts/" + "x" * 65).status_code == 422


def test_feedback_updates_only_sent_fields(api):
    client, repository, _ = api

    response = client.patch(
        "/alerts/alert-1/feedback",
        json={"status": "RESOLVED", "operator_label": "FALSE_POSITIVE", "operator_note": "Bảo trì định kỳ"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "RESOLVED"
    assert body["operator_label"] == "FALSE_POSITIVE"
    assert body["reviewed_at"].startswith("2026-12-09T13:00:00")
    assert repository.updates == [
        ("alert-1", {"status": "RESOLVED", "operator_label": "FALSE_POSITIVE", "operator_note": "Bảo trì định kỳ"})
    ]


def test_feedback_null_label_clears_it(api):
    client, repository, _ = api

    response = client.patch("/alerts/alert-1/feedback", json={"operator_label": None})

    assert response.status_code == 200
    assert repository.updates == [("alert-1", {"operator_label": None})]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"status": None},
        {"status": "CLOSED"},
        {"operator_label": "MAYBE"},
        {"score": 0.1},
        {"operator_note": "x" * 2001},
    ],
)
def test_invalid_feedback_returns_422_without_update(api, payload):
    client, repository, _ = api

    response = client.patch("/alerts/alert-1/feedback", json=payload)

    assert response.status_code == 422
    assert repository.updates == []


def test_feedback_unknown_alert_returns_404(api):
    client, _, _ = api

    response = client.patch("/alerts/missing/feedback", json={"status": "ACK"})

    assert response.status_code == 404

def test_detail_postgres_error_returns_safe_503(api, monkeypatch):
    client, repository, _ = api

    def raise_db_error(*args, **kwargs):
        raise psycopg.OperationalError(
            "password=secret; host=db.internal"
        )

    monkeypatch.setattr(repository, "get_alert", raise_db_error)

    response = client.get("/alerts/alert-1")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Không kết nối được PostgreSQL"
    }
    assert "secret" not in response.text
    assert "db.internal" not in response.text


def test_feedback_postgres_error_returns_safe_503(api, monkeypatch):
    client, repository, _ = api

    def raise_db_error(*args, **kwargs):
        raise psycopg.OperationalError(
            "password=secret; host=db.internal"
        )

    monkeypatch.setattr(repository, "update_feedback", raise_db_error)

    response = client.patch(
        "/alerts/alert-1/feedback",
        json={"status": "ACK"},
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Không kết nối được PostgreSQL"
    }
    assert "secret" not in response.text
    assert "db.internal" not in response.text
