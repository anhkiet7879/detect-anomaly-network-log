"""
test_pre_k11_fixes.py — Kiểm thử các bản vá nền trước khi tích hợp K11–K14.

Bao gồm:
  1. `template_features`: không đếm `<EMPTY>` (`template_id == 0`) hoặc ID lạ ngoài `train_counts`
     vào `f_n_rare_tpl_lines`.
  2. `AlertFactory`: phân giải đường dẫn tương đối `config/detection.yaml` theo `PROJECT_ROOT`
     khi chạy ở CWD khác repo root.
  3. `LogTemplateExtractor`: phân giải đường dẫn tương đối `config/drain3.ini` theo `PROJECT_ROOT`
     khi chạy ở CWD khác repo root và báo `FileNotFoundError` nếu cấu hình không tồn tại.
  4. `bgl_parse_v2`: `parse_bgl_line()` và `iter_parse_bgl()` streaming khớp 100% với CLI `main()`.
"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.alert.alert_factory import AlertFactory  # noqa: E402
from src.alert.evidence import validate_evidence  # noqa: E402
from src.features.window_features import template_features  # noqa: E402
from src.parser import bgl_parse_v2  # noqa: E402
from src.templates.log_template_extractor import LogTemplateExtractor  # noqa: E402


NORMAL_LINE = (
    "- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 "
    "2005-06-03-15.42.50.363779 R02-M1-N0-C:J12-U11 RAS KERNEL INFO "
    "instruction cache parity error corrected"
)
ALERT_LINE = (
    "KERNDTLB 1117838571 2005.06.03 R02-M1-N0-C:J12-U11 "
    "2005-06-03-15.42.51.000000 R02-M1-N0-C:J12-U11 RAS KERNEL FATAL "
    "data TLB error interrupt"
)
UNKNOWN_SEV_EMPTY_MSG_LINE = (
    "- 1117838572 2005.06.03 R02-M1-N0-C:J12-U11 "
    "2005-06-03-15.42.52.000000 R02-M1-N0-C:J12-U11 RAS KERNEL WEIRD"
)
MALFORMED_LINE = "this is not a valid BGL log line"


# ---------------------------------------------------------------------- 1. window_features is_rare
def test_template_features_empty_id_not_counted_as_rare():
    w0 = 1117838400
    lines = pd.DataFrame(
        {
            "win": [w0, w0, w0, w0, w0],
            "template_id": [0, -1, 1, 2, 99],
        }
    )
    train_counts = pd.Series({0: 2, 1: 3, 2: 50})
    out = template_features(lines, pd.Index([w0]), train_counts, rare_max=10)

    assert int(out.loc[w0, "f_n_new_tpl_lines"]) == 1
    assert int(out.loc[w0, "f_n_rare_tpl_lines"]) == 1


def test_template_features_empty_id_absent_from_train_not_rare():
    w0 = 1117838400
    lines = pd.DataFrame(
        {
            "win": [w0, w0],
            "template_id": [0, 1],
        }
    )
    train_counts = pd.Series({1: 50})
    out = template_features(lines, pd.Index([w0]), train_counts, rare_max=10)

    assert int(out.loc[w0, "f_n_rare_tpl_lines"]) == 0


# ---------------------------------------------------------------------- 2. AlertFactory CWD fallback
def test_alert_factory_loads_versions_outside_repo_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    for factory in (AlertFactory(), AlertFactory(detection_config_path="config/detection.yaml")):
        assert {"rule_version", "zscore_version", "if_version", "drain3_version"}.issubset(
            factory.detector_versions.keys()
        )
        rec = factory.create_alert(
            ts_epoch=1117838400,
            source="bgl",
            detector="Rule_FATAL",
            alert_type="RULE_FATAL_LOG",
            score=2.0,
            threshold=1.0,
            features={"f_n_logs": 10, "f_sev_FATAL": 2},
        )
        assert rec.evidence["detector_detail"].get("detector_version")
        ok, errs = validate_evidence(rec.evidence)
        assert ok, f"Evidence lỗi khi chạy ngoài repo CWD: {errs}"


def test_alert_factory_nonexistent_explicit_config_returns_empty_versions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    factory = AlertFactory(detection_config_path="no_such_dir/missing.yaml")
    assert factory.detector_versions == {}


# ---------------------------------------------------------------------- 3. LogTemplateExtractor CWD fallback
def test_template_extractor_loads_drain3_ini_outside_repo_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    for ext in (LogTemplateExtractor(), LogTemplateExtractor("config/drain3.ini")):
        assert os.path.isfile(ext.config_path)
        assert len(ext.config.masking_instructions) > 0
        ext.fit(["generating core.12", "generating core.345"])
        assert ext.n_templates == 1


def test_template_extractor_missing_config_raises(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(FileNotFoundError):
        LogTemplateExtractor("does_not_exist/drain3.ini")


# ---------------------------------------------------------------------- 4. Streaming BGL parser
def test_parse_bgl_line_normal_and_alert_and_malformed():
    rec_normal = bgl_parse_v2.parse_bgl_line(NORMAL_LINE, 0)
    assert rec_normal is not None
    assert list(rec_normal.keys()) == bgl_parse_v2.COLUMNS
    assert rec_normal["line_no"] == 0
    assert rec_normal["source"] == "bgl"
    assert rec_normal["ts_epoch"] == 1117838570
    assert rec_normal["ts_utc"] == "2005-06-03T22:42:50Z"
    assert rec_normal["severity_raw"] == "INFO"
    assert rec_normal["severity_norm"] == 6
    assert rec_normal["gt_alert_type"] == "NORMAL"
    assert rec_normal["gt_is_alert"] == 0

    rec_alert = bgl_parse_v2.parse_bgl_line(ALERT_LINE, 1)
    assert rec_alert is not None
    assert rec_alert["gt_alert_type"] == "KERNDTLB"
    assert rec_alert["gt_is_alert"] == 1
    assert rec_alert["severity_raw"] == "FATAL"
    assert rec_alert["severity_norm"] == 2

    rec_weird = bgl_parse_v2.parse_bgl_line(UNKNOWN_SEV_EMPTY_MSG_LINE, 2)
    assert rec_weird is not None
    assert rec_weird["severity_norm"] == ""
    assert rec_weird["message"] == ""

    assert bgl_parse_v2.parse_bgl_line(MALFORMED_LINE, 3) is None


def test_iter_parse_bgl_streaming_max_lines_and_quarantine(tmp_path):
    log_path = tmp_path / "sample.log"
    log_path.write_text(
        "\n".join([NORMAL_LINE, MALFORMED_LINE, ALERT_LINE, NORMAL_LINE]) + "\n",
        encoding="utf-8",
    )

    q_full = tmp_path / "q" / "full_quarantine.txt"
    recs_full = list(bgl_parse_v2.iter_parse_bgl(log_path, quarantine_path=q_full))
    assert [r["line_no"] for r in recs_full] == [0, 2, 3]
    assert q_full.read_text(encoding="utf-8") == f"1\t{MALFORMED_LINE}\n"

    q_two = tmp_path / "two_quarantine.txt"
    recs_two = list(bgl_parse_v2.iter_parse_bgl(log_path, max_lines=2, quarantine_path=q_two))
    assert [r["line_no"] for r in recs_two] == [0]
    assert q_two.read_text(encoding="utf-8") == f"1\t{MALFORMED_LINE}\n"

    recs_slice = list(bgl_parse_v2.iter_parse_bgl(log_path, start_line=2, max_lines=1))
    assert [r["line_no"] for r in recs_slice] == [2]

    assert list(bgl_parse_v2.iter_parse_bgl(log_path, max_lines=0)) == []

    empty_path = tmp_path / "empty.log"
    empty_path.write_text("", encoding="utf-8")
    assert list(bgl_parse_v2.iter_parse_bgl(empty_path)) == []

    with pytest.raises(ValueError):
        list(bgl_parse_v2.iter_parse_bgl(log_path, start_line=-1))
    with pytest.raises(ValueError):
        list(bgl_parse_v2.iter_parse_bgl(log_path, max_lines=-1))


def test_iter_parse_bgl_matches_main_cli_csv_and_quarantine(tmp_path, monkeypatch):
    log_path = tmp_path / "cli_sample.log"
    log_path.write_text(
        "\n".join([NORMAL_LINE, MALFORMED_LINE, ALERT_LINE, UNKNOWN_SEV_EMPTY_MSG_LINE]) + "\n",
        encoding="utf-8",
    )
    out_dir = Path(tmp_path / "processed")
    rep_dir = Path(tmp_path / "reports")

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "bgl_parse_v2.py",
            "--log",
            str(log_path),
            "--out-dir",
            str(out_dir),
            "--report-dir",
            str(rep_dir),
        ],
    )
    bgl_parse_v2.main()

    cli_csv = out_dir / "bgl_parsed.csv"
    cli_q = out_dir / "bgl_parsed_quarantine.txt"
    with cli_csv.open(encoding="utf-8", newline="") as f:
        cli_rows = list(csv.DictReader(f))

    iter_q = tmp_path / "iter_quarantine.txt"
    iter_rows = [
        {col: str(rec[col]) for col in bgl_parse_v2.COLUMNS}
        for rec in bgl_parse_v2.iter_parse_bgl(log_path, quarantine_path=iter_q)
    ]

    assert iter_rows == cli_rows
    assert iter_q.read_text(encoding="utf-8") == cli_q.read_text(encoding="utf-8")


# ---------------------------------------------------------------------- 5. Hồi quy review Codex (C01, R01, R02, R03)
INVALID_MONTH_TIME_LINE = (
    "- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 "
    "2005-13-03-15.42.50.363779 R02-M1-N0-C:J12-U11 RAS KERNEL INFO bad month"
)
INVALID_DATE_LINE = (
    "- 1117838570 2005.02.30 R02-M1-N0-C:J12-U11 "
    "2005-06-03-15.42.50.363779 R02-M1-N0-C:J12-U11 RAS KERNEL INFO bad date"
)
OVERFLOW_EPOCH_LINE = (
    "- 9999999999 2005.06.03 R02-M1-N0-C:J12-U11 "
    "2005-06-03-15.42.50.363779 R02-M1-N0-C:J12-U11 RAS KERNEL INFO huge epoch"
)


def test_iter_parse_bgl_rejects_same_quarantine_path_preserving_input(tmp_path, monkeypatch):
    log_path = tmp_path / "sample.log"
    original_content = NORMAL_LINE + "\n"
    log_path.write_text(original_content, encoding="utf-8")

    with pytest.raises(ValueError, match="quarantine_path"):
        bgl_parse_v2.iter_parse_bgl(log_path, quarantine_path=log_path)

    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="quarantine_path"):
        bgl_parse_v2.iter_parse_bgl("sample.log", quarantine_path=Path("." ) / "sample.log")

    assert log_path.read_text(encoding="utf-8") == original_content


def test_directory_or_empty_config_paths_rejected_safely(tmp_path, monkeypatch):
    for cfg in ("", "config"):
        with pytest.raises(FileNotFoundError):
            LogTemplateExtractor(cfg)

    monkeypatch.chdir(tmp_path)
    for cfg in ("", "config"):
        with pytest.raises(FileNotFoundError):
            LogTemplateExtractor(cfg)

    assert AlertFactory(detection_config_path="config").detector_versions == {}


def test_count_lines_and_cli_streaming_parity_without_trailing_newline(tmp_path, monkeypatch):
    empty_file = tmp_path / "empty.log"
    empty_file.write_bytes(b"")
    assert bgl_parse_v2.count_lines(empty_file) == 0

    for suffix, lines in (
        ("valid_last", [NORMAL_LINE, ALERT_LINE]),
        ("bad_last", [NORMAL_LINE, MALFORMED_LINE]),
    ):
        log_path = tmp_path / f"{suffix}.log"
        # Không có '\n' ở cuối file
        log_path.write_text("\n".join(lines), encoding="utf-8")
        assert bgl_parse_v2.count_lines(log_path) == len(lines)

        out_dir = tmp_path / f"out_{suffix}"
        rep_dir = tmp_path / f"rep_{suffix}"
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "bgl_parse_v2.py",
                "--log",
                str(log_path),
                "--out-dir",
                str(out_dir),
                "--report-dir",
                str(rep_dir),
            ],
        )
        bgl_parse_v2.main()

        with (out_dir / "bgl_parsed.csv").open(encoding="utf-8", newline="") as f:
            cli_rows = list(csv.DictReader(f))
        iter_q = tmp_path / f"iter_{suffix}_q.txt"
        iter_rows = [
            {col: str(rec[col]) for col in bgl_parse_v2.COLUMNS}
            for rec in bgl_parse_v2.iter_parse_bgl(log_path, quarantine_path=iter_q)
        ]

        assert iter_rows == cli_rows
        assert iter_q.read_text(encoding="utf-8") == (out_dir / "bgl_parsed_quarantine.txt").read_text(
            encoding="utf-8"
        )


def test_invalid_timestamp_or_date_quarantined_in_streaming_and_cli(tmp_path, monkeypatch):
    assert bgl_parse_v2.parse_bgl_line(INVALID_MONTH_TIME_LINE, 0) is None
    assert bgl_parse_v2.parse_bgl_line(INVALID_DATE_LINE, 1) is None

    # Khẳng định epoch hợp lệ > 0 vẫn parse bình thường, còn nếu vượt giới hạn nền tảng phải trả None
    monkeypatch.setattr(bgl_parse_v2, "iso_utc", lambda ep: (_ for _ in ()).throw(OSError("overflow")) if ep > 2_000_000_000 else "2005-06-03T22:42:50Z")
    assert bgl_parse_v2.parse_bgl_line(OVERFLOW_EPOCH_LINE, 2) is None
    monkeypatch.undo()

    log_path = tmp_path / "bad_ts.log"
    log_path.write_text(
        "\n".join([NORMAL_LINE, INVALID_MONTH_TIME_LINE, INVALID_DATE_LINE, ALERT_LINE]) + "\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "out_ts"
    rep_dir = tmp_path / "rep_ts"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "bgl_parse_v2.py",
            "--log",
            str(log_path),
            "--out-dir",
            str(out_dir),
            "--report-dir",
            str(rep_dir),
        ],
    )
    bgl_parse_v2.main()

    with (out_dir / "bgl_parsed.csv").open(encoding="utf-8", newline="") as f:
        cli_rows = list(csv.DictReader(f))
    iter_q = tmp_path / "iter_ts_q.txt"
    iter_rows = [
        {col: str(rec[col]) for col in bgl_parse_v2.COLUMNS}
        for rec in bgl_parse_v2.iter_parse_bgl(log_path, quarantine_path=iter_q)
    ]

    assert [r["line_no"] for r in iter_rows] == ["0", "3"]
    assert iter_rows == cli_rows
    expected_q = f"1\t{INVALID_MONTH_TIME_LINE}\n2\t{INVALID_DATE_LINE}\n"
    assert iter_q.read_text(encoding="utf-8") == expected_q
    assert (out_dir / "bgl_parsed_quarantine.txt").read_text(encoding="utf-8") == expected_q


def test_iter_parse_bgl_pins_relative_paths_against_cwd_change(tmp_path, monkeypatch):
    dir_a = tmp_path / "dir_a"
    dir_b = tmp_path / "dir_b"
    dir_a.mkdir()
    dir_b.mkdir()

    src_a = dir_a / "sample.log"
    src_b = dir_b / "sample.log"
    content_a = "\n".join([NORMAL_LINE, MALFORMED_LINE]) + "\n"
    content_b = ALERT_LINE + "\n"
    src_a.write_text(content_a, encoding="utf-8")
    src_b.write_text(content_b, encoding="utf-8")

    monkeypatch.chdir(dir_a)
    gen = bgl_parse_v2.iter_parse_bgl("sample.log", quarantine_path=src_b)
    monkeypatch.chdir(dir_b)
    records = list(gen)

    assert len(records) == 1
    assert records[0]["ts_epoch"] == 1117838570
    assert src_a.read_text(encoding="utf-8") == content_a
    assert src_b.read_text(encoding="utf-8") == f"1\t{MALFORMED_LINE}\n"

    # Ngay cả khi gọi trực tiếp helper nội bộ với path trùng quarantine_path cũng phải chặn trước khi mở ghi
    with pytest.raises(ValueError, match="quarantine_path"):
        list(bgl_parse_v2._iter_parse_bgl_lines(src_a, 0, None, src_a))
    assert src_a.read_text(encoding="utf-8") == content_a


def test_relative_directory_matching_repo_config_name_not_fallen_back(tmp_path, monkeypatch):
    fake_cfg_dir = tmp_path / "config"
    (fake_cfg_dir / "drain3.ini").mkdir(parents=True)
    (fake_cfg_dir / "detection.yaml").mkdir(parents=True)

    monkeypatch.chdir(tmp_path)
    with pytest.raises(FileNotFoundError):
        LogTemplateExtractor("config/drain3.ini")
    assert AlertFactory(detection_config_path="config/detection.yaml").detector_versions == {}


def test_count_lines_and_cli_streaming_parity_with_cr_newlines(tmp_path, monkeypatch):
    for suffix, lines in (
        ("cr_valid", [NORMAL_LINE, ALERT_LINE]),
        ("cr_bad", [NORMAL_LINE, MALFORMED_LINE]),
    ):
        log_path = tmp_path / f"{suffix}.log"
        log_path.write_bytes("\r".join(lines).encode("utf-8"))
        assert bgl_parse_v2.count_lines(log_path) == 2

        out_dir = tmp_path / f"out_{suffix}"
        rep_dir = tmp_path / f"rep_{suffix}"
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "bgl_parse_v2.py",
                "--log",
                str(log_path),
                "--out-dir",
                str(out_dir),
                "--report-dir",
                str(rep_dir),
            ],
        )
        bgl_parse_v2.main()

        with (out_dir / "bgl_parsed.csv").open(encoding="utf-8", newline="") as f:
            cli_rows = list(csv.DictReader(f))
        iter_q = tmp_path / f"iter_{suffix}_q.txt"
        iter_rows = [
            {col: str(rec[col]) for col in bgl_parse_v2.COLUMNS}
            for rec in bgl_parse_v2.iter_parse_bgl(log_path, quarantine_path=iter_q)
        ]

        assert iter_rows == cli_rows
        assert iter_q.read_text(encoding="utf-8") == (out_dir / "bgl_parsed_quarantine.txt").read_text(
            encoding="utf-8"
        )
