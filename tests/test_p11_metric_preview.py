"""P11 normalized CSV preview (no raw data and no database writes)."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from scripts.p11_metric_preview import FIELDS, main, preview
from src.storage.metric_windows import MetricWindowConflict

HEADER = ",".join(FIELDS) + "\n"
ROW = "telecomts,fixture-a,1735689600000,RSRP,dBm,-90.5\n"


class TestMetricPreview(unittest.TestCase):
    def run_preview(self, content, **kwargs):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "normalized.csv"
            path.write_text(content, encoding="utf-8")
            return preview(path, **kwargs)

    def test_missing_zero_duplicate_and_boundary(self):
        result = self.run_preview(
            "\ufeff" + HEADER + ROW + ROW
            + "telecomts,fixture-a,1735689600100,RSRP,dBm,\n"
            + "telecomts,fixture-a,1735689600200,RSRP,dBm,0\n"
            + "telecomts,fixture-a,1735689900000,RSRP,dBm,-10\n"
        )
        self.assertEqual((result["input_samples"], result["unique_samples"]), (5, 4))
        first, second = result["windows"]
        self.assertEqual((first["sample_count"], first["valid_count"], first["mean_value"]), (3, 2, -45.25))
        self.assertEqual(second["window_start_epoch"], first["window_start_epoch"] + 300)

    def test_quoted_series_unicode_and_empty_unit(self):
        result = self.run_preview(HEADER + 'vnpt,"site, A Việt",1735689600000,kpi,,1.25e1\n')
        window, = result["windows"]
        self.assertEqual((window["series_key"], window["unit"], window["mean_value"]), ("site, A Việt", "", 12.5))

    def test_all_missing_remains_null(self):
        result = self.run_preview(HEADER + "vnpt,fixture,1735689600000,kpi,,\n")
        window, = result["windows"]
        self.assertEqual(window["valid_count"], 0)
        self.assertIsNone(window["mean_value"])

    def test_header_and_column_count_rejected(self):
        for content in ("node,timestamp,value\na,1,2\n", HEADER + ROW.rstrip() + ",extra\n",
                        HEADER + "vnpt,fixture,1735689600000,kpi,unit\n", HEADER + "\n",
                        HEADER + 'vnpt,"unclosed\n'):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.run_preview(content)

    def test_invalid_timestamp(self):
        for value in ("1.0", "1e3", " true", "253402300800000"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.run_preview(HEADER + f"vnpt,fixture,{value},kpi,,1\n")

    def test_invalid_metric_numbers(self):
        for value in ("NaN", "Infinity", "true", "1 2", "1_000", " -1", "9007199254740993",
                      "9.007199254740993e15", "1e309", "-1e-1000", "1e999999999999999999999"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.run_preview(HEADER + f"vnpt,fixture,1735689600000,kpi,,{value}\n")

    def test_exact_large_integer_and_fraction(self):
        result = self.run_preview(HEADER + "vnpt,fixture,1735689600000,kpi,,9007199254740994\n")
        self.assertEqual(result["windows"][0]["mean_value"], 9007199254740994)

    def test_conflict_and_limit_fail_full_batch(self):
        with self.assertRaises(MetricWindowConflict):
            self.run_preview(HEADER + ROW + ROW.replace("-90.5", "-91"))
        with self.assertRaisesRegex(ValueError, "Sample limit exceeded"):
            self.run_preview(HEADER + ROW + ROW, max_samples=1)

    def test_empty_input_and_invalid_limit(self):
        self.assertEqual(self.run_preview(HEADER), {"input_samples": 0, "unique_samples": 0, "windows": []})
        with self.assertRaises(ValueError):
            self.run_preview(HEADER, max_samples=0)

    def test_cli_no_output_on_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "normalized.csv"
            path.write_text(HEADER + ROW, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["--csv", str(path)]), 0)
            self.assertEqual(json.loads(stdout.getvalue())["input_samples"], 1)
            path.write_text(HEADER + ROW.replace("-90.5", "NaN"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(main(["--csv", str(path)]), 1)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("P11 preview failed", stderr.getvalue())
