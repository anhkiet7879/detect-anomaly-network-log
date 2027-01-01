"""P6 dashboard checks with the synthetic fixture on an isolated Grafana stack."""

import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest


DASHBOARD = Path(__file__).resolve().parents[1] / "config/grafana/dashboards/p6-sample-alerts.json"
START = int(datetime(2026, 11, 29, tzinfo=timezone.utc).timestamp())
END = START + 10 * 3600
SEVERITIES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
FILTERS = (
    "a.ts_epoch >= $__unixEpochFrom()",
    "a.ts_epoch < $__unixEpochTo()",
    "COALESCE(a.source = ANY (ARRAY[${source:sqlstring}]::text[]), TRUE)",
    "COALESCE(a.severity = ANY (ARRAY[${severity:sqlstring}]::text[]), TRUE)",
)


def build_overview_fixture():
    from scripts.seed_p6_alerts import SCENARIOS
    from src.alert.alert_factory import AlertFactory

    factory = AlertFactory()
    epochs = [START + index // 2 * 300 for index in range(240)]
    epochs.extend((START - 1, END))
    rows = []
    for index, epoch in enumerate(epochs):
        source, name, alert_type, _, score, threshold = SCENARIOS[index % len(SCENARIOS)]
        rows.append(factory.create_alert(
            alert_id=f"p6-overview-{index + 1:03d}", ts_epoch=epoch, source=source,
            detector=name, alert_type=alert_type, score=score, threshold=threshold,
            severity_override=SEVERITIES[(index // 4) % len(SEVERITIES)],
            features={"f_n_logs": 100 + index},
            context={"synthetic_fixture": "p6-overview"},
            created_at="2026-11-29T00:00:00Z",
        ).to_db_row())
    return rows


def test_dashboard_keeps_utc_filters_and_table_drilldown():
    dashboard = json.loads(DASHBOARD.read_text(encoding="utf-8"))
    assert dashboard["uid"] == "p6-sample-alerts"
    assert dashboard["timezone"] == "utc"
    assert len(dashboard["panels"]) == 9
    assert [variable["allValue"] for variable in dashboard["templating"]["list"]] == ["NULL", "NULL"]
    for panel in dashboard["panels"]:
        target = panel["targets"][0]
        assert panel["datasource"]["uid"] == target["datasource"]["uid"] == "vnpt-postgres"
        if panel["id"] == 9:
            # Metric completeness is independent of alert severity.
            assert "public.metric_windows" in target["rawSql"]
            assert "${severity:sqlstring}" not in target["rawSql"]
            continue
        assert all(predicate in target["rawSql"] for predicate in FILTERS)
        assert ("LIMIT 200" in target["rawSql"]) == (panel["id"] == 1)
    table_sql = next(panel["targets"][0]["rawSql"] for panel in dashboard["panels"] if panel["id"] == 1)
    assert "ORDER BY a.ts_epoch DESC, a.alert_id DESC" in table_sql
    assert "/d/p7-alert-detail?var-alert_id=" in table_sql
    assert "public.alert_loki_bounds" in table_sql


@pytest.fixture(scope="module")
def live_dashboard():
    if os.getenv("P6_OVERVIEW_TEST") != "1":
        pytest.skip("Set P6_OVERVIEW_TEST=1 with the fixture on the isolated acceptance stack")
    import psycopg
    import requests
    from psycopg.rows import dict_row

    grafana = "http://127.0.0.1:" + os.environ["P6_TEST_GRAFANA_PORT"]
    with requests.Session() as http, psycopg.connect(
        host="127.0.0.1", port=int(os.environ["P6_TEST_POSTGRES_PORT"]),
        dbname=os.getenv("P6_TEST_POSTGRES_DB", "vnpt_log_p7"),
        user="p7_grafana", password=os.environ["P7_GRAFANA_DB_PASSWORD"],
        connect_timeout=5, row_factory=dict_row,
    ) as db:
        http.auth = (os.environ["GRAFANA_ADMIN_USER"], os.environ["GRAFANA_ADMIN_PASSWORD"])
        response = http.get(grafana + "/api/dashboards/uid/p6-sample-alerts", timeout=10)
        response.raise_for_status()
        panels = {panel["id"]: panel for panel in response.json()["dashboard"]["panels"]}
        assert len(panels) == 9
        assert db.execute("SELECT count(*) AS n FROM public.alerts WHERE alert_id LIKE 'p6-overview-%'").fetchone()["n"] == 242
        yield db, http, grafana, panels


def format_selection(values):
    # Mirrors Grafana's sqlstring interpolation and configured custom All value.
    return ",".join("'" + value.replace("'", "''") + "'" for value in values) if values else "NULL"


def query_panel(http, grafana, panel, start, end, sources, severities):
    target = dict(panel["targets"][0])
    sql = target["rawSql"]
    target["rawSql"] = sql.replace("${source:sqlstring}", format_selection(sources)).replace(
        "${severity:sqlstring}", format_selection(severities))
    response = http.post(grafana + "/api/ds/query", json={
        "from": str(start * 1000), "to": str(end * 1000), "queries": [target],
    }, timeout=10)
    response.raise_for_status()
    result = response.json()["results"][target["refId"]]
    assert not result.get("error"), result
    rows = []
    for frame in result.get("frames", []):
        fields = [field["name"] for field in frame["schema"]["fields"]]
        rows.extend(dict(zip(fields, row)) for row in zip(*frame["data"]["values"]))
    return rows


@pytest.mark.parametrize(("start", "end", "sources", "severities", "total"), [
    pytest.param(START, END, None, None, 240, id="all-over-table-limit"),
    pytest.param(START, END, ["bgl"], None, 120, id="single-source"),
    pytest.param(START, END, None, ["CRITICAL"], 60, id="single-severity"),
    pytest.param(START, END, ["bgl", "openssh"], ["LOW", "HIGH"], 120, id="multi-values"),
    pytest.param(START, START + 1, None, None, 2, id="inclusive-start-exclusive-end"),
    pytest.param(START - 3600, START - 1800, None, None, 0, id="empty"),
])
def test_all_panels_match_postgresql(live_dashboard, start, end, sources, severities, total):
    db, http, grafana, panels = live_dashboard
    expected = db.execute("""
        SELECT alert_id, ts_epoch, detector, severity, status
        FROM public.alerts
        WHERE ts_epoch >= %(start)s AND ts_epoch < %(end)s
          AND (%(sources)s::text[] IS NULL OR source = ANY (%(sources)s::text[]))
          AND (%(severities)s::text[] IS NULL OR severity = ANY (%(severities)s::text[]))
        ORDER BY ts_epoch DESC, alert_id DESC
    """, dict(start=start, end=end, sources=sources, severities=severities)).fetchall()
    assert len(expected) == total
    result = {panel_id: query_panel(http, grafana, panel, start, end, sources, severities)
              for panel_id, panel in panels.items() if panel_id != 9}

    status_counts = Counter(row["status"] for row in expected)
    severity_counts = Counter(row["severity"] for row in expected)
    for panel_id, count in ((2, total), (3, status_counts["OPEN"]),
                            (4, severity_counts["HIGH"]), (5, severity_counts["CRITICAL"])):
        assert result[panel_id] == [{"Cảnh báo": count}]
    assert result[7] == [{severity: severity_counts[severity] for severity in SEVERITIES}]
    assert {row["Detector"]: row["Cảnh báo"] for row in result[8]} == Counter(
        row["detector"] for row in expected)
    assert {row.get("Time", row.get("time")): row["Cảnh báo"] for row in result[6]} == Counter(
        row["ts_epoch"] // 300 * 300_000 for row in expected)
    assert [row["alert_id"] for row in result[1]] == [row["alert_id"] for row in expected[:200]]
    assert sum(result[7][0].values()) == total


def test_historical_alert_drilldown_with_relative_p7_default(live_dashboard):
    _, http, grafana, panels = live_dashboard
    row = query_panel(http, grafana, panels[1], START, END, ["bgl"], None)[0]
    detail = urlsplit(row["detail_url"])
    params = parse_qs(detail.query)
    assert detail.path == "/d/p7-alert-detail"
    assert params["var-alert_id"] == [row["alert_id"]]
    start, end = int(params["from"][0]) // 1000, int(params["to"][0]) // 1000
    assert START <= start < end <= END
    http.get(grafana + row["detail_url"], timeout=10).raise_for_status()

    response = http.get(grafana + "/api/dashboards/uid/p7-alert-detail", timeout=10)
    response.raise_for_status()
    dashboard = response.json()["dashboard"]
    assert dashboard["time"] == {"from": "now-24h", "to": "now"}
    panel = next(panel for panel in dashboard["panels"] if panel["id"] == 1)
    target = dict(panel["targets"][0])
    target["rawSql"] = target["rawSql"].replace(
        "${alert_id:sqlstring}", format_selection([row["alert_id"]]))
    summary = query_panel(http, grafana, {"targets": [target]}, start, end, None, None)
    assert len(summary) == 1
    assert summary[0]["alert_id"] == row["alert_id"]
    assert summary[0]["source"] == "bgl"


def test_ack_updates_open_kpi_and_table(live_dashboard):
    import psycopg

    _, http, grafana, panels = live_dashboard
    alert_id = "p6-overview-240"

    def panel_rows(panel_id):
        return query_panel(http, grafana, panels[panel_id], START, END, None, None)

    def alert_status():
        return next(row["status"] for row in panel_rows(1) if row["alert_id"] == alert_id)

    assert alert_status() == "OPEN"
    opened = panel_rows(3)[0]["Cảnh báo"]
    with psycopg.connect(
        host="127.0.0.1", port=int(os.environ["P6_TEST_POSTGRES_PORT"]),
        dbname=os.getenv("P6_TEST_POSTGRES_DB", "vnpt_log_p7"),
        user=os.environ["POSTGRES_USER"], password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5, autocommit=True,
    ) as db:
        update = """
            UPDATE public.alerts SET status = %s
            WHERE alert_id = %s AND status = %s
              AND evidence #>> '{context,synthetic_fixture}' = 'p6-overview'
        """
        assert db.execute(update, ("ACK", alert_id, "OPEN")).rowcount == 1
        try:
            assert alert_status() == "ACK"
            assert panel_rows(3) == [{"Cảnh báo": opened - 1}]
            assert panel_rows(2) == [{"Cảnh báo": 240}]
        finally:
            assert db.execute(update, ("OPEN", alert_id, "ACK")).rowcount == 1
