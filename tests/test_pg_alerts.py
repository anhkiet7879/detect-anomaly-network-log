"""Storage contracts with a psycopg-style cursor and no database."""

import json
from contextlib import nullcontext
from datetime import datetime
from unittest.mock import patch

import pandas as pd
import pytest

from src import storage
from src.alert.alert_factory import ALERT_SCHEMA_FIELDS, AlertFactory


class Connection:
    def __init__(self, result=None, counts=()):
        self.result = result
        self.counts = iter(counts)
        self.calls = []

    def cursor(self):
        return nullcontext(self)

    def executemany(self, sql, rows):
        self.calls.append((" ".join(sql.split()), rows))
        self.rowcount = next(self.counts, len(rows))

    def execute(self, sql, params):
        self.calls.append((" ".join(sql.split()), params))

    def fetchone(self):
        return self.result


def test_empty_inputs_never_open_cursor():
    assert storage.windows_df_to_db_rows(pd.DataFrame(columns=["ts_epoch"])) == []
    assert storage.upsert_log_windows(None, iter(())) == 0
    assert storage.insert_alerts(None, []) == (0, 0)


def test_window_mapping_and_ground_truth_opt_in():
    df = pd.DataFrame([dict(
        ts_epoch=300, f_n_logs=28, f_sev_INFO=1, f_sev_WARNING=2, f_sev_SEVERE=3,
        f_sev_ERROR=4, f_sev_FATAL=5, f_sev_FAILURE=6, f_sev_other=7, f_n_nodes=8,
        f_n_components=9, gt_alert_lines=10, y=1,
    )])
    expected = dict(
        source="bgl", epoch=300, window_start_utc=datetime(1970, 1, 1, 0, 5),
        n_logs=28, n_info=1, n_warning=2, n_severe=3, n_error=4, n_fatal=5,
        n_failure=6, n_other_level=7, n_nodes=8, n_components=9, n_alert_lines=0,
        is_alert_window=False,
    )
    row, = storage.windows_df_to_db_rows(df, " BGL ")
    assert row == expected and row["window_start_utc"].tzinfo is None
    for frame in (df, df.drop(columns="y")):
        assert storage.windows_df_to_db_rows(frame, include_ground_truth=True) == [
            dict(expected, n_alert_lines=10, is_alert_window=True)
        ]
    assert storage.windows_df_to_db_rows(df.assign(y="bad", gt_alert_lines=-1)) == [expected]
    assert not storage.windows_df_to_db_rows(df.assign(y=False), include_ground_truth=True)[0]["is_alert_window"]


def test_window_validation():
    df = pd.DataFrame({"ts_epoch": [300]})
    for invalid in (pd.DataFrame({"other": [1]}), pd.concat([df, df], axis=1)):
        with pytest.raises((KeyError, ValueError)):
            storage.windows_df_to_db_rows(invalid)
    for source in (None, " ", "a" * 33):
        with pytest.raises(ValueError):
            storage.windows_df_to_db_rows(df, source)
        with pytest.raises(ValueError):
            storage.check_time_overlap(None, source, 0, 300)
    for flag in (1, "false"):
        with pytest.raises(ValueError):
            storage.windows_df_to_db_rows(df, include_ground_truth=flag)
    for col, invalid in {
        "ts_epoch": [True, 0.5, float("nan"), float("inf")],
        "f_n_logs": [-1, 1.5, True, float("nan"), float("inf"), 2**31],
        "gt_alert_lines": [-1, False, 2**31], "y": [2, -1, "1", 0.1],
    }.items():
        for value in invalid:
            with pytest.raises(ValueError):
                storage.windows_df_to_db_rows(df.assign(**{col: value}), include_ground_truth=True)


def test_chunk_and_row_validation_before_cursor():
    for write in (storage.upsert_log_windows, storage.insert_alerts):
        for size in (0, -1, True, 1.5):
            with pytest.raises(ValueError):
                write(None, [], chunk_size=size)
        for bad in (None, {"source": "bgl"}):
            with pytest.raises((ValueError, KeyError, TypeError)):
                write(None, [bad])


def test_upsert_chunks_all_window_fields_without_commit():
    conn = Connection()
    rows = storage.windows_df_to_db_rows(pd.DataFrame({"ts_epoch": range(5)}))
    assert storage.upsert_log_windows(conn, iter(rows), 2) == 5
    assert [chunk for _, chunk in conn.calls] == [rows[:2], rows[2:4], rows[4:]]
    sql = conn.calls[0][0]
    assert "ON CONFLICT (source, window_start_utc) DO UPDATE SET" in sql
    for key in rows[0].keys() - {"source", "window_start_utc"}:
        assert f"{key} = EXCLUDED.{key}" in sql
    assert rows[0]["n_logs"] == 0


def test_alerts_ignore_conflicts_and_preserve_feedback():
    alert = AlertFactory().create_alert(
        ts_epoch=300, source="bgl", detector="Rule_FATAL", alert_type="RULE_FATAL_LOG",
        score=2, threshold=1, features={"f_n_logs": 2},
    )
    mapping = alert.to_dict()
    conn = Connection(counts=[1, 0, 1])
    with patch.object(type(alert), "to_db_row", wraps=alert.to_db_row) as convert:
        assert storage.insert_alerts(conn, [alert] + [mapping] * 4, chunk_size=2) == (2, 3)
        convert.assert_called_once_with()
    sql, chunk = conn.calls[0]
    assert [len(rows) for _, rows in conn.calls] == [2, 2, 1]
    assert sql.startswith("INSERT INTO public.alerts")
    assert [key.strip() for key in sql.split("(", 1)[1].split(")")[0].split(",")] == list(ALERT_SCHEMA_FIELDS)
    assert "%(evidence)s::jsonb" in sql and "%(created_at)s::timestamptz" in sql
    assert sql.endswith("ON CONFLICT (alert_id) DO NOTHING")
    assert all(col not in sql for col in ("status", "operator_label", "operator_note", "reviewed_at"))
    assert all(json.loads(row["evidence"]) == mapping["evidence"] for row in chunk)
    for count in (-1, 2, True, None, 0.5):
        with pytest.raises((ValueError, RuntimeError)):
            storage.insert_alerts(Connection(counts=[count]), [mapping])


def test_overlap_inclusive_bounds_and_row_factories():
    for count, lo, hi in ((0, None, None), (2, 300, 600)):
        for result in ((count, lo, hi), dict(overlap_count=count, overlap_min_epoch=lo, overlap_max_epoch=hi)):
            conn = Connection(result)
            overlap = storage.check_time_overlap(conn, " BGL ", 300, 600)
            assert overlap == storage.TimeOverlapResult(bool(count), count, lo, hi)
            assert bool(overlap) is bool(count)
            sql, params = conn.calls[0]
            assert "epoch >= %(min_epoch)s AND epoch <= %(max_epoch)s" in sql
            assert params == dict(source="bgl", min_epoch=300, max_epoch=600)
    assert not storage.check_time_overlap(Connection(), "bgl", 0, 0)
    for lo, hi in ((2, 1), (True, 1), (0, 1.0)):
        with pytest.raises(ValueError):
            storage.check_time_overlap(None, "bgl", lo, hi)
