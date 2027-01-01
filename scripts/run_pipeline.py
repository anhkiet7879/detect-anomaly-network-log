"""Fit a BGL bundle or run batch detection against a saved bundle."""

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline import fit_bgl_bundle, run_bgl_pipeline


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    fit = commands.add_parser("fit-bundle", help="Fit and save a clean training bundle")
    run = commands.add_parser("run", help="Detect anomalies using a frozen bundle")
    for command in (fit, run):
        command.add_argument("--max-lines", type=int)
        command.add_argument("--quarantine", dest="quarantine_path")
        command.add_argument("--detection-config", dest="detection_config")
    fit.set_defaults(action=fit_bgl_bundle)
    fit.add_argument("--input", "--log", dest="input_path", required=True)
    fit.add_argument("--bundle-dir", dest="output_dir", default="models/bgl")
    fit.add_argument("--train-ratio", type=float, default=0.8)
    fit.add_argument("--buffer-gap-mins", type=float, default=60)
    fit.add_argument("--episodes", dest="episodes_path")
    fit.add_argument("--min-train-rows", type=int, default=50)
    fit.add_argument("--source", default="bgl")

    run.set_defaults(action=run_bgl_pipeline)
    inputs = run.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--log", dest="log_path")
    inputs.add_argument("--csv", dest="csv_path")
    run.add_argument("--bundle-dir", default="models/bgl")
    run.add_argument(
        "--strict-config", action="store_true",
        help="Reject legacy bundles missing freeze metadata and any detection.yaml SHA-256 drift "
             "before processing input, including when --detection-config is supplied.",
    )
    run.add_argument("--source")
    run.add_argument("--start-line", type=int, default=0)
    run.add_argument(
        "--push-loki", dest="push_to_loki", action="store_true",
        help="Push parsed log lines to Grafana Loki after PostgreSQL commit (if enabled). "
             "Note: the overlap guard only checks PostgreSQL public.log_windows "
             "and cannot detect logs already present in Loki.",
    )
    run.add_argument("--loki-url")
    run.add_argument("--loki-batch-size", type=int, default=5000)
    run.add_argument(
        "--loki-skip-pushed", type=int, default=0,
        help="Skip the first N parsed lines AFTER sorting by (ts_epoch, line_no) when resuming a partial Loki push. "
             "Requires --push-loki and cannot be combined with --write-pg.",
    )
    run.add_argument("--write-pg", action="store_true")
    run.add_argument(
        "--no-overlap-check", dest="check_overlap", action="store_false",
        help="Skip PostgreSQL overlap and replay checks, including for Loki-only pushes. "
             "The overlap check inspects only PostgreSQL public.log_windows, not Loki. "
             "For consecutive runs, align --start-line to a window boundary (multiples of window_duration_sec, "
             "default 5 minutes).",
    )
    run.add_argument(
        "--on-overlap", choices=("error", "allow"), default="error",
        help="Use allow only for full-batch replay of the same file and window range. "
             "Partial windows and cuts through a deduplicated incident are rejected.",
    )
    run.add_argument("--include-ground-truth", action="store_true")
    run.add_argument("--pg-chunk-size", type=int, default=1000)
    run.add_argument("--out-alerts-json")
    run.add_argument("--disable-template-rules", dest="enable_template_rules", action="store_false")

    options = vars(parser.parse_args(argv))
    action = options.pop("action")
    try:
        summary = action(**options)
        print(json.dumps(summary.to_dict(), ensure_ascii=False))
    except Exception as exc:
        print(f"Pipeline failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
