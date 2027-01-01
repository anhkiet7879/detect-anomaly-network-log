"""Exercise the provisioned dashboards against an isolated Compose stack."""

import json
import os
import time
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest

from src.alert.alert_factory import AlertFactory
from src.alert.dedup import AlertDeduplicator
from src.service.alert_links import build_loki_query


@pytest.fixture
def compose_running():
    if os.getenv("P7_COMPOSE_TEST") != "1":
        pytest.skip("Start the isolated P7 Compose stack and set P7_COMPOSE_TEST=1")


def test_grafana_drilldown_for_three_deduplicated_windows(compose_running):
    import psycopg
    import requests

    from scripts.seed_p6_alerts import INSERT_ALERT

    start = (int(time.time()) // 300 - 4) * 300
    end = start + 900
    fixture = f"p7-dedup-{uuid4().hex}"
    factory = AlertFactory()
    windows = [factory.create_alert(
        alert_id=f"{fixture}-{offset}", ts_epoch=start + offset,
        source="bgl", detector="Baseline_ZScore", alert_type="ZSCORE_LOG_VOLUME",
        score=4.5, threshold=3.0, features={"f_n_logs": 300},
    ) for offset in (0, 300, 600)]
    (merged,) = AlertDeduplicator(window_mins=15).deduplicate(windows)
    normal = windows[-1].to_db_row()
    normal_evidence = json.loads(normal["evidence"])
    normal_evidence["window"].update(ts_epoch=start + 540, duration_sec=90000)
    normal["evidence"] = json.dumps(normal_evidence)
    malformed = dict(normal, alert_id=f"{fixture}-invalid", evidence=json.dumps({
        "window": {"ts_epoch": str(start), "duration_sec": "420"},
        "deduplication": {"first_ts_epoch": start, "last_ts_epoch": 10**50},
    }))
    unusable = dict(normal, alert_id=f"{fixture}-unusable", ts_epoch=2**63 - 1, evidence="{}")
    unsupported_evidence = {
        "window": {"ts_epoch": start, "duration_sec": 300},
        "deduplication": {"first_ts_epoch": start, "last_ts_epoch": 253402300499},
    }
    unsupported = dict(normal, alert_id=f"{fixture}-unsupported", evidence=json.dumps(unsupported_evidence))
    upper_utc = dict(normal, alert_id=f"{fixture}-upper-utc", ts_epoch=253402300499,
                     ts_utc="9999-12-31T23:54:59Z", evidence="{}")

    with psycopg.connect(
        host="127.0.0.1", port=int(os.getenv("P7_TEST_POSTGRES_PORT", "35432")),
        dbname=os.getenv("P7_TEST_POSTGRES_DB", "vnpt_log_p7"),
        user=os.getenv("POSTGRES_USER", "vnpt"), password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    ) as db, db.cursor() as cursor:
        cursor.executemany(INSERT_ALERT, [merged.to_db_row(), normal, malformed, unusable, unsupported, upper_utc])

    events = [(-1, "before"), (0, "first"), (300, "second"), (600, "third"),
              (899, "last-second"), (900, "end"), (901, "after")]
    loki = os.getenv("P7_TEST_LOKI_URL", "http://127.0.0.1:33100")
    push = requests.post(f"{loki}/loki/api/v1/push", json={"streams": [
        {"stream": {"source": source, "fixture": fixture}, "values": [
            [str((start + offset) * 10**9), f"{fixture} {label}"] for offset, label in entries
        ]} for source, entries in [("bgl", events), ("openssh", [(300, "different-source")])]
    ]}, timeout=10)
    push.raise_for_status()

    grafana = os.getenv("P7_TEST_GRAFANA_URL", "http://127.0.0.1:33000")
    with requests.Session() as session:
        session.auth = (os.getenv("GRAFANA_ADMIN_USER", "admin"),
                        os.environ["GRAFANA_ADMIN_PASSWORD"])
        p6 = session.get(f"{grafana}/api/dashboards/uid/p6-sample-alerts", timeout=10)
        p6.raise_for_status()
        p7 = session.get(f"{grafana}/api/dashboards/uid/p7-alert-detail", timeout=10)
        p7.raise_for_status()
        p7 = p7.json()["dashboard"]

        def query(target, variables, time_from=start, time_to=end):
            sql = target["rawSql"]
            for name, value in variables.items():
                sql = sql.replace(f"${{{name}:sqlstring}}", "'" + value.replace("'", "''") + "'")
            response = session.post(f"{grafana}/api/ds/query", json={
                "from": str(time_from * 1000), "to": str(time_to * 1000),
                "queries": [dict(target, rawSql=sql)],
            }, timeout=10)
            response.raise_for_status()
            result = response.json()["results"][target["refId"]]
            assert not result.get("error"), result
            (frame,) = result["frames"]
            return dict(zip((field["name"] for field in frame["schema"]["fields"]),
                            frame["data"]["values"]))

        p6_table = next(panel for panel in p6.json()["dashboard"]["panels"] if panel["id"] == 1)
        p6_target = p6_table["targets"][0]
        overview = query(p6_target, {"source": "bgl", "severity": merged.severity})
        urls = dict(zip(overview["alert_id"], overview["detail_url"]))
        drilldown = urlsplit(urls[merged.alert_id])
        assert drilldown.path == "/d/p7-alert-detail"
        assert parse_qs(drilldown.query) == {
            "var-alert_id": [merged.alert_id], "from": [str(start * 1000)], "to": [str(end * 1000)],
        }
        assert session.get(grafana + urls[merged.alert_id], timeout=10).status_code == 200

        targets = {panel["id"]: panel["targets"][0] for panel in p7["panels"]}
        alert_var = {"alert_id": merged.alert_id}
        summary = query(targets[1], alert_var)
        assert summary["alert_id"] == [merged.alert_id]
        assert summary["playbook_id"] == [merged.playbook_id]
        (explore_url,) = summary["loki_url"]
        explore = urlsplit(explore_url)
        assert explore.path == "/explore"
        (panes,) = parse_qs(explore.query)["panes"]
        pane = json.loads(panes)["alert"]
        assert pane["datasource"] == "vnpt-loki"
        assert pane["range"] == {"from": str(start * 1000), "to": str(end * 1000)}
        merged_query = build_loki_query(merged.to_dict())
        assert (merged_query["start_epoch"], merged_query["end_epoch"]) == (start, end)
        assert session.get(grafana + explore_url, timeout=10).status_code == 200

        (annotation,) = p7["annotations"]["list"]
        region = query(annotation["target"], alert_var, start + 600, end)
        assert (region["time"], region["timeend"]) == ([start * 1000], [end * 1000])
        assert query(targets[2], alert_var)["Time"] == [start * 1000, end * 1000]

        evidence = query(targets[3], alert_var)
        content = dict(zip(evidence["block"], evidence["content"]))["deduplication"]
        assert json.loads(content) == merged.evidence["deduplication"]

        overview = query(p6_target, {"source": "bgl", "severity": normal["severity"]})
        urls = dict(zip(overview["alert_id"], overview["detail_url"]))
        normal_query = build_loki_query(dict(normal, evidence=normal_evidence))
        normal_bounds = (start + 540, start + 540 + 90000)
        assert (normal_query["start_epoch"], normal_query["end_epoch"]) == normal_bounds
        for row, bounds in ((normal, normal_bounds), (malformed, (start + 600, end))):
            expected_range = {"from": str(bounds[0] * 1000), "to": str(bounds[1] * 1000)}
            detail_params = parse_qs(urlsplit(urls[row["alert_id"]]).query)
            assert detail_params == {"var-alert_id": [row["alert_id"]],
                                     **{key: [value] for key, value in expected_range.items()}}
            single = query(targets[1], {"alert_id": row["alert_id"]})
            single_panes = parse_qs(urlsplit(single["loki_url"][0]).query)["panes"][0]
            assert json.loads(single_panes)["alert"]["range"] == expected_range

        detail_url = urlsplit(urls[unsupported["alert_id"]])
        assert detail_url.path == "/d/p7-alert-detail"
        assert parse_qs(detail_url.query) == {"var-alert_id": [unsupported["alert_id"]]}
        for alert in (unsupported, upper_utc):
            alert_var = {"alert_id": alert["alert_id"]}
            summary = query(targets[1], alert_var)
            assert summary["alert_id"] == [alert["alert_id"]]
            assert summary["loki_url"] == [None]
        evidence = query(targets[3], {"alert_id": unsupported["alert_id"]})
        assert {block: json.loads(content) for block, content in
                zip(evidence["block"], evidence["content"])} == unsupported_evidence

        invalid_summary = query(targets[1], {"alert_id": unusable["alert_id"]})
        assert invalid_summary["time"] == [None]
        assert invalid_summary["loki_url"] == [None]

        expr = pane["queries"][0]["expr"]
        assert expr == '{source="bgl"}'
        logs = session.get(f"{grafana}/api/datasources/proxy/uid/vnpt-loki/loki/api/v1/query_range",
                           params={"query": expr + f' |= "{fixture}"',
                                   "start": int(pane["range"]["from"]) * 10**6,
                                   "end": int(pane["range"]["to"]) * 10**6}, timeout=15)
        logs.raise_for_status()
        lines = {line for stream in logs.json()["data"]["result"] for _, line in stream["values"]}
        assert lines == {f"{fixture} {label}" for label in ("first", "second", "third", "last-second")}

        p8 = session.get(f"{grafana}/api/dashboards/uid/p8-log-exploration", timeout=10)
        p8.raise_for_status()
        dashboard = p8.json()["dashboard"]
        target = dashboard["panels"][0]["targets"][0]
        assert target["datasource"]["uid"] == "vnpt-loki"
        assert target["expr"] == "${logql:raw}"
        assert target["maxLines"] == 500
        search = f'{{source="bgl", fixture="{fixture}"}} |= "second"'
        response = session.get(
            f"{grafana}/api/datasources/proxy/uid/vnpt-loki/loki/api/v1/query_range",
            params={"query": search, "start": start * 10**9, "end": end * 10**9,
                    "limit": target["maxLines"]}, timeout=15,
        )
        response.raise_for_status()
        found = {line for stream in response.json()["data"]["result"] for _, line in stream["values"]}
        assert found == {f"{fixture} second", f"{fixture} last-second"}

        query_url = f"{grafana}/api/datasources/proxy/uid/vnpt-loki/loki/api/v1/query_range"
        params = {"start": start * 10**9, "end": end * 10**9, "limit": target["maxLines"]}
        empty = session.get(query_url, params={**params, "query": search + ' |= "no-match"'}, timeout=15)
        empty.raise_for_status()
        assert empty.json()["data"]["result"] == []
        invalid = session.get(query_url, params={**params, "query": "{source="}, timeout=15)
        assert invalid.status_code == 400
        # Loki 2.9.2 diagnostic text; revisit this assertion when upgrading Loki.
        assert "parse error" in invalid.text.lower()


@pytest.mark.parametrize(("evidence", "expected"), [
    pytest.param({}, (1118765700, 1118766000), id="no-evidence"),
    pytest.param({"deduplication": {"last_ts_epoch": 1118766000}},
                 (1118765700, 1118766000), id="missing-first"),
    pytest.param({"deduplication": {"first_ts_epoch": 1118765100}},
                 (1118765700, 1118766000), id="missing-last"),
    pytest.param({"deduplication": {"first_ts_epoch": 1118766000, "last_ts_epoch": 1118765100}},
                 (1118765700, 1118766000), id="reversed"),
    pytest.param({"deduplication": {"first_ts_epoch": 1118765100.5, "last_ts_epoch": 1118766000}},
                 (1118765700, 1118766000), id="fractional-epoch"),
    pytest.param({"deduplication": {"first_ts_epoch": 10**50, "last_ts_epoch": 10**50}},
                 (1118765700, 1118766000), id="timestamp-out-of-range"),
    # The full range fits the UTC calendar, but neither endpoint fits Loki's int64 nanoseconds.
    pytest.param({"deduplication": {"first_ts_epoch": 253402300499, "last_ts_epoch": 253402300499},
                  "window": {"ts_epoch": 253402300499, "duration_sec": 300}},
                 (None, None), id="upper-utc-bound"),
    pytest.param({"deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 253402300799}},
                 (None, None), id="incident-end-out-of-range"),
    pytest.param({"deduplication": {"first_ts_epoch": -9223372037, "last_ts_epoch": 1118765700}},
                 (None, None), id="incident-start-one-second-below-loki"),
    pytest.param({"deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 9223371737}},
                 (None, None), id="incident-end-one-second-above-loki"),
    pytest.param({"window": {"duration_sec": "420"},
                  "deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 1118766300}},
                 (1118765100, 1118766600), id="string-duration-on-valid-incident"),
    pytest.param({"deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 1118766300}},
                 (1118765100, 1118766600), id="25-minute-incident-middle-representative"),
    pytest.param({"window": {"ts_epoch": 1118764800, "duration_sec": 300},
                  "deduplication": {"first_ts_epoch": 1118765100, "last_ts_epoch": 1118766300}},
                 (1118764800, 1118766600), id="union-with-representative"),
])
def test_postgres_loki_bounds_as_readonly_grafana_user(compose_running, evidence, expected):
    assert postgres_loki_bounds(1118765700, evidence) == expected


@pytest.mark.parametrize(("epoch", "expected"), [
    pytest.param(-9223372036, (-9223372036, -9223371736), id="lower-loki-bound"),
    pytest.param(-9223372037, (None, None), id="lower-loki-bound-minus-one"),
    pytest.param(9223371736, (9223371736, 9223372036), id="upper-loki-bound"),
    pytest.param(9223371737, (None, None), id="upper-loki-bound-plus-one"),
    pytest.param(-(2**63), (None, None), id="min-bigint"),
    pytest.param(2**63 - 1, (None, None), id="max-bigint"),
])
def test_postgres_loki_whole_second_limits(compose_running, epoch, expected):
    assert postgres_loki_bounds(epoch, {}) == expected


def postgres_loki_bounds(epoch, evidence):
    import psycopg
    from psycopg.types.json import Jsonb

    with psycopg.connect(
        host="127.0.0.1", port=int(os.getenv("P7_TEST_POSTGRES_PORT", "35432")),
        dbname=os.getenv("P7_TEST_POSTGRES_DB", "vnpt_log_p7"), user="p7_grafana",
        password=os.environ["P7_GRAFANA_DB_PASSWORD"], connect_timeout=5,
    ) as db:
        return db.execute("SELECT * FROM public.alert_loki_bounds(%s, %s)",
                          (epoch, Jsonb(evidence))).fetchone()
