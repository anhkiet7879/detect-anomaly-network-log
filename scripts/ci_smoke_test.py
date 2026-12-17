"""Integration smoke test against a real PostgreSQL 16 instance and FastAPI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import psycopg
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.alert.alert_factory import AlertFactory
from src.service.config import get_settings
from src.service.main import create_app
from src.service.playbooks import get_playbook_provider


def _insert_alert(conn: psycopg.Connection, record: dict) -> None:
    sql = """
        INSERT INTO public.alerts (
            alert_id, ts_epoch, ts_utc, source, detector, alert_type,
            severity, severity_score, score, threshold, title, description,
            evidence, playbook_id, dedup_key, created_at
        )
        VALUES (
            %(alert_id)s, %(ts_epoch)s, %(ts_utc)s, %(source)s, %(detector)s, %(alert_type)s,
            %(severity)s, %(severity_score)s, %(score)s, %(threshold)s, %(title)s, %(description)s,
            %(evidence)s::jsonb, %(playbook_id)s, %(dedup_key)s, %(created_at)s
        )
    """
    payload = {**record, "evidence": json.dumps(record["evidence"])}
    conn.execute(sql, payload)
    conn.commit()


def main() -> int:
    get_settings.cache_clear()
    get_playbook_provider.cache_clear()
    settings = get_settings()

    app = create_app()
    record = AlertFactory().create_alert(
        ts_epoch=1700000100,
        source="bgl",
        detector="rule_fatal",
        alert_type="RULE_FATAL_LOG",
        score=3.0,
        threshold=1.0,
        features={"f_sev_FATAL": 3, "f_n_logs": 120},
        context={"top_nodes": ["R02-M1-N0"], "top_components": ["KERNEL"]},
    ).to_dict()

    assert record["playbook_id"] == "PB-001", f"Unexpected playbook_id: {record['playbook_id']}"
    assert len(record["alert_id"]) <= 64, f"alert_id exceeds VARCHAR(64): {len(record['alert_id'])}"
    alert_id = record["alert_id"]

    with TestClient(app) as client:
        health_resp = client.get("/health")
        assert health_resp.status_code == 200, health_resp.text
        health_body = health_resp.json()
        assert health_body["postgres"] is True, f"Postgres readiness failed: {health_body}"
        assert health_body["status"] in {"ok", "degraded"}

        initial_list = client.get("/alerts")
        assert initial_list.status_code == 200, initial_list.text
        assert "items" in initial_list.json() and "total" in initial_list.json()

        with psycopg.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            dbname=settings.postgres_db,
            user=settings.postgres_user,
            password=settings.postgres_password,
            connect_timeout=5,
        ) as conn:
            try:
                _insert_alert(conn, record)

                list_resp = client.get("/alerts", params={"source": "bgl"})
                assert list_resp.status_code == 200, list_resp.text
                list_body = list_resp.json()
                assert any(item["alert_id"] == alert_id for item in list_body["items"]), list_body

                detail_resp = client.get(f"/alerts/{alert_id}")
                assert detail_resp.status_code == 200, detail_resp.text
                detail_body = detail_resp.json()
                assert detail_body["alert_id"] == alert_id
                assert isinstance(detail_body["evidence"], dict)
                assert detail_body["loki_query"]["logql"] == '{source="bgl"}'
                assert detail_body["playbook"] is not None
                assert detail_body["playbook"]["playbook_id"] == "PB-001"

                patch_resp = client.patch(
                    f"/alerts/{alert_id}/feedback",
                    json={
                        "status": "ACK",
                        "operator_label": "TRUE_POSITIVE",
                        "operator_note": "ci smoke test",
                    },
                )
                assert patch_resp.status_code == 200, patch_resp.text
                patch_body = patch_resp.json()
                assert patch_body["status"] == "ACK"
                assert patch_body["operator_label"] == "TRUE_POSITIVE"
                assert patch_body["reviewed_at"] is not None

                verify_resp = client.get(f"/alerts/{alert_id}")
                assert verify_resp.status_code == 200, verify_resp.text
                verify_body = verify_resp.json()
                assert verify_body["status"] == "ACK"
                assert verify_body["operator_label"] == "TRUE_POSITIVE"
                assert verify_body["operator_note"] == "ci smoke test"
            finally:
                conn.rollback()
                conn.execute("DELETE FROM public.alerts WHERE alert_id = %s", (alert_id,))
                conn.commit()

    print(f"CI PostgreSQL smoke test PASSED (alert_id={alert_id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
