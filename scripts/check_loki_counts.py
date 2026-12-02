"""Đối chiếu số dòng BGL theo severity/component giữa pandas và Loki."""

import argparse
import sys
import time
from pathlib import Path
from typing import Dict

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.loki import LokiClient


MAX_QUERY_WINDOW_SEC = 7 * 24 * 60 * 60


def _duration(seconds: int) -> str:
    """Đổi số giây thành duration hợp lệ cho LogQL."""
    return f"{seconds}s"


def _series_counts(response: dict, label: str) -> Dict[str, int]:
    """Đọc kết quả matrix/vector LogQL thành map nhãn -> số dòng."""
    data = response.get("data", {})
    result = data.get("result", [])
    counts: Dict[str, int] = {}
    for series in result:
        key = str(series.get("metric", {}).get(label, ""))
        values = series.get("values") or []
        if not values and series.get("value"):
            values = [series["value"]]
        if values:
            counts[key] = counts.get(key, 0) + int(float(values[-1][1]))
    return counts


def _query_partitioned(client: LokiClient, label: str, start: int, end: int):
    """Đếm log theo nhãn bằng các nửa khoảng [left, right) rời nhau, tối đa 7 ngày mỗi truy vấn."""
    totals: Dict[str, int] = {}
    # Mốc biên: thử nghiệm trên Loki 2.9 cho thấy dòng có ts trùng ĐÚNG mốc đầu hoặc mốc cuối
    # của [d] có thể bị loại. Log BGL luôn có ts nguyên giây, nên ta đặt mốc ở nửa giây:
    # truy vấn tại t = right - 0.5 với d = right - left giây -> khoảng (left-0.5, right-0.5),
    # chứa đúng các giây nguyên left .. right-1, không phụ thuộc cách Loki xử lý biên.
    left = start
    stop = end + 1
    elapsed = 0.0
    requests_count = 0
    while left < stop:
        right = min(left + MAX_QUERY_WINDOW_SEC, stop)
        duration = right - left
        logql = (
            f'sum by ({label}) '
            f'(count_over_time({{source="bgl"}}[{_duration(duration)}]))'
        )
        t0 = time.perf_counter()
        response = client.query_instant(logql, right - 0.5, limit=5000)
        elapsed += time.perf_counter() - t0
        requests_count += 1
        for key, count in _series_counts(response, label).items():
            totals[key] = totals.get(key, 0) + count
        left = right
    return totals, elapsed, requests_count


def _comparison(name: str, pandas_counts: pd.Series, loki_counts: Dict[str, int]):
    keys = sorted(set(map(str, pandas_counts.index)) | set(loki_counts))
    return [
        {
            "dimension": name,
            "value": key,
            "pandas": int(pandas_counts.get(key, 0)),
            "loki": int(loki_counts.get(key, 0)),
            "match": int(pandas_counts.get(key, 0)) == int(loki_counts.get(key, 0)),
        }
        for key in keys
    ]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Đối chiếu số lượng log BGL trong Loki")
    parser.add_argument("--input", default="data/processed/bgl_parsed.csv")
    parser.add_argument("--limit", type=int, default=474795)
    parser.add_argument("--url", default="http://127.0.0.1:3100")
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error("--limit phải lớn hơn 0")
    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = PROJECT_ROOT / input_path

    df = pd.read_csv(
        input_path,
        usecols=["ts_epoch", "source", "component", "severity_raw"],
        dtype={"ts_epoch": "int64"},
        keep_default_na=False,
        nrows=args.limit,
    )
    if df.empty:
        raise SystemExit("Không có dòng dữ liệu để đối chiếu")
    start, end = int(df["ts_epoch"].min()), int(df["ts_epoch"].max())
    client = LokiClient(base_url=args.url)
    if not client.ready():
        message = f"Loki chưa sẵn sàng tại {args.url}/ready; không thể chạy truy vấn đối chiếu."
        report_path = PROJECT_ROOT / "reports" / "loki" / "h9_benchmark.txt"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("\n".join([
            "===== H9 Loki Count Benchmark =====",
            f"Input: {input_path}",
            f"Rows: {len(df):,}; ts_epoch: {start} .. {end}",
            message,
        ]) + "\n", encoding="utf-8")
        raise SystemExit(message)

    sev_counts, sev_seconds, sev_queries = _query_partitioned(client, "severity", start, end)
    comp_counts, comp_seconds, comp_queries = _query_partitioned(client, "component", start, end)
    rows = _comparison("severity", df["severity_raw"].value_counts(), sev_counts)
    rows += _comparison("component", df["component"].value_counts(), comp_counts)
    results = pd.DataFrame(rows)
    results["pandas - loki"] = results["pandas"] - results["loki"]

    report = [
        "===== H9 Loki Count Benchmark =====",
        f"Input: {input_path}",
        f"Rows: {len(df):,}; ts_epoch: {start} .. {end}",
        f"Severity queries: {sev_queries}; elapsed: {sev_seconds:.3f}s",
        f"Component queries: {comp_queries}; elapsed: {comp_seconds:.3f}s",
        "",
        results.to_string(index=False),
        "",
        f"All counts match: {bool(results['match'].all())}",
    ]
    text = "\n".join(report)
    print(text)
    report_path = PROJECT_ROOT / "reports" / "loki" / "h9_benchmark.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(text + "\n", encoding="utf-8")
    print(f"Đã ghi báo cáo: {report_path}")


if __name__ == "__main__":
    main()
