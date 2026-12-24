"""P11 independent aggregation, SQL and dashboard contracts."""
from contextlib import contextmanager
from dataclasses import replace
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import unittest
from uuid import uuid4

from src.storage.metric_windows import (
    MetricSample, MetricWindowConflict, aggregate_metric_windows, persist_metric_windows,
)

ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "database/p11-metric-windows.sql"
START = 1735689600  # 2025-01-01T00:00:00Z; synthetic, not VNPT data.


def sample(offset_ms=0, value=-90.5, **kwargs):
    fields = dict(source="telecomts", series_key="fixture-a", ts_epoch_ms=START * 1000 + offset_ms,
                  metric_name="RSRP", unit="dBm", value=value)
    fields.update(kwargs)
    return MetricSample(**fields)


class TestMetricAggregate(unittest.TestCase):
    def test_counts_negative_values_and_missing(self):
        row, = aggregate_metric_windows([sample(), sample(100, -100.5), sample(200, None), sample(300, 0)])
        self.assertEqual((row.sample_count, row.valid_count), (4, 3))
        self.assertEqual((row.min_value, row.max_value, row.sum_value), (-100.5, 0.0, -191.0))
        self.assertAlmostEqual(row.mean_value, -191 / 3)
        self.assertEqual(row.first_sample_epoch_ms, START * 1000)
        self.assertEqual(row.last_sample_epoch_ms, START * 1000 + 300)

    def test_all_missing_is_null_not_zero(self):
        row, = aggregate_metric_windows([sample(value=None), sample(100, None)])
        self.assertEqual((row.sample_count, row.valid_count), (2, 0))
        self.assertEqual((row.min_value, row.max_value, row.sum_value, row.mean_value), (None,) * 4)

    def test_boundaries_and_millisecond_precision(self):
        rows = aggregate_metric_windows([sample(-1), sample(), sample(299999), sample(300000)])
        self.assertEqual([r.window_start_epoch for r in rows], [START - 300, START, START + 300])
        self.assertEqual([r.sample_count for r in rows], [1, 2, 1])
        self.assertEqual(rows[1].last_sample_epoch_ms, START * 1000 + 299999)

    def test_identity_preserves_source_series_and_metric(self):
        rows = aggregate_metric_windows([
            sample(), sample(series_key="fixture-b"), sample(metric_name="UL_SNR", unit="dB"), sample(source="fixture"),
        ])
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r.sample_count == 1 for r in rows))

    def test_exact_duplicate_and_order_invariant(self):
        a, b = sample(), sample(100, -80.0)
        expected = aggregate_metric_windows([a, b])
        self.assertEqual(expected, aggregate_metric_windows([b, a, a, b]))
        self.assertEqual(expected[0].sample_count, 2)

    def test_changed_content_or_partial_window_changes_fingerprint(self):
        a, b = sample(), sample(100, -80.0)
        full, = aggregate_metric_windows([a, b])
        partial, = aggregate_metric_windows([a])
        changed, = aggregate_metric_windows([a, replace(b, value=-85.0)])
        self.assertEqual(full.window_start_epoch, partial.window_start_epoch)
        self.assertEqual(len({r.sample_sha256 for r in (full, partial, changed)}), 3)

    def test_conflicting_duplicate_rejected(self):
        for value in (None, 0.0, -91.0):
            with self.subTest(value=value), self.assertRaises(MetricWindowConflict):
                aggregate_metric_windows([sample(), sample(value=value)])

    def test_mixed_units_rejected(self):
        with self.assertRaises(MetricWindowConflict):
            aggregate_metric_windows([sample(), sample(100, unit="dB")])

    def test_invalid_numbers_rejected(self):
        for value in (math.nan, math.inf, -math.inf, True, "5", 2**53 + 1, 10**400):
            with self.subTest(value=repr(value)), self.assertRaises(ValueError):
                aggregate_metric_windows([sample(value=value)])

    def test_invalid_epoch_rejected(self):
        for ts in (True, 0.1, "1735689600000", -62135596800001, 253402300800000):
            with self.subTest(ts=ts), self.assertRaises(ValueError):
                aggregate_metric_windows([sample(ts_epoch_ms=ts)])

    def test_epoch_boundary_year_range(self):
        rows = aggregate_metric_windows([sample(ts_epoch_ms=-62135596800000),
                                         sample(ts_epoch_ms=253402300799999)])
        self.assertEqual([r.window_start_epoch for r in rows], [-62135596800, 253402300500])

    def test_negative_epoch_aligned_by_floor(self):
        row, = aggregate_metric_windows([sample(ts_epoch_ms=-1)])
        self.assertEqual(row.window_start_epoch, -300)

    def test_sum_overflow_rejected(self):
        with self.assertRaises(ValueError):
            aggregate_metric_windows([sample(value=1e308), sample(100, 1e308)])

    def test_invalid_identity_rejected(self):
        for kwargs in ({"source": "x" * 21}, {"series_key": ""}, {"metric_name": " "},
                       {"unit": "dB "}, {"series_key": "a\x00b"}, {"source": "a\ud800"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                aggregate_metric_windows([sample(**kwargs)])

    def test_empty_batch(self):
        self.assertEqual(aggregate_metric_windows([]), [])


class TestMetricDashboard(unittest.TestCase):
    def test_metric_panel_preserves_alert_scope_and_units(self):
        p6 = json.loads((ROOT / "config/grafana/dashboards/p6-sample-alerts.json").read_text(encoding="utf-8"))
        panel = next(p for p in p6["panels"] if p["id"] == 9)
        sql = panel["targets"][0]["rawSql"]
        for clause in ("m.source", "m.series_key", "m.metric_name", "m.unit", "m.valid_count",
                       "NULLIF(m.valid_count, 0)", ">= $__unixEpochFrom()", "< $__unixEpochTo()",
                       "${source:sqlstring}"):
            self.assertIn(clause, sql)
        self.assertNotIn("${severity:sqlstring}", sql)
        self.assertIn("public.metric_windows", p6["templating"]["list"][0]["query"])
        self.assertEqual({p["id"] for p in p6["panels"]}, set(range(1, 10)))
        self.assertTrue(all(p["datasource"]["uid"] == "vnpt-postgres" for p in p6["panels"]))
        self.assertIn("public.alerts", p6["templating"]["list"][0]["query"])
        self.assertIn("public.log_windows", p6["templating"]["list"][0]["query"])


@unittest.skipUnless(os.getenv("P11_COMPOSE_TEST") == "1", "Requires explicit isolated P11 acceptance DB")
class TestMetricPostgres(unittest.TestCase):
    @contextmanager
    def migration_database(self):
        import psycopg
        from psycopg import sql
        from psycopg.conninfo import make_conninfo

        owner_dsn = os.environ["P11_TEST_PG_DSN"]
        name = f"p11_migration_{uuid4().hex}"
        database = sql.Identifier(name)
        dsn = make_conninfo(owner_dsn, dbname=name)
        with psycopg.connect(owner_dsn, autocommit=True) as owner:
            owner.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(database))
            try:
                with psycopg.connect(dsn, autocommit=True) as conn:
                    conn.execute("CREATE TABLE public.log_windows (source text)")
                    conn.execute(MIGRATION.read_text(encoding="utf-8"))
                    rows = aggregate_metric_windows([
                        sample(source="p11-synthetic", series_key="synthetic-migration", unit="test-unit"),
                    ])
                    self.assertEqual(persist_metric_windows(conn, rows), (1, 0))
                    yield conn, dsn
            finally:
                owner.execute(sql.SQL("DROP DATABASE {}").format(database))

    def run_migration(self, dsn):
        # A separate process runs the whole SQL file with its own transaction.
        # On error it exits nonzero and closing its connection rolls back the migration.
        command = """
import os
from pathlib import Path
import sys
import psycopg

with psycopg.connect(os.environ["P11_TEST_PG_DSN"], autocommit=True) as conn:
    conn.execute(Path(sys.argv[1]).read_text(encoding="utf-8"))
"""
        return subprocess.run(
            [sys.executable, "-B", "-c", command, str(MIGRATION)],
            env={**os.environ, "P11_TEST_PG_DSN": dsn}, capture_output=True, text=True, check=False,
        )

    def test_migration_rejects_writer_incompatible_drift_without_changing_rows(self):
        for ddl, reason in (
            ("ALTER TABLE public.metric_windows ADD UNIQUE (source)", "unique index"),
            ("CREATE UNIQUE INDEX synthetic_unique_source ON public.metric_windows (source)", "unique index"),
            (
                "ALTER TABLE public.metric_windows DROP COLUMN unit, ADD COLUMN unit VARCHAR(64) "
                "GENERATED ALWAYS AS ('test-unit'::varchar(64)) STORED NOT NULL",
                "generated",
            ),
        ):
            with self.subTest(ddl=ddl), self.migration_database() as (conn, dsn):
                conn.execute(ddl)
                # A failed migration must also roll back recreation of the validator.
                conn.execute("DROP FUNCTION public.p11_assert_metric_windows_schema()")
                rows = "SELECT to_jsonb(m) FROM public.metric_windows m"
                before = conn.execute(rows).fetchall()
                self.assertEqual(len(before), 1)
                result = self.run_migration(dsn)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("P11 schema drift", result.stderr)
                self.assertIn(reason, result.stderr)
                self.assertEqual(conn.execute(rows).fetchall(), before)
                self.assertEqual(
                    conn.execute("SELECT to_regprocedure('public.p11_assert_metric_windows_schema()')").fetchone(),
                    (None,),
                )

    def test_migration_repeats_with_regular_index_and_preserves_rows(self):
        with self.migration_database() as (conn, dsn):
            conn.execute("CREATE INDEX synthetic_source_lookup ON public.metric_windows (source)")
            rows = "SELECT to_jsonb(m) FROM public.metric_windows m"
            before = conn.execute(rows).fetchall()
            for _ in range(2):
                result = self.run_migration(dsn)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(conn.execute(rows).fetchall(), before)

    def test_schema_assertion_rejects_drift(self):
        import psycopg

        assertion = "SELECT public.p11_assert_metric_windows_schema()"
        with psycopg.connect(os.environ["P11_TEST_PG_DSN"], autocommit=True) as conn:
            conn.execute(assertion)
            for drift, reason in (
                ("DROP COLUMN unit", "columns"),
                ("ALTER COLUMN unit TYPE text", "columns"),
                ("ALTER COLUMN unit DROP NOT NULL", "columns"),
                ("DROP CONSTRAINT metric_windows_pkey", "primary key"),
                ("DROP CONSTRAINT metric_windows_sample_count_check", "check constraints"),
            ):
                with self.subTest(drift=drift), conn.transaction(force_rollback=True):
                    conn.execute(f"ALTER TABLE public.metric_windows {drift}")
                    with self.assertRaisesRegex(psycopg.errors.RaiseException, f"P11 schema drift: .*{reason}"):
                        conn.execute(assertion)
                conn.execute(assertion)

    def test_storage_exact_replay_with_dict_row(self):
        import psycopg
        from psycopg.rows import dict_row

        source = "p11-" + uuid4().hex[:12]
        windows = aggregate_metric_windows([sample(source=source), sample(100, None, source=source)])
        with psycopg.connect(os.environ["P11_TEST_PG_DSN"], autocommit=True, row_factory=dict_row) as conn:
            with conn.transaction(force_rollback=True):
                self.assertEqual(persist_metric_windows(conn, windows), (1, 0))
                self.assertEqual(persist_metric_windows(conn, windows), (0, 1))
                self.assertIs(conn.row_factory, dict_row)

    def test_storage_replay_sql_and_read_only_role(self):
        import psycopg

        source = "p11-" + uuid4().hex[:12]
        full, = aggregate_metric_windows([sample(source=source), sample(100, None, source=source)])
        partial, = aggregate_metric_windows([sample(source=source)])
        second, = aggregate_metric_windows([sample(source=source, series_key="fixture-b", value=None)])
        new, = aggregate_metric_windows([sample(source=source, series_key="00-new")])
        p6 = json.loads((ROOT / "config/grafana/dashboards/p6-sample-alerts.json").read_text(encoding="utf-8"))
        panel = next(p for p in p6["panels"] if p["id"] == 9)
        sql = panel["targets"][0]["rawSql"].replace("$__unixEpochFrom()", str(START)).replace(
            "$__unixEpochTo()", str(START + 300)).replace("${source:sqlstring}", "'" + source + "'")
        with psycopg.connect(os.environ["P11_TEST_PG_DSN"], autocommit=True) as conn:
            # All test rows and role changes are rolled back, even if an assertion fails.
            with conn.transaction(force_rollback=True):
                self.assertEqual(persist_metric_windows(conn, [full, second]), (2, 0))
                self.assertEqual(persist_metric_windows(conn, [second, full]), (0, 2))
                with self.assertRaises(MetricWindowConflict):
                    persist_metric_windows(conn, [new, partial])
                self.assertEqual(conn.execute("SELECT count(*) FROM public.metric_windows WHERE source = %s",
                                              (source,)).fetchone()[0], 2)
                conn.execute("SET LOCAL ROLE p7_grafana")
                self.assertIn((source,), conn.execute(p6["templating"]["list"][0]["query"]).fetchall())
                rows = conn.execute(sql).fetchall()
                self.assertEqual(len(rows), 2)
                by_series = {row[2]: row for row in rows}
                self.assertEqual(by_series["fixture-a"][5:7], (2, 1))
                self.assertEqual(by_series["fixture-a"][10], -90.5)
                self.assertIsNone(by_series["fixture-b"][10])
                self.assertEqual(conn.execute("""
                    SELECT has_table_privilege(current_user, 'public.metric_windows', 'SELECT'),
                           has_table_privilege(current_user, 'public.metric_windows', 'INSERT'),
                           has_table_privilege(current_user, 'public.metric_windows', 'UPDATE'),
                           has_table_privilege(current_user, 'public.metric_windows', 'DELETE')
                """).fetchone(), (True, False, False, False))


@unittest.skipUnless(
    os.getenv("P11_COMPOSE_TEST") == "1" and os.getenv("P11_GRAFANA_TEST") == "1",
    "Requires explicit isolated P11 DB and Grafana (commits temporary metric fixtures)",
)
class TestMetricGrafana(unittest.TestCase):
    def test_provisioned_metric_panel_with_source_time_and_nulls(self):
        import psycopg
        import requests

        source = "p11-" + uuid4().hex[:12]
        other_source = "p11-" + uuid4().hex[:12]
        rows = aggregate_metric_windows([
            sample(source=source), sample(100, None, source=source),
            sample(source=source, series_key="missing", value=None),
            sample(source=source, series_key="zero", value=0),
            sample(300000, source=source),
            sample(source=other_source),
        ])
        grafana = os.environ["P11_TEST_GRAFANA_URL"].rstrip("/")
        with requests.Session() as http, psycopg.connect(
            os.environ["P11_TEST_PG_DSN"], autocommit=True,
        ) as conn:
            http.auth = (os.environ["GRAFANA_ADMIN_USER"], os.environ["GRAFANA_ADMIN_PASSWORD"])
            response = http.get(grafana + "/api/dashboards/uid/p6-sample-alerts", timeout=10)
            response.raise_for_status()
            dashboard = response.json()
            self.assertIs(dashboard["meta"]["provisioned"], True)
            panels = {p["id"]: p for p in dashboard["dashboard"]["panels"]}
            self.assertEqual(set(panels), set(range(1, 10)))
            p6 = json.loads((ROOT / "config/grafana/dashboards/p6-sample-alerts.json").read_text(encoding="utf-8"))
            expected = {p["id"]: p for p in p6["panels"]}
            for panel_id in (2, 9):
                self.assertEqual(panels[panel_id]["targets"][0]["rawSql"],
                                 expected[panel_id]["targets"][0]["rawSql"])

            def query(panel_id, start, end, sources, severity="CRITICAL"):
                target = dict(panels[panel_id]["targets"][0])
                source_sql = ",".join("'" + s + "'" for s in sources)
                target["rawSql"] = target["rawSql"].replace(
                    "${source:sqlstring}", source_sql).replace("${severity:sqlstring}", "'" + severity + "'")
                resp = http.post(grafana + "/api/ds/query", json={
                    "from": str(start * 1000), "to": str(end * 1000), "queries": [target],
                }, timeout=10)
                resp.raise_for_status()
                result = resp.json()["results"][target["refId"]]
                self.assertFalse(result.get("error"), result)
                found = []
                for frame in result.get("frames", []):
                    fields = [field["name"] for field in frame["schema"]["fields"]]
                    found.extend(dict(zip(fields, row)) for row in zip(*frame["data"]["values"]))
                return found

            # Only commit fixtures to the explicitly approved isolated test database.
            # Check for collisions before writing; delete only our two random sources.
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM public.metric_windows WHERE source IN (%s, %s)",
                (source, other_source),
            ).fetchone()[0], 0)
            inserted = persist_metric_windows(conn, rows)
            try:
                self.assertEqual(inserted, (5, 0))
                result = query(9, START, START + 300, [source])
                self.assertEqual(len(result), 3)
                by_series = {row["series_key"]: row for row in result}
                self.assertEqual(set(by_series), {"fixture-a", "missing", "zero"})
                self.assertTrue(all(row["source"] == source for row in result))
                self.assertEqual((by_series["fixture-a"]["sample_count"],
                                  by_series["fixture-a"]["valid_count"],
                                  by_series["fixture-a"]["mean_value"]), (2, 1, -90.5))
                self.assertIsNone(by_series["missing"]["mean_value"])
                self.assertEqual(by_series["zero"]["mean_value"], 0)
                self.assertEqual(result, query(9, START, START + 300, [source], severity="LOW"))
                self.assertEqual(len(query(9, START, START + 300, [source, other_source])), 4)
                self.assertEqual(len(query(9, START + 300, START + 600, [source])), 1)
                self.assertEqual(query(9, START + 600, START + 900, [source]), [])
                self.assertEqual(query(2, START, START + 300, [source]), [{"Cảnh báo": 0}])
            finally:
                conn.execute("DELETE FROM public.metric_windows WHERE source IN (%s, %s)", (source, other_source))
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM public.metric_windows WHERE source IN (%s, %s)",
                (source, other_source),
            ).fetchone()[0], 0)
