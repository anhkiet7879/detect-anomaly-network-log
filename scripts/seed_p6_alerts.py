"""Seed synthetic K3 alerts in the isolated P6 database."""

import os
from datetime import datetime, timezone

import psycopg

from src.alert.alert_factory import AlertFactory, validate_alert

TARGET_DATABASE = "vnpt_log_p6"
FIXTURE_START = int(datetime(2026, 11, 30, tzinfo=timezone.utc).timestamp())
FIXTURE_COUNT = 240
SCENARIOS = (
    ("bgl", "Rule_FATAL", "RULE_FATAL_LOG", "CRITICAL", 3.0, 1.0),
    ("openssh", "Rule_FATAL", "RULE_FATAL_LOG", "CRITICAL", 2.0, 1.0),
    ("bgl", "Baseline_ZScore", "ZSCORE_LOG_VOLUME", "MEDIUM", 4.5, 3.0),
    ("openssh", "Baseline_ZScore", "ZSCORE_LOG_VOLUME", "MEDIUM", 3.5, 3.0),
)

INSERT_ALERT = """
INSERT INTO public.alerts (
    alert_id, ts_epoch, ts_utc, source, detector, alert_type, severity,
    severity_score, score, threshold, title, description, evidence,
    playbook_id, dedup_key, created_at
) VALUES (
    %(alert_id)s, %(ts_epoch)s, %(ts_utc)s, %(source)s, %(detector)s,
    %(alert_type)s, %(severity)s, %(severity_score)s, %(score)s, %(threshold)s,
    %(title)s, %(description)s, %(evidence)s::jsonb, %(playbook_id)s,
    %(dedup_key)s, %(created_at)s::timestamptz
)
ON CONFLICT (alert_id) DO NOTHING
"""


def build_fixture():
    factory = AlertFactory()
    rows = []
    for index in range(FIXTURE_COUNT):
        source, detector, alert_type, severity, score, threshold = SCENARIOS[index % len(SCENARIOS)]
        alert = factory.create_alert(
            ts_epoch=FIXTURE_START + (index // 2) * 300,
            source=source,
            detector=detector,
            alert_type=alert_type,
            score=score,
            threshold=threshold,
            severity_override=severity,
            features={"f_n_logs": 100 + index},
            context={"synthetic_fixture": "p6-week5"},
            alert_id=f"p6-week5-{index + 1:03d}",
            created_at="2026-11-30T00:00:00Z",
            title=f"[Synthetic P6] {source} {alert_type} #{index + 1:03d}",
            description="Synthetic fixture for Grafana validation. No experimental result.",
        )
        valid, errors = validate_alert(alert)
        if not valid:
            raise ValueError(f"{alert.alert_id}: {', '.join(errors)}")
        rows.append(alert.to_db_row())
    return rows


def seed_fixture(connection, rows):
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_catalog.current_database()")
        (database,) = cursor.fetchone()
        if database != TARGET_DATABASE:
            raise SystemExit(f"Refusing to seed database {database!r}. Expected {TARGET_DATABASE!r}.")
        cursor.executemany(INSERT_ALERT, rows)
        return cursor.rowcount


def main():
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise SystemExit("Set POSTGRES_PASSWORD to the password of the P6 PostgreSQL account.")
    rows = build_fixture()
    with psycopg.connect(
        host="127.0.0.1",
        hostaddr="127.0.0.1",
        port=25432,
        dbname=TARGET_DATABASE,
        user=os.getenv("POSTGRES_USER", "vnpt"),
        password=password,
        connect_timeout=5,
    ) as connection:
        inserted = seed_fixture(connection, rows)
    print(f"P6 synthetic fixture: {inserted} inserted, {len(rows) - inserted} already present.")


if __name__ == "__main__":
    main()
