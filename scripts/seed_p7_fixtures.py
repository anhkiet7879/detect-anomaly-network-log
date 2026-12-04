"""Load the synthetic P7 alert and Loki fixtures into the isolated test stack."""

import json
import os
from urllib.request import Request, urlopen

import psycopg

from scripts.seed_p6_alerts import FIXTURE_START, INSERT_ALERT, build_fixture
from src.alert.alert_factory import AlertFactory, validate_alert

DATABASE = "vnpt_log_p7"
ALERT_ID = "p7-week5-o'clock &1"
WINDOW_START = FIXTURE_START + 10 * 3600
DURATION = 420


def build_detail_fixture():
    alert = AlertFactory(window_duration_sec=DURATION).create_alert(
        alert_id=ALERT_ID,
        ts_epoch=WINDOW_START,
        source="bgl",
        detector="Isolation_Forest",
        alert_type="IF_MULTIVARIATE",
        score=0.92,
        threshold=0.7,
        features={"f_n_logs": 10, "f_n_nodes": 3},
        detector_detail={"top_features": [
            {"name": "f_n_nodes", "value": 3, "train_mean": 1, "train_std": 0.5, "z": 4},
            {"name": "f_n_logs", "value": 10, "train_mean": 7, "train_std": 1, "z": 3},
        ]},
        context={"synthetic_fixture": "p7-week5"},
        total_alerts_gt=2,
        playbook_id="",
        title="[Synthetic P7] Isolation Forest detail fixture",
    )
    valid, errors = validate_alert(alert)
    if not valid:
        raise ValueError(", ".join(errors))
    row = alert.to_db_row()
    row["playbook_id"] = None
    return row


def seed_alerts():
    with psycopg.connect(
        host="127.0.0.1",
        hostaddr="127.0.0.1",
        port=35432,
        dbname=DATABASE,
        user=os.getenv("POSTGRES_USER", "vnpt"),
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    ) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT pg_catalog.current_database()")
        (database,) = cursor.fetchone()
        if database != DATABASE:
            raise SystemExit(f"Refusing to write to {database!r}. Expected {DATABASE!r}.")
        cursor.executemany(INSERT_ALERT, [*build_fixture(), build_detail_fixture()])
        return cursor.rowcount


def seed_logs():
    streams = []
    for source, events in (
        ("bgl", [
            (-1, "before"), (0, "start"), (60, "inside"),
            (DURATION - 1, "last-second"), (DURATION, "end"), (DURATION + 1, "after"),
        ]),
        ("openssh", [(60, "different-source")]),
    ):
        streams.append({
            "stream": {"source": source, "fixture": "p7-week5"},
            "values": [
                [str((WINDOW_START + offset) * 10**9), f"Synthetic P7 {label}"]
                for offset, label in events
            ],
        })
    request = Request(
        "http://127.0.0.1:33100/loki/api/v1/push",
        data=json.dumps({"streams": streams}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=10) as response:
        if response.status != 204:
            raise RuntimeError(f"Unexpected Loki response: {response.status}")

    # Historical entries become queryable once Loki flushes and ships the index.
    flush = Request("http://127.0.0.1:33100/flush", method="POST")
    with urlopen(flush, timeout=10) as response:
        if response.status != 204:
            raise RuntimeError(f"Unexpected Loki flush response: {response.status}")


if __name__ == "__main__":
    print(f"Synthetic alerts inserted into {DATABASE}: {seed_alerts()}")
    seed_logs()
    print("Synthetic boundary logs sent to p7-test Loki. Flush requested.")
