"""Regression API (Phước báo ở #102): mốc thời gian ngoài giới hạn Loki không được làm GET /alerts/{id} trả 500.

Tách file riêng để không đụng tests/test_api_alert_detail.py (nhánh T5 của Khang đang sửa file đó).
"""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("psycopg")

from fastapi.testclient import TestClient  # noqa: E402

from src.service.main import create_app  # noqa: E402
from src.service.playbooks import NullPlaybookProvider, get_playbook_provider  # noqa: E402
from src.service.repository import get_alert_repository  # noqa: E402


def make_row(alert_id, ts_epoch, evidence):
    return {
        "alert_id": alert_id,
        "ts_epoch": ts_epoch,
        "ts_utc": "2005-06-14T16:05:00Z",
        "source": "bgl",
        "detector": "Isolation_Forest",
        "alert_type": "IF_MULTIVARIATE",
        "severity": "HIGH",
        "severity_score": 3,
        "score": 0.9,
        "threshold": 0.6,
        "title": "Test alert",
        "playbook_id": None,
        "status": "OPEN",
        "operator_label": None,
        "description": "Mô tả",
        "evidence": evidence,
        "dedup_key": "bgl:Isolation_Forest:IF_MULTIVARIATE",
        "created_at": datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc),
        "operator_note": None,
        "reviewed_at": None,
    }


class FakeRepository:
    def __init__(self, rows):
        self.rows = {r["alert_id"]: r for r in rows}

    def get_alert(self, alert_id):
        return self.rows.get(alert_id)


ROWS = [
    make_row("year-9999", 253402300799, {"window": {"ts_epoch": 253402300799, "duration_sec": 300}}),
    make_row("past-loki", 9223372037, {"window": {"duration_sec": 300}}),
    make_row("frac-duration", 1118765100, {"window": {"ts_epoch": 1118765100, "duration_sec": 300.5}}),
    make_row(
        "dedup",
        1118765100,
        {
            "window": {"ts_epoch": 1118765100, "duration_sec": 300},
            "deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 1118766000},
        },
    ),
    # Evidence như AlertRepository đọc bằng JSONB_LOADS (review #105 của Khang).
    make_row(
        "high-precision",
        1118765400,
        {"window": {"ts_epoch": Decimal("1118765100.00000001"), "duration_sec": 300},
         "score_detail": [Decimal("0.75"), 2]},
    ),
]


@pytest.fixture
def client():
    app = create_app()
    repo = FakeRepository(ROWS)
    app.dependency_overrides[get_alert_repository] = lambda: repo
    app.dependency_overrides[get_playbook_provider] = lambda: NullPlaybookProvider()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.mark.parametrize("alert_id", ["year-9999", "past-loki"])
def test_out_of_range_timestamp_returns_200_without_loki_query(client, alert_id):
    resp = client.get(f"/alerts/{alert_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["alert_id"] == alert_id and body["loki_query"] is None
    assert body["evidence"]["window"]["duration_sec"] == 300


def test_fractional_duration_uses_default_window(client):
    q = client.get("/alerts/frac-duration").json()["loki_query"]
    assert (q["start_epoch"], q["end_epoch"]) == (1118765100, 1118765400)


def test_dedup_window_end_inclusive_of_last_window(client):
    q = client.get("/alerts/dedup").json()["loki_query"]
    assert q["start"] == "2005-06-14T16:05:00Z" and q["end"] == "2005-06-14T16:25:00Z"


def test_high_precision_epoch_not_rounded_and_evidence_stays_numeric(client):
    body = client.get("/alerts/high-precision").json()
    q = body["loki_query"]
    # window.ts_epoch có phần thập phân -> không hợp lệ -> dùng alerts.ts_epoch, như SQL alert_loki_bounds.
    assert (q["start_epoch"], q["end_epoch"]) == (1118765400, 1118765700)
    # API vẫn trả số JSON (không thành chuỗi "1118765100.00000001").
    assert body["evidence"]["window"]["ts_epoch"] == 1118765100.0
    assert body["evidence"]["score_detail"] == [0.75, 2]
