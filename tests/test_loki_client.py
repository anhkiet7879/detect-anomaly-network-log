import json

import pandas as pd
import pytest
import requests

from src.loki.loki_client import LokiClient, build_payload, build_streams


def _logs():
    return pd.DataFrame(
        [
            {
                "line_no": 2,
                "source": "bgl",
                "ts_epoch": 200,
                "node": "node-b",
                "component": "KERNEL",
                "severity_raw": "FATAL",
                "message": 'quote " and snow 雪',
                "gt_alert_type": "SECRET_LABEL",
                "gt_is_alert": 1,
            },
            {
                "line_no": 1,
                "source": "bgl",
                "ts_epoch": 100,
                "node": "node-a",
                "component": "KERNEL",
                "severity_raw": "FATAL",
                "message": "",
                "gt_alert_type": "SECRET_LABEL",
                "gt_is_alert": 1,
            },
            {
                "line_no": 3,
                "source": "bgl",
                "ts_epoch": 100,
                "node": "node-c",
                "component": "APP",
                "severity_raw": "INFO",
                "message": "normal",
                "gt_alert_type": "NORMAL",
                "gt_is_alert": 0,
            },
        ]
    )


def test_build_streams_groups_by_three_labels_and_sorts_values():
    streams = build_streams(_logs())

    assert len(streams) == 2
    assert all(set(item["stream"]) == {"source", "severity", "component"} for item in streams)
    fatal = next(item for item in streams if item["stream"]["severity"] == "FATAL")
    assert len(fatal["values"]) == 2
    assert [value[0] for value in fatal["values"]] == ["100000000000", "200000000000"]
    assert all(isinstance(value[0], str) for item in streams for value in item["values"])

    records = [json.loads(value[1]) for item in streams for value in item["values"]]
    assert all(not any("gt_" in key for key in record) for record in records)
    assert any(record["message"] == "" for record in records)
    assert any(record["message"] == 'quote " and snow 雪' for record in records)
    assert any("雪" in value[1] for item in streams for value in item["values"])


def test_build_payload_wraps_streams():
    assert build_payload(_logs()) == {"streams": build_streams(_logs())}


def test_build_streams_rejects_missing_column():
    with pytest.raises(ValueError, match="Thiếu cột bắt buộc.*message"):
        build_streams(_logs().drop(columns="message"))


@pytest.mark.parametrize("value", ["not-a-number", float("nan"), float("inf"), 1.5])
def test_build_streams_rejects_invalid_epoch(value):
    df = _logs()
    df["ts_epoch"] = df["ts_epoch"].astype(object)
    df.loc[0, "ts_epoch"] = value
    with pytest.raises(ValueError, match="ts_epoch"):
        build_streams(df)


def test_push_retries_429_then_accepts_204(monkeypatch):
    statuses = [429, 204]

    class Response:
        def __init__(self, status_code, text=""):
            self.status_code = status_code
            self.text = text

    calls = []

    def fake_post(url, json, timeout):
        calls.append((url, json, timeout))
        return Response(statuses.pop(0))

    sleeps = []
    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.setattr("src.loki.loki_client.time.sleep", sleeps.append)

    client = LokiClient(max_retries=2)
    assert client.push(_logs()) == 3
    assert len(calls) == 2
    assert sleeps == [0.5]
    assert calls[0][1] == build_payload(_logs())


def test_push_raises_with_loki_response_for_other_4xx(monkeypatch):
    class Response:
        status_code = 400
        text = "invalid labels from Loki"

    monkeypatch.setattr(requests, "post", lambda *args, **kwargs: Response())
    client = LokiClient()

    with pytest.raises(requests.HTTPError, match="invalid labels from Loki"):
        client.push(_logs())


def test_query_range_sends_epoch_nanoseconds(monkeypatch):
    class Response:
        ok = True

        @staticmethod
        def json():
            return {"status": "success"}

    captured = {}

    def fake_get(url, params, timeout):
        captured.update(url=url, params=params, timeout=timeout)
        return Response()

    monkeypatch.setattr(requests, "get", fake_get)
    client = LokiClient()

    assert client.query_range('{source="bgl"}', 100, 200, limit=9, step=1) == {"status": "success"}
    assert captured["url"].endswith("/loki/api/v1/query_range")
    assert captured["params"]["start"] == "100000000000"
    assert captured["params"]["end"] == "200000000000"
    assert captured["params"]["step"] == 1


def test_query_instant_sends_epoch_nanoseconds(monkeypatch):
    class Response:
        ok = True

        @staticmethod
        def json():
            return {"status": "success"}

    captured = {}

    def fake_get(url, params, timeout):
        captured.update(url=url, params=params, timeout=timeout)
        return Response()

    monkeypatch.setattr(requests, "get", fake_get)
    client = LokiClient()

    assert client.query_instant('{source="bgl"}', 123, limit=50) == {"status": "success"}
    assert captured["url"].endswith("/loki/api/v1/query")
    assert captured["params"]["time"] == "123000000000"
    assert captured["params"]["limit"] == 50


def test_flush_posts_to_flush_endpoint(monkeypatch):
    calls = []

    class Resp:
        ok = True
        status_code = 204
        text = ""

    def fake_post(url, **kwargs):
        calls.append(url)
        return Resp()

    monkeypatch.setattr("src.loki.loki_client.requests.post", fake_post)
    from src.loki.loki_client import LokiClient
    assert LokiClient("http://loki:3100/").flush() == 204
    assert calls == ["http://loki:3100/flush"]
