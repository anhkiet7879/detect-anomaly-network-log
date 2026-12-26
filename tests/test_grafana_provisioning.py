"""P12 contract for portable Grafana file provisioning (Grafana 11.5.2)."""

import json
import os
import re
from pathlib import Path, PurePosixPath

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
GRAFANA = ROOT / "config/grafana"
DASHBOARDS = {
    "p6-sample-alerts": (set(range(1, 10)), "vnpt-postgres", ["source", "severity"], "now-24h"),
    "p7-alert-detail": (set(range(1, 5)), "vnpt-postgres", ["alert_id"], "now-24h"),
    "p8-log-exploration": ({1}, "vnpt-loki", ["logql"], "now-1h"),
}
DATASOURCES = {
    "vnpt-postgres": "grafana-postgresql-datasource",
    "vnpt-loki": "loki",
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        assert key not in result, f"Duplicate JSON key: {key}"
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def load_dashboard(uid):
    path = GRAFANA / "dashboards" / f"{uid}.json"
    return json.loads(path.read_text(encoding="utf-8"),
                      object_pairs_hook=unique_object, parse_constant=reject_constant)


def walk_objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_objects(child)


def test_dashboard_inventory():
    assert {p.stem for p in (GRAFANA / "dashboards").rglob("*.json")} == set(DASHBOARDS)
    assert len(list((GRAFANA / "dashboards").rglob("*.json"))) == len(DASHBOARDS)


@pytest.mark.parametrize("uid", DASHBOARDS)
def test_portable_dashboard_contract(uid):
    panel_ids, datasource, variables, time_from = DASHBOARDS[uid]
    dashboard = load_dashboard(uid)

    assert dashboard["uid"] == uid
    assert dashboard["title"]
    assert dashboard["schemaVersion"] == 40
    assert dashboard.get("id") is None
    assert dashboard["timezone"] == "utc"
    assert dashboard["time"] == {"from": time_from, "to": "now"}
    assert not {"__inputs", "__requires", "dashboard", "overwrite"} & dashboard.keys()
    panels = dashboard["panels"]
    assert len(panels) == len(panel_ids)
    assert {panel["id"] for panel in panels} == panel_ids
    assert [variable["name"] for variable in dashboard["templating"]["list"]] == variables
    for panel in panels:
        assert panel["datasource"]["uid"] == datasource
        assert panel["targets"]
        for target in panel["targets"]:
            assert target["datasource"]["uid"] == datasource
            query_key = "rawSql" if datasource == "vnpt-postgres" else "expr"
            assert target[query_key]

    for obj in walk_objects(dashboard):
        assert not {"password", "securejsondata", "securejsonfields"} & {key.lower() for key in obj}
        if "url" in obj:
            assert obj["url"].startswith(("/", "${__data.fields["))
        if "datasource" in obj:
            ref = obj["datasource"]
            assert ref["uid"] in DATASOURCES
            assert ref["type"] == DATASOURCES[ref["uid"]]

    # Provisioned dashboards use relative navigation and datasource UIDs.
    content = json.dumps(dashboard, ensure_ascii=False)
    assert not re.search(
        r"https?://|localhost|(?:\d{1,3}\.){3}\d{1,3}|\b(?:postgres|loki|grafana|api):\d{2,5}\b|\$\{DS_[^}]+\}",
        content, re.I,
    )


def test_grafana_waits_for_read_only_p11_preflight():
    services = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]
    preflight = services["grafana-preflight"]
    grafana = services["grafana"]
    assert grafana["depends_on"]["grafana-preflight"]["condition"] == "service_completed_successfully"
    assert preflight["depends_on"]["postgres"]["condition"] == "service_healthy"
    for pg_key, grafana_key in (
        ("PGUSER", "POSTGRES_USER"), ("PGDATABASE", "POSTGRES_DB"), ("PGPASSWORD", "POSTGRES_PASSWORD"),
    ):
        assert preflight["environment"][pg_key] == grafana["environment"][grafana_key]
    assert all(mount.endswith(":ro") for mount in preflight["volumes"])
    assert "./config/grafana/dashboards/p6-sample-alerts.json:/p11/p6.json:ro" in preflight["volumes"]


def test_providers_and_datasources_match_read_only_compose_mounts():
    config = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    mounts = config["services"]["grafana"]["volumes"]
    datasource_path = GRAFANA / "datasources.yaml"
    datasource_config = yaml.safe_load(datasource_path.read_text(encoding="utf-8"))
    datasources = datasource_config["datasources"]
    assert len(datasources) == len(DATASOURCES)
    assert {source["uid"]: source["type"] for source in datasources} == {
        "vnpt-postgres": "postgres", "vnpt-loki": "loki",
    }
    assert "./config/grafana/datasources.yaml:/etc/grafana/provisioning/datasources/vnpt.yaml:ro" in mounts

    provided = []
    mount_parts = [mount.split(":") for mount in mounts]
    provider_dir = GRAFANA / "provisioning/dashboards"
    for path in sorted([*provider_dir.glob("*.yaml"), *provider_dir.glob("*.yml")]):
        provider_config = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert provider_config["apiVersion"] == 1
        assert len(provider_config["providers"]) == 1
        provider = provider_config["providers"][0]
        assert provider["type"] == "file"
        assert provider["orgId"] == 1
        assert provider["allowUiUpdates"] is False
        source = "./" + path.relative_to(ROOT).as_posix()
        target = f"/etc/grafana/provisioning/dashboards/{path.name}"
        assert f"{source}:{target}:ro" in mounts

        directory = PurePosixPath(provider["options"]["path"])
        bindings = [parts for parts in mount_parts
                    if len(parts) == 3 and PurePosixPath(parts[1]).parent == directory]
        assert len(bindings) == 1
        source, target, mode = bindings[0]
        uid = PurePosixPath(target).stem
        assert source == f"./config/grafana/dashboards/{uid}.json"
        assert target == str(directory / f"{uid}.json")
        assert mode == "ro"
        provided.append(uid)
    assert sorted(provided) == sorted(DASHBOARDS)


def assert_source_fields(expected, actual, path="dashboard"):
    """Compare authored fields, allowing Grafana to supply additional defaults."""
    if isinstance(expected, dict):
        assert isinstance(actual, dict), path
        for key, value in expected.items():
            assert key in actual, f"{path}.{key} missing"
            assert_source_fields(value, actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list) and len(actual) == len(expected), path
        for index, (value, observed) in enumerate(zip(expected, actual)):
            assert_source_fields(value, observed, f"{path}[{index}]")
    else:
        assert actual == expected, path


@pytest.fixture(scope="module")
def grafana_api():
    if os.getenv("P12_COMPOSE_TEST") != "1":
        pytest.skip("Start an isolated P12 stack and set P12_COMPOSE_TEST=1")
    import requests

    url = os.environ["P12_TEST_GRAFANA_URL"].rstrip("/")
    with requests.Session() as session:
        session.auth = (os.environ["GRAFANA_ADMIN_USER"], os.environ["GRAFANA_ADMIN_PASSWORD"])

        def get(path):
            response = session.get(url + path, timeout=10)
            response.raise_for_status()
            return response.json()

        yield get


def test_live_dashboard_inventory_and_datasources(grafana_api):
    """Only run against an isolated provisioned stack, not a customized Grafana."""
    dashboards = grafana_api("/api/search?type=dash-db")
    assert sorted(item["uid"] for item in dashboards) == sorted(DASHBOARDS)
    datasources = grafana_api("/api/datasources")
    assert sorted(item["uid"] for item in datasources) == sorted(DATASOURCES)
    for uid in DATASOURCES:
        assert grafana_api(f"/api/datasources/uid/{uid}/health")["status"] == "OK"


@pytest.mark.parametrize("uid", DASHBOARDS)
def test_live_provisioned_json_contract(grafana_api, uid):
    result = grafana_api(f"/api/dashboards/uid/{uid}")
    assert result["meta"]["provisioned"] is True
    source = load_dashboard(uid)
    actual = result["dashboard"]
    # Numeric id and version belong to the Grafana database.
    for key, value in source.items():
        if key not in {"id", "version"}:
            assert_source_fields(value, actual[key], key)
