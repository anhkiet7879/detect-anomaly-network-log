"""Đọc CSV BGL theo khối và đẩy log đã chuẩn hóa lên Loki."""

import argparse
import os
import sys
import time
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.loki import LokiClient


COLUMNS = ["line_no", "source", "ts_epoch", "node", "component", "severity_raw", "message"]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Đẩy một phần log BGL lên Loki")
    parser.add_argument("--input", default="data/processed/bgl_parsed.csv")
    parser.add_argument("--limit", type=int, default=474795,
                        help="Chỉ số dòng kết thúc (không gồm), tính từ đầu file; số dòng đẩy = limit - start")
    parser.add_argument("--start", type=int, default=0,
                        help="Bỏ qua N dòng dữ liệu đầu (đẩy nối tiếp). Loki từ chối log cũ hơn dòng mới nhất của stream quá ~1 giờ.")
    parser.add_argument("--batch-size", type=int, default=5000)
    parser.add_argument("--url", default="http://127.0.0.1:3100")
    parser.add_argument("--no-flush", action="store_true",
                        help="Không gọi POST /flush sau khi đẩy (mặc định có, cần cho log lịch sử)")
    args = parser.parse_args()
    if args.limit <= 0 or args.batch_size <= 0:
        parser.error("--limit và --batch-size phải lớn hơn 0")
    if not 0 <= args.start < args.limit:
        parser.error("--start phải >= 0 và nhỏ hơn --limit")

    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = PROJECT_ROOT / input_path
    client = LokiClient(base_url=args.url)
    started = time.perf_counter()
    if not client.ready():
        elapsed = time.perf_counter() - started
        message = f"Loki chưa sẵn sàng tại {args.url}/ready"
        summary = "\n".join([
            "===== H9 Loki Push Summary =====",
            f"Input: {input_path}",
            f"Rows read: 0",
            f"Rows pushed: 0",
            f"Batches: 0",
            f"Elapsed seconds: {elapsed:.3f}",
            "Rate rows/sec: 0.0",
            "ts_epoch min: n/a",
            "ts_epoch max: n/a",
            f"Error: {message}",
        ])
        report_path = PROJECT_ROOT / "reports" / "loki" / "h9_push_summary.txt"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(summary + "\n", encoding="utf-8")
        print(summary)
        print(f"Đã ghi báo cáo: {report_path}")
        raise SystemExit(message)

    rows_read = rows_pushed = batches = 0
    min_epoch = max_epoch = None
    print(f"Đọc {input_path}; dòng {args.start:,} → {args.limit:,}, mỗi lô {args.batch_size:,} dòng")
    for chunk in pd.read_csv(
        input_path,
        usecols=COLUMNS,
        dtype={"line_no": "int64", "ts_epoch": "int64"},
        keep_default_na=False,
        chunksize=args.batch_size,
        skiprows=range(1, args.start + 1),   # giữ dòng tiêu đề
        nrows=args.limit - args.start,
    ):
        rows_read += len(chunk)
        if chunk.empty:
            continue
        pushed = client.push(chunk)
        rows_pushed += pushed
        batches += 1
        lo, hi = int(chunk["ts_epoch"].min()), int(chunk["ts_epoch"].max())
        min_epoch = lo if min_epoch is None else min(min_epoch, lo)
        max_epoch = hi if max_epoch is None else max(max_epoch, hi)
        if batches % 20 == 0 or rows_read >= args.limit - args.start:
            print(f"  Đã đẩy {rows_pushed:,}/{args.limit - args.start:,} dòng ({batches} lô)", flush=True)

    if not args.no_flush and rows_pushed:
        # Log lịch sử: truy vấn khoảng thời gian cũ chỉ đọc store -> ép ghi phần còn trong bộ nhớ.
        status = client.flush()
        print(f"Đã gọi POST /flush (HTTP {status})")

    elapsed = time.perf_counter() - started
    rate = rows_pushed / elapsed if elapsed else 0.0
    summary = "\n".join([
        "===== H9 Loki Push Summary =====",
        f"Input: {input_path}",
        f"Line range: {args.start:,} -> {args.limit:,}",
        f"Rows read: {rows_read:,}",
        f"Rows pushed: {rows_pushed:,}",
        f"Batches: {batches:,}",
        f"Elapsed seconds: {elapsed:.3f}",
        f"Rate rows/sec: {rate:.1f}",
        f"ts_epoch min: {min_epoch if min_epoch is not None else 'n/a'}",
        f"ts_epoch max: {max_epoch if max_epoch is not None else 'n/a'}",
        f"Flush: {'no' if args.no_flush else 'yes'}",
    ])
    print("\n" + summary)
    report_path = PROJECT_ROOT / "reports" / "loki" / "h9_push_summary.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(summary + "\n", encoding="utf-8")
    print(f"Đã ghi báo cáo: {report_path}")


if __name__ == "__main__":
    main()
