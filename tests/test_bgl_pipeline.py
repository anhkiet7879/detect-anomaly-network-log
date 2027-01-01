"""Synthetic BGL integration tests. Only the network and database are faked."""

import json
import sys
from contextlib import contextmanager, nullcontext
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd
import pytest

from src import pipeline
from src.alert.alert_factory import ALERT_SCHEMA_FIELDS
from src.loki.loki_client import REQUIRED_COLUMNS, build_streams
from src.parser.bgl_parse_v2 import iter_parse_bgl

BASE = 1131566400
RARE = "secondary controller restarted unexpectedly"


def line(offset, message="heartbeat ok", fatal=False):
    label, level = ("KERNELPANIC", "FATAL") if fatal else ("-", "INFO")
    return (f"{label} {BASE + offset} 2005.11.09 NULL 2005-11-09-20.00.00.000000 "
            f"NULL RAS KERNEL {level} {message}\n")


@pytest.fixture
def train_log(tmp_path):
    path = tmp_path / "train.log"
    rows = [line(i * 300, RARE if i == 1 else "heartbeat ok") for i in range(101)]
    rows[10] = line(3000, "excluded alert", fatal=True)
    rows[11] = line(3300, "same contaminated ten minute window")
    rows[85] = line(25500, "gap message never trained")
    rows[96] = line(28800, "locked test message never trained")
    path.write_text("".join(rows), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    directory = tmp_path_factory.mktemp("bundle")
    df = pd.DataFrame({
        "ts_epoch": [BASE + i * 300 for i in range(60)], "node": "NULL",
        "component": "KERNEL", "severity_raw": "INFO", "message": [RARE] + ["heartbeat ok"] * 59,
    })
    pipeline.BGLModelBundle.fit_from_clean_train(df).save(directory)
    return pipeline.BGLModelBundle.load(directory)


@pytest.mark.parametrize("fmt", ["log", "csv"])
def test_fit_clean_split_and_reload(train_log, tmp_path, fmt):
    path = train_log
    if fmt == "csv":
        path = tmp_path / "train.csv"
        frame = pd.DataFrame(iter_parse_bgl(train_log))
        frame.assign(unused="not needed").to_csv(path, index=False)
    config = tmp_path / "detection.yaml"
    config.write_text("alert_engine:\n  window_duration_sec: 600\n", encoding="utf-8")
    target = tmp_path / "models"
    model = pipeline.BGLModelBundle
    with patch.object(model, "fit_from_clean_train", wraps=model.fit_from_clean_train) as fit:
        summary = pipeline.fit_bgl_bundle(path, target, detection_config=config, min_train_rows=10)
    train, = fit.call_args.args
    assert train["gt_is_alert"].eq(0).all()
    assert train["node"].eq("NULL").all() and "unused" not in train
    assert train["line_no"].tolist() == [i for i in range(81) if i not in (10, 11)]
    loaded = model.load(target)
    assert loaded.win_sec == 600
    assert loaded.train_range_epoch == (summary.train_start_epoch, summary.train_end_epoch)
    assert loaded.train_range_epoch[1] + 3600 <= summary.test_start_epoch
    assert summary.n_total_lines == 101 and summary.n_train_clean_lines == 79
    assert summary.n_gap_lines == 11 and summary.n_test_locked_lines == 9
    assert summary.n_train_windows == 41 and summary.n_templates == 2
    assert json.loads(json.dumps(summary.to_dict()))["buffer_gap_seconds"] == 3600


@pytest.mark.parametrize("column, invalid", [
    ("gt_is_alert", "1e-400"),
    ("ts_epoch", "1131566700.00000001"),
])
def test_csv_cannot_round_invalid_values_into_clean_train(train_log, tmp_path, column, invalid):
    frame = pd.DataFrame(iter_parse_bgl(train_log))
    frame[column] = frame[column].astype(str)
    frame.loc[1, column] = invalid
    path = tmp_path / "invalid.csv"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError, match=column):
        pipeline.fit_bgl_bundle(path, tmp_path / "bundle")


def test_episode_split_and_invalid_fit(train_log, tmp_path):
    target = tmp_path / "bundle"
    for kwargs in ({"buffer_gap_mins": 59}, {"max_lines": 0}, {"max_lines": 3},
                   *({"train_ratio": v} for v in (0, 1, True, float("nan"), float("inf")))):
        with pytest.raises(ValueError):
            pipeline.fit_bgl_bundle(train_log, target, **kwargs)
    assert not target.exists()
    episodes = tmp_path / "episodes.csv"
    episodes.write_text(f"start_ts,end_ts\n{BASE+3000},{BASE+18000}\n{BASE+24000},{BASE+24300}\n")
    summary = pipeline.fit_bgl_bundle(train_log, target, episodes_path=episodes)
    assert summary.train_end_epoch == BASE + 18000
    assert summary.test_start_epoch == BASE + 24000


class Postgres:
    autocommit = False
    overlap = (0, None, None)
    fail_insert = False

    def __init__(self):
        self.events = []
        self.windows = []
        self.alerts = []
        self.stored_windows = []
        self.stored_alerts = []
        self.reads = []

    def cursor(self):
        return nullcontext(self)

    def execute(self, sql, params):
        if "FROM public.alerts" in sql:
            self.reads.append(("alerts", params))
            self.result = self.stored_alerts
            return
        assert "FROM public.log_windows" in sql
        if "COUNT(*)" not in sql:
            self.reads.append(("windows", params))
            self.result = self.stored_windows
            return
        self.events.append("check")
        self.bounds = params

    def fetchall(self):
        return self.result

    def fetchone(self):
        return self.overlap

    def executemany(self, sql, rows):
        if "INSERT INTO public.log_windows" in sql:
            self.window_sql = sql
            self.events.append("windows")
            self.windows.extend(rows)
        else:
            assert "INSERT INTO public.alerts" in sql
            self.events.append("alerts")
            if self.fail_insert:
                raise RuntimeError("insert failed")
            self.alerts.extend(rows)
            self.rowcount = len(rows) - 1

    def commit(self):
        self.events.append("commit")

    def rollback(self):
        self.events.append("rollback")

    def close(self):
        self.events.append("close")

    @contextmanager
    def transaction(self):
        self.events.append("begin")
        yield
        self.events.append("end")


class Loki:
    def __init__(self, events):
        self.events = events
        self.batches = []

    def push(self, batch):
        self.events.append("push")
        self.batches.append(batch.copy())
        return len(batch)

    def flush(self):
        self.events.append("flush")


def test_raw_pipeline_order_oov_and_summary(bundle, tmp_path):
    log, quarantine, out = (tmp_path / name for name in ("run.log", "bad.txt", "alerts.json"))
    log.write_text("skip\n" + line(310, "new unrecoverable machine check interrupt", True)
                   + "malformed\n" + line(20) + line(20, "unknown fault", True)
                   + line(311, RARE) * 10 + "trailing bad\nskip\n", encoding="utf-8")
    pg = Postgres()
    loki = Loki(pg.events)
    before = dict(bundle.train_counts)
    result = pipeline.run_bgl_pipeline(
        log_path=log, bundle=bundle, start_line=1, max_lines=15, quarantine_path=quarantine,
        push_to_loki=True, loki_client=loki, loki_batch_size=5, pg_conn=pg, write_pg=True,
        out_alerts_json=out, source=" BGL ",
    )
    assert pg.events == ["check", "windows", "alerts", "commit", "push", "push", "push", "flush"]
    assert pg.bounds == dict(source="bgl", min_epoch=BASE, max_epoch=BASE + 300)
    assert [len(batch) for batch in loki.batches] == [5, 5, 3]
    sent = pd.concat(loki.batches)
    assert set(sent) == REQUIRED_COLUMNS and sent.source.eq("bgl").all()
    assert sent.line_no.tolist() == [3, 4, 1, *range(5, 15)]
    assert sent.ts_epoch.is_monotonic_increasing
    assert quarantine.read_text().splitlines() == ["2\tmalformed", "15\ttrailing bad"]
    assert (result.n_lines_read, result.n_lines_parsed, result.n_lines_quarantined) == (15, 13, 2)
    assert (result.min_epoch, result.max_epoch) == (BASE + 20, BASE + 311)
    assert result.overlap_checked and not result.overlap_detected
    assert (result.n_loki_pushed, result.n_loki_batches, result.loki_flushed) == (13, 3, True)
    assert result.n_windows == result.n_pg_windows_upserted == len(pg.windows) == 2
    assert all(row["n_alert_lines"] == 0 and not row["is_alert_window"] for row in pg.windows)
    assert result.counts_by_detector["Rule_FATAL"] == 2
    assert result.counts_by_detector["Rule_NewTemplate"] == 2
    assert result.counts_by_detector["Rule_RareTemplate"] == 1
    assert bundle.train_counts == before
    assert sum(result.counts_by_detector.values()) == result.n_raw_alerts > result.n_deduped_alerts
    assert result.n_deduped_alerts == len(pg.alerts) == result.n_pg_alerts_inserted + 1
    assert result.n_pg_alerts_skipped == 1
    assert json.loads(out.read_text(encoding="utf-8")) == [
        {key: json.loads(row[key]) if key == "evidence" else row[key] for key in ALERT_SCHEMA_FIELDS}
        for row in pg.alerts
    ]
    assert result.out_alerts_json == str(out)
    assert len(result.timings_sec) >= 6 and all(0 <= t <= result.elapsed_sec for t in result.timings_sec.values())


def test_overlap_stops_side_effects_or_allows_atomic_autocommit(bundle, train_log):
    pg = Postgres()
    pg.autocommit = True
    loki = Loki(pg.events)
    df = pd.DataFrame(iter_parse_bgl(train_log, start_line=10, max_lines=1)).drop(columns="line_no")
    df["ts_epoch"] = df.ts_epoch.astype(str)
    pg.overlap = (1, BASE + 3000, BASE + 3000)
    args = dict(lines_df=df, bundle=bundle, pg_conn=pg, write_pg=True, push_to_loki=True, loki_client=loki)
    with pytest.raises(pipeline.TimeOverlapError) as caught:
        pipeline.run_bgl_pipeline(**args)
    error = caught.value
    assert (error.source, error.overlap_count) == ("bgl", 1)
    assert error.overlap_min_epoch == error.overlap_max_epoch == BASE + 3000
    assert pg.events == ["check"]
    result = pipeline.run_bgl_pipeline(**args, on_overlap="allow", include_ground_truth=True)
    assert result.overlap_detected and result.overlap_checked
    assert pg.events == ["check", "check", "begin", "windows", "alerts", "end", "push", "flush"]
    assert pg.windows[0]["n_alert_lines"] == 1
    assert loki.batches[0].line_no.tolist() == [0]
    assert pd.api.types.is_integer_dtype(loki.batches[0].ts_epoch)
    assert "line_no" not in df


def test_loki_sorts_numeric_line_numbers_without_epoch_limits(bundle, train_log):
    df = pd.DataFrame(iter_parse_bgl(train_log, max_lines=3))
    df["line_no"] = ["50000000000", "10", "2"]
    df["ts_epoch"] = str(BASE)
    loki = Loki([])
    pipeline.run_bgl_pipeline(lines_df=df, bundle=bundle, push_to_loki=True, loki_client=loki, check_overlap=False)
    assert loki.batches[0].line_no.tolist() == [2, 10, 50000000000]


@pytest.mark.parametrize("numbers, expected", [
    (pd.Series([2, 1], dtype="int64[pyarrow]"), [1, 2]),
    (pd.Series([2**64 - 1, 0], dtype="uint64[pyarrow]"), [0, 2**64 - 1]),
    (["9007199254740994.0", "9007199254740993"], [9007199254740993, 9007199254740994]),
    ([2**63 + 1, str(2**63)], [2**63, 2**63 + 1]),
    ([2.0, "9007199254740993", "9007199254740992"], [2, 9007199254740992, 9007199254740993]),
])
def test_loki_exact_line_numbers(bundle, train_log, tmp_path, numbers, expected):
    df = pd.DataFrame(iter_parse_bgl(train_log, max_lines=len(numbers)))
    df["ts_epoch"] = BASE
    df["line_no"] = numbers
    df.index += 10
    path = tmp_path / "numbers.csv"
    df.to_csv(path, index=False)
    for inputs in ({"lines_df": df}, {"csv_path": path}):
        loki = Loki([])
        pipeline.run_bgl_pipeline(**inputs, bundle=bundle, push_to_loki=True, loki_client=loki, check_overlap=False)
        batch, = loki.batches
        assert batch.line_no.dtype == "uint64"
        assert batch.line_no.tolist() == expected
        stream, = build_streams(batch)
        assert [json.loads(record)["line_no"] for _, record in stream["values"]] == expected


@pytest.mark.parametrize("invalid", [-1, 1.5, True, pd.NA, 2**64, "bad", "1e-400", "1.00000000000000000001"])
def test_loki_rejects_invalid_line_numbers_before_push(bundle, train_log, tmp_path, invalid):
    df = pd.DataFrame(iter_parse_bgl(train_log, max_lines=1))
    df["line_no"] = [invalid]
    path = tmp_path / "invalid.csv"
    df.to_csv(path, index=False)
    for inputs in ({"lines_df": df}, {"csv_path": path}):
        loki = Loki([])
        with pytest.raises(ValueError, match="line_no"):
            pipeline.run_bgl_pipeline(**inputs, bundle=bundle, push_to_loki=True, loki_client=loki)
        assert not loki.events


def test_unsigned_csv_line_number_cannot_wrap_negative(bundle, train_log, tmp_path):
    df = pd.DataFrame(iter_parse_bgl(train_log, max_lines=2))
    df["line_no"] = [str(2**63), "2"]
    df["ts_epoch"] = BASE
    path = tmp_path / "unsigned.csv"
    df.to_csv(path, index=False)
    loki = Loki([])
    pipeline.run_bgl_pipeline(csv_path=path, bundle=bundle, push_to_loki=True, loki_client=loki, check_overlap=False)
    assert loki.batches[0].line_no.tolist() == [2, 2**63]


def test_csv_chunk_boundary_preserves_distinct_loki_line_numbers(bundle, tmp_path):
    path = tmp_path / "chunks.csv"
    row = f",{BASE},NULL,KERNEL,INFO,heartbeat ok\n"
    with path.open("w", encoding="utf-8") as csv:
        csv.write("line_no,ts_epoch,node,component,severity_raw,message\n")
        csv.writelines(f"{i}{row}" for i in range(50_000))
        csv.write(f"{2**63 + 1}{row}{2**63}{row}")
    loki = Loki([])
    pipeline.run_bgl_pipeline(csv_path=path, bundle=bundle, push_to_loki=True, loki_client=loki, check_overlap=False)
    assert loki.batches[-1].line_no.tolist() == [2**63, 2**63 + 1]


def test_insert_failure_rolls_back_and_closes_owned_connection(bundle, train_log, monkeypatch):
    pg = Postgres()
    pg.fail_insert = True
    monkeypatch.setitem(sys.modules, "psycopg", SimpleNamespace(connect=lambda **kwargs: pg))
    with pytest.raises(RuntimeError, match="insert failed"):
        pipeline.run_bgl_pipeline(log_path=train_log, start_line=10, max_lines=1, bundle=bundle, write_pg=True)
    assert pg.events == ["check", "windows", "alerts", "rollback", "close"]


@pytest.mark.parametrize("content", ["", "bad\nalso bad"])
def test_no_parsed_lines_bypass_all_stages(tmp_path, content):
    log = tmp_path / "empty.log"
    log.write_text(content)
    pg = Postgres()
    out = tmp_path / "alerts.json"
    result = pipeline.run_bgl_pipeline(
        log_path=log, bundle=SimpleNamespace(source="bgl"), write_pg=True, pg_conn=pg,
        push_to_loki=True, loki_client=Loki(pg.events), out_alerts_json=out,
    )
    assert result.n_lines_read == result.n_lines_quarantined == len(content.splitlines())
    assert result.n_lines_parsed == result.n_windows == result.n_raw_alerts == result.n_deduped_alerts == 0
    assert not result.overlap_checked and not result.loki_flushed
    assert not pg.events and json.loads(out.read_text()) == []


def test_validation_precedes_bundle_loading():
    for args in ({}, {"csv_path": "x", "log_path": "y"},
                 *({"log_path": "x", key: value} for key, value in [
                     ("start_line", -1), ("max_lines", -1), ("on_overlap", "overwrite"),
                     ("pg_chunk_size", True), ("loki_batch_size", 0), ("loki_batch_size", 0.5),
                 ])):
        with pytest.raises(ValueError):
            pipeline.run_bgl_pipeline(**args)


def test_cli_fit_and_run_csv(train_log, tmp_path, capsys):
    from scripts.run_pipeline import main

    options = ["--bundle-dir", str(tmp_path / "models")]
    assert main(["fit-bundle", "--log", str(train_log), *options]) == 0
    assert json.loads(capsys.readouterr().out)["n_train_clean_lines"] == 80
    csv = tmp_path / "run.csv"
    pd.DataFrame(iter_parse_bgl(train_log)).to_csv(csv, index=False)
    out = tmp_path / "alerts.json"
    assert main(["run", "--csv", str(csv), "--start-line", "10", "--max-lines", "1",
                 "--out-alerts-json", str(out), *options]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["n_lines_read"] == 1 and summary["counts_by_detector"]["Rule_FATAL"] == 1
    assert len(json.loads(out.read_text(encoding="utf-8"))) == summary["n_deduped_alerts"]
    assert main(["run", "--log", str(train_log), "--max-lines", "-1", *options]) != 0


def test_unlabelled_csv_rejected_before_splitter(train_log, tmp_path):
    csv, target = tmp_path / "unlabelled.csv", tmp_path / "model"
    frame = pd.DataFrame(iter_parse_bgl(train_log))
    frame.drop(columns=["gt_is_alert", "gt_alert_type"]).to_csv(csv, index=False)
    with patch("src.pipeline.bgl_pipeline.TimeSeriesDataSplitter") as splitter, \
            patch.object(pipeline.BGLModelBundle, "fit_from_clean_train") as fit:
        with pytest.raises(ValueError, match="gt_is_alert.*gt_alert_type"):
            pipeline.fit_bgl_bundle(csv, target)
        splitter.assert_not_called()
        fit.assert_not_called()
    assert not target.exists()


def test_fit_and_run_source_length(train_log, tmp_path, bundle):
    target = tmp_path / "model"
    for source in ("a" * 21, "a" * 33):
        with pytest.raises(ValueError, match="source"):
            pipeline.fit_bgl_bundle(train_log, target, source=source)
        with pytest.raises(ValueError, match="source"):
            pipeline.run_bgl_pipeline(log_path=train_log, bundle=bundle, source=source)
    assert not target.exists()
    source = "a" * 20
    assert pipeline.fit_bgl_bundle(train_log, target, source=source).source == source
    assert pipeline.run_bgl_pipeline(log_path=train_log, bundle=bundle, source=source).source == source


def test_loki_only_checks_overlap_before_compute_and_closes_pg(bundle, train_log):
    pg = Postgres()
    pg.overlap = (1, BASE, BASE)
    with patch("src.pipeline.bgl_pipeline._connect_pg", return_value=pg) as connect, \
            patch.object(bundle, "extract_windows") as extract:
        with pytest.raises(pipeline.TimeOverlapError):
            pipeline.run_bgl_pipeline(log_path=train_log, bundle=bundle, push_to_loki=True, loki_client=Loki(pg.events))
        connect.assert_called_once_with()
        extract.assert_not_called()
    assert pg.events == ["check", "close"]


def test_offline_modes_and_loki_validation_do_not_open_pg(bundle, train_log, caplog):
    df = pd.DataFrame(iter_parse_bgl(train_log, max_lines=1))
    with patch("src.pipeline.bgl_pipeline._connect_pg") as connect:
        with pytest.raises(ValueError, match="check_overlap"):
            pipeline.run_bgl_pipeline(lines_df=df, bundle=bundle, check_overlap=1)
        with pytest.raises(ValueError, match="line_no"):
            pipeline.run_bgl_pipeline(lines_df=df.assign(line_no=-1), bundle=bundle, push_to_loki=True, write_pg=True)
        assert not pipeline.run_bgl_pipeline(lines_df=df, bundle=bundle).overlap_checked
        loki = Loki([])
        summary = pipeline.run_bgl_pipeline(lines_df=df, bundle=bundle, push_to_loki=True,
                                            loki_client=loki, check_overlap=False)
        connect.assert_not_called()
    assert not summary.overlap_checked and loki.events == ["push", "flush"]
    assert any(r.levelname == "WARNING" and "overlap" in r.message for r in caplog.records)


@pytest.mark.parametrize("stage", ["extract_windows", "detect", "windows_df_to_db_rows"])
def test_compute_failure_precedes_write_transaction_and_loki(stage, bundle, train_log):
    pg = Postgres()
    pg.autocommit = True
    target = {"extract_windows": bundle, "detect": pipeline.DetectorAlertPipeline,
              "windows_df_to_db_rows": pipeline.bgl_pipeline}[stage]
    with patch.object(target, stage, side_effect=ValueError(stage)), pytest.raises(ValueError, match=stage):
        pipeline.run_bgl_pipeline(log_path=train_log, max_lines=1, bundle=bundle, write_pg=True,
                                  pg_conn=pg, push_to_loki=True, loki_client=Loki(pg.events))
    assert pg.events == ["check"]


@pytest.mark.parametrize("stage,pushed,flushed", [("push", 1, False), ("flush", 2, False), ("export", 2, True)])
def test_failure_after_commit_reports_completed_writes(stage, pushed, flushed, bundle, train_log, tmp_path):
    pg = Postgres()
    loki = Loki(pg.events)
    from unittest.mock import Mock

    failure = OSError(stage)
    if stage == "push":
        loki.push = Mock(side_effect=[1, failure])
    elif stage == "flush":
        loki.flush = Mock(side_effect=failure)
    with pytest.raises(RuntimeError) as caught:
        pipeline.run_bgl_pipeline(log_path=train_log, start_line=10, max_lines=2, bundle=bundle, write_pg=True,
                                  pg_conn=pg, push_to_loki=True, loki_client=loki, loki_batch_size=1,
                                  out_alerts_json=tmp_path if stage == "export" else None)
    assert "commit" in pg.events and "rollback" not in pg.events
    assert isinstance(caught.value.__cause__, OSError)
    for detail in ("pg_windows_upserted=2", f"pg_alerts_inserted={len(pg.alerts)-1}", "pg_alerts_skipped=1",
                   f"loki_pushed={pushed}", f"loki_flushed={flushed}"):
        assert detail in str(caught.value)


@pytest.mark.parametrize("conflict", [None, "counts", "split", "shift"])
def test_replay_checks_stored_windows_and_incidents_before_writing(conflict, bundle, tmp_path):
    path = tmp_path / "incident.log"
    path.write_text(line(20, fatal=True) + line(310, fatal=True))
    original = Postgres()
    pipeline.run_bgl_pipeline(log_path=path, bundle=bundle, pg_conn=original, write_pg=True, include_ground_truth=True)
    alert = next(a for a in original.alerts if a["detector"] == "Rule_FATAL")
    meta = json.loads(alert["evidence"])["deduplication"]
    assert (meta["first_ts_epoch"], meta["last_ts_epoch"]) == (BASE, BASE + 300)
    pg = Postgres()
    start = int(conflict == "split")
    pg.overlap = (2 - start, BASE + start * 300, BASE + 300)
    pg.stored_windows = original.windows[start:]
    if conflict == "counts":
        pg.stored_windows[0] = dict(pg.stored_windows[0], n_logs=2)
    stored_id = "previous-id" if conflict == "shift" else alert["alert_id"]
    pg.stored_alerts = [(stored_id, alert["dedup_key"], BASE, BASE + 300)]
    args = dict(log_path=path, bundle=bundle, start_line=start, pg_conn=pg, on_overlap="allow",
                write_pg=True, push_to_loki=True, loki_client=Loki(pg.events))
    if conflict:
        with pytest.raises(pipeline.PartialReplayError) as caught:
            pipeline.run_bgl_pipeline(**args)
        error = caught.value
        if conflict == "counts":
            assert BASE in error.mismatched_epochs
        elif conflict == "split":
            assert stored_id in error.split_alert_ids
        else:
            assert stored_id in error.shifted_alert_ids
        assert pg.events == ["check"] and not pg.windows and not pg.alerts
    else:
        assert pipeline.run_bgl_pipeline(**args).overlap_detected
        assert pg.events == ["check", "windows", "alerts", "commit", "push", "flush"]
        for field in ("n_alert_lines", "is_alert_window"):
            assert field not in pg.window_sql.split("DO UPDATE SET")[1]
            assert f"{field} = EXCLUDED.{field}" in original.window_sql.split("DO UPDATE SET")[1]
    assert pg.reads == [("windows", pg.bounds), ("alerts", pg.bounds)]


def test_cli_help_explains_safe_replay_and_boundaries(capsys):
    from scripts.run_pipeline import main

    with pytest.raises(SystemExit) as exit_info:
        main(["run", "--help"])
    assert exit_info.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    for term in ("full-batch replay", "incident", "--start-line", "5 minutes", "window_duration_sec"):
        assert term in help_text


@pytest.fixture(params=[
    "component", "severity_raw", "source", "ts_epoch", "line_no",
    pytest.param(["component", "ts_epoch"], id="component-ts_epoch"),
])
def indexed_loki_lines(request):
    return pd.DataFrame({
        "line_no": [4, 3, 2, 1],
        "source": "bgl",
        "ts_epoch": [BASE + 300, BASE, BASE, BASE],
        "node": "NULL",
        "component": ["KERNEL", "APP", "KERNEL", "KERNEL"],
        "severity_raw": ["INFO", "FATAL", "INFO", "INFO"],
        "message": "heartbeat ok",
    }).set_index(request.param, drop=False)


def _assert_indexed_loki_streams(streams):
    assert len(streams) == 2
    lines_by_stream = {}
    for item in streams:
        labels = item["stream"]
        key = (labels["source"], labels["severity"], labels["component"])
        lines_by_stream[key] = [json.loads(record)["line_no"] for _, record in item["values"]]
    assert lines_by_stream == {("bgl", "INFO", "KERNEL"): [1, 2, 4], ("bgl", "FATAL", "APP"): [3]}


def test_build_streams_with_index_column_collision(indexed_loki_lines):
    _assert_indexed_loki_streams(build_streams(indexed_loki_lines))


def test_pipeline_with_index_column_collision(indexed_loki_lines, bundle):
    from src.loki import LokiClient

    pg = Postgres()
    client = LokiClient(base_url="http://loki", max_retries=0)
    with patch("src.loki.loki_client.requests.post", return_value=SimpleNamespace(status_code=204, ok=True)) as post:
        result = pipeline.run_bgl_pipeline(
            lines_df=indexed_loki_lines, bundle=bundle, write_pg=True, pg_conn=pg,
            push_to_loki=True, loki_client=client,
        )

    assert pg.events == ["check", "windows", "alerts", "commit"]
    assert result.n_pg_windows_upserted == len(pg.windows) == 2
    assert (result.n_loki_pushed, result.n_loki_batches, result.loki_flushed) == (4, 1, True)
    push, flush = post.call_args_list
    assert push.args == ("http://loki/loki/api/v1/push",)
    assert flush.args == ("http://loki/flush",)
    _assert_indexed_loki_streams(push.kwargs["json"]["streams"])


@pytest.mark.parametrize("write_pg", [True, False])
def test_disabled_overlap_warns_for_pg_but_not_offline(write_pg, bundle, train_log, caplog):
    pg = Postgres()
    with patch("src.pipeline.bgl_pipeline.check_time_overlap") as check:
        summary = pipeline.run_bgl_pipeline(
            log_path=train_log, start_line=10, max_lines=1, bundle=bundle, pg_conn=pg if write_pg else None,
            write_pg=write_pg, push_to_loki=False, check_overlap=False,
        )
    check.assert_not_called()
    assert summary.overlap_checked is False
    warnings = [r.message for r in caplog.records if r.levelname == "WARNING" and "overlap" in r.message]
    if write_pg:
        assert len(warnings) == 1 and "write_pg=True, push_to_loki=False" in warnings[0]
        assert pg.events == ["windows", "alerts", "commit"]
        assert summary.n_pg_windows_upserted == len(pg.windows) == 1
    else:
        assert not warnings


@pytest.mark.parametrize("stage,pushed", [("push", 1), ("flush", 2)])
def test_post_commit_loki_failure_exposes_summary(stage, pushed, bundle, train_log):
    pg = Postgres()
    loki = Loki(pg.events)
    failure = OSError(stage)
    with patch.object(loki, stage, side_effect=[1, failure] if stage == "push" else failure):
        with pytest.raises(pipeline.PipelineExecutionError) as caught:
            pipeline.run_bgl_pipeline(
                log_path=train_log, start_line=10, max_lines=2, bundle=bundle, write_pg=True,
                pg_conn=pg, push_to_loki=True, loki_client=loki, loki_batch_size=1,
            )
    error = caught.value
    assert isinstance(error, RuntimeError)
    assert error.__cause__ is failure
    assert "commit" in pg.events and "rollback" not in pg.events
    summary = error.summary
    assert isinstance(summary, pipeline.PipelineRunSummary)
    assert summary.n_pg_windows_upserted == len(pg.windows) == 2
    assert summary.n_pg_alerts_inserted == len(pg.alerts) - 1
    assert summary.n_pg_alerts_skipped == 1
    assert summary.n_loki_pushed == pushed
    assert summary.loki_flushed is False
    assert summary.elapsed_sec > 0
    assert str(error) == (
        f"{stage} (pg_windows_upserted=2, pg_alerts_inserted={len(pg.alerts) - 1}, "
        f"pg_alerts_skipped=1, loki_pushed={pushed}, loki_flushed=False)"
    )


def test_cli_help_explains_postgresql_only_overlap_guard(capsys):
    from scripts.run_pipeline import main

    with pytest.raises(SystemExit) as exit_info:
        main(["run", "--help"])
    assert exit_info.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert "overlap guard only checks PostgreSQL public.log_windows" in help_text
    assert "cannot detect logs already present in Loki" in help_text


def test_loki_skip_pushed_resumes_sorted_quarantined_batch(bundle, tmp_path):
    log = tmp_path / "resume.log"
    log.write_text(
        line(0) + line(310, fatal=True) + "bad\n" + line(20) + line(10)
        + "malformed\n" + line(20) + line(300) + line(1), encoding="utf-8",
    )
    batch = dict(log_path=log, start_line=1, max_lines=7, bundle=bundle, push_to_loki=True, loki_batch_size=2)
    pg = Postgres()
    loki = Loki(pg.events)
    push = loki.push

    def fail_second_push(rows):
        if loki.batches:
            raise OSError("second push rejected")
        return push(rows)

    with patch.object(loki, "push", side_effect=fail_second_push):
        with pytest.raises(pipeline.PipelineExecutionError, match="second push rejected") as caught:
            pipeline.run_bgl_pipeline(
                **batch, write_pg=True, pg_conn=pg, loki_client=loki, quarantine_path=tmp_path / "first.bad",
            )
    first = caught.value.summary
    assert pg.events == ["check", "windows", "alerts", "commit", "push"]
    assert (first.n_lines_parsed, first.n_lines_quarantined, first.n_loki_pushed) == (5, 2, 2)
    assert not first.loki_flushed

    resumed = pipeline.run_bgl_pipeline(
        **batch, write_pg=False, check_overlap=False, loki_client=loki, loki_skip_pushed=first.n_loki_pushed,
        quarantine_path=tmp_path / "retry.bad",
    )
    assert (resumed.n_lines_read, resumed.n_lines_parsed, resumed.n_lines_quarantined) == (7, 5, 2)
    assert (resumed.n_loki_pushed, resumed.n_loki_batches, resumed.loki_flushed) == (3, 2, True)
    sent = pd.concat(loki.batches)
    assert list(zip(sent.ts_epoch, sent.line_no)) == [
        (BASE + 10, 4), (BASE + 20, 3), (BASE + 20, 6), (BASE + 300, 7), (BASE + 310, 1),
    ]


def test_loki_skip_pushed_retries_flush_only(bundle, train_log):
    loki = Loki([])
    summary = pipeline.run_bgl_pipeline(
        log_path=train_log, max_lines=3, bundle=bundle, push_to_loki=True, check_overlap=False,
        loki_client=loki, loki_skip_pushed=3,
    )
    assert loki.events == ["flush"]
    assert summary.n_lines_parsed == 3
    assert summary.n_loki_pushed == summary.n_loki_batches == 0
    assert summary.loki_flushed is True


@pytest.mark.parametrize("invalid", [-1, True, 1.0, "1"])
def test_loki_skip_pushed_rejects_invalid_counts_before_load(invalid):
    with patch.object(pipeline.BGLModelBundle, "load") as load:
        with pytest.raises(ValueError, match="loki_skip_pushed"):
            pipeline.run_bgl_pipeline(log_path="unused.log", push_to_loki=True, loki_skip_pushed=invalid)
        load.assert_not_called()


@pytest.mark.parametrize("options,reason", [
    ({}, "requires push_to_loki=True"),
    ({"push_to_loki": True, "write_pg": True}, "cannot be combined with write_pg=True"),
])
def test_loki_skip_pushed_requires_loki_only_before_load(options, reason):
    with patch.object(pipeline.BGLModelBundle, "load") as load:
        with pytest.raises(ValueError, match=f"loki_skip_pushed {reason}"):
            pipeline.run_bgl_pipeline(log_path="unused.log", loki_skip_pushed=1, **options)
        load.assert_not_called()


@pytest.mark.parametrize("content,parsed", [("", 0), ("bad\n" + line(20), 1)])
def test_loki_skip_pushed_exceeding_parsed_count_precedes_io(bundle, tmp_path, content, parsed):
    log = tmp_path / "short.log"
    log.write_text(content, encoding="utf-8")
    loki = Loki([])
    with patch("src.pipeline.bgl_pipeline._connect_pg") as connect:
        with pytest.raises(ValueError) as caught:
            pipeline.run_bgl_pipeline(
                log_path=log, bundle=bundle, push_to_loki=True, loki_client=loki, loki_skip_pushed=parsed + 1,
            )
        connect.assert_not_called()
    assert str(caught.value) == f"loki_skip_pushed ({parsed + 1}) exceeds parsed line count ({parsed})"
    assert not loki.events


def test_cli_help_explains_loki_skip_pushed(capsys):
    from scripts.run_pipeline import main

    with pytest.raises(SystemExit) as exit_info:
        main(["run", "--help"])
    assert exit_info.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert "--loki-skip-pushed" in help_text
    assert "Skip the first N parsed lines AFTER sorting by (ts_epoch, line_no)" in help_text
    assert "Requires --push-loki and cannot be combined with --write-pg." in help_text


@pytest.mark.parametrize("content", ["", "bad line\n" + line(0, fatal=True)], ids=["empty", "malformed"])
@pytest.mark.parametrize("case", ["missing-rule", "drift", "legacy"])
def test_preflight_precedes_all_outputs(case, content, bundle, tmp_path):
    from pathlib import Path

    log, quarantine, out = (tmp_path / name for name in ("run.log", "bad.txt", "alerts.json"))
    log.write_text(content, encoding="utf-8")
    directory = tmp_path / "models"
    manifest = Path(bundle.save(directory)["bundle_manifest"])
    config = tmp_path / "detection.yaml"
    if case == "missing-rule":
        config.write_text("alert_engine: {dedup_window_minutes: 7}", encoding="utf-8")
        error, reason = ValueError, "rule"
    elif case == "drift":
        config.write_bytes(Path(pipeline.bgl_pipeline.DEFAULT_DETECTION_CONFIG).read_bytes() + b"\n# drift\n")
        error, reason = pipeline.ConfigDriftError, "SHA-256"
    else:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        del data["dedup_window_minutes"]
        manifest.write_text(json.dumps(data), encoding="utf-8")
        config = None
        error, reason = pipeline.ConfigDriftError, "dedup_window_minutes"
    pg = Postgres()
    loki = Loki(pg.events)
    with pytest.raises(error, match=reason):
        pipeline.run_bgl_pipeline(
            log_path=log, bundle_dir=directory, detection_config=config, strict_config=case != "missing-rule",
            quarantine_path=quarantine, pg_conn=pg, write_pg=True, push_to_loki=True, loki_client=loki,
            out_alerts_json=out,
        )
    assert not quarantine.exists()
    assert pg.events == []
    assert loki.batches == []
    assert not out.exists()


def test_cli_strict_config_fit_run_and_drift(train_log, tmp_path, capsys):
    from scripts.run_pipeline import main

    config = tmp_path / "detection.yaml"
    rule = b"rule: {fatal_min_count: 1, new_template_min_lines: 1, rare_template_burst_min: 10}\n"
    config.write_bytes(rule + b"alert_engine: {dedup_window_minutes: 20}\n")
    directory = tmp_path / "models"
    options = ["--bundle-dir", str(directory), "--detection-config", str(config)]
    assert main(["fit-bundle", "--log", str(train_log), *options]) == 0
    assert pipeline.BGLModelBundle.load(directory).dedup_window_minutes == 20
    capsys.readouterr()
    args = ["run", "--log", str(train_log), "--strict-config", *options]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["counts_by_detector"]["Rule_FATAL"] == 1
    config.write_bytes(rule + b"alert_engine: {dedup_window_minutes: 0}\n")
    quarantine, out = tmp_path / "bad.txt", tmp_path / "alerts.json"
    assert main([*args, "--quarantine", str(quarantine), "--out-alerts-json", str(out)]) == 1
    assert "SHA-256" in capsys.readouterr().err
    assert not quarantine.exists() and not out.exists()


@pytest.mark.parametrize("invalid", [1, "yes"])
def test_run_rejects_non_bool_strict_config_before_load(invalid):
    with patch.object(pipeline.BGLModelBundle, "load") as load:
        with pytest.raises(ValueError, match="strict_config must be a bool"):
            pipeline.run_bgl_pipeline(log_path="unused.log", strict_config=invalid)
        load.assert_not_called()


@pytest.mark.parametrize("strict", [False, True])
def test_run_reads_detection_config_once(strict, bundle, train_log, tmp_path):
    directory = tmp_path / "models"
    bundle.save(directory)
    with patch("builtins.open", wraps=open) as spy:
        result = pipeline.run_bgl_pipeline(log_path=train_log, bundle_dir=directory, strict_config=strict)
    assert result.counts_by_detector["Rule_FATAL"] == 1
    assert list(result.timings_sec)[:3] == ["load_bundle", "preflight_config", "parse"]
    assert len([c for c in spy.call_args_list if str(c.args[0]).endswith("detection.yaml")]) == 1


@pytest.mark.parametrize("explicit", [False, True])
@pytest.mark.parametrize("content", ["", line(0, fatal=True), "bad line\n" + line(0, fatal=True)],
                         ids=["empty", "valid", "malformed-and-valid"])
def test_strict_missing_fitted_rule_preserves_outputs(content, explicit, train_log, tmp_path, monkeypatch):
    import hashlib

    config = tmp_path / "detection.yaml"
    config.write_bytes(b"alert_engine: {dedup_window_minutes: 7}\n")
    directory = tmp_path / "models"
    pipeline.fit_bgl_bundle(train_log, directory, detection_config=config)
    bundle = pipeline.BGLModelBundle.load(directory)
    assert bundle.detection_config_sha256 == hashlib.sha256(config.read_bytes()).hexdigest()
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(config))
    log, quarantine, out = (tmp_path / name for name in ("run.log", "bad.txt", "alerts.json"))
    log.write_text(content, encoding="utf-8")
    quarantine.write_text("sentinel-quarantine", encoding="utf-8")
    out.write_text('{"sentinel": true}', encoding="utf-8")
    pg = Postgres()
    loki = Loki(pg.events)
    with pytest.raises(pipeline.ConfigDriftError, match="rule"):
        pipeline.run_bgl_pipeline(
            log_path=log, bundle=bundle, detection_config=config if explicit else None, strict_config=True,
            quarantine_path=quarantine, pg_conn=pg, write_pg=True, push_to_loki=True, loki_client=loki,
            out_alerts_json=out,
        )
    assert quarantine.read_text(encoding="utf-8") == "sentinel-quarantine"
    assert out.read_text(encoding="utf-8") == '{"sentinel": true}'
    assert pg.events == []
    assert loki.batches == []

    summary = pipeline.run_bgl_pipeline(log_path=log, bundle=bundle, detection_config=None, strict_config=False)
    assert summary.n_lines_parsed == (1 if content else 0)
    assert summary.n_lines_quarantined == (1 if content.startswith("bad line") else 0)
    if content:
        assert summary.counts_by_detector["Rule_FATAL"] == 1
