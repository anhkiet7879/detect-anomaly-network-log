"""
test_alert_links_sql_parity.py — So khớp build_loki_query (H11) với hàm SQL public.alert_loki_bounds (P6/P7, PR #103).

Cần PostgreSQL đã nạp database/init.sql có hàm alert_loki_bounds. Không có thì test tự skip.
Chạy (PowerShell/cmd, Postgres của docker compose cổng 5433):
  set N310_TEST_PG_DSN=postgresql://vnpt:<mật khẩu>@localhost:5433/vnpt_log
  python -m pytest -q tests/test_alert_links_sql_parity.py
"""

import itertools
import json
import os

import pytest

from src.service.alert_links import JSONB_LOADS, build_loki_query

psycopg = pytest.importorskip("psycopg")
from psycopg.types.json import set_json_loads  # noqa: E402
DSN = os.environ.get("N310_TEST_PG_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="Chưa đặt N310_TEST_PG_DSN")

EPOCHS = [None, 1118765100, 1118765100.0, 1118765100.5, "1118765100", True, 0, -1,
          -62135596800, -62135596801, 253402300799, 253402300800, 253402300499,
          -9223372036, -9223372037, 9223372036, 9223372037, 9223371736, 1e20]
DURATIONS = [None, 300, 300.0, 300.5, 0, -5, "300", True, 86400, 18446744072]
DEDUP = [None, (1118765100, 1118766000), (1118766000, 1118765100), (1118764800, 1118765100.5),
         ("1118765100", 1118766000), (1118765100, 253402300799), (-9223372036, 9223372036),
         (1118764200, 1118764500), (1118766600, 1118767200)]
ALERT_EPOCHS = [1118765100, 0, 253402300799, 253402300800, 9223372036, 9223372037, -9223372037]
# JSON viết tay có số thập phân nhiều chữ số hơn float64 giữ được (review #105 của Khang):
# json.loads mặc định làm tròn thành số nguyên, PostgreSQL thì không.
RAW_NUMBERS = ["1118765100.00000001", "1118765099.99999999", "1118765100.000000000000",
               "1.1187651E+9", "11187651000E-1", "1118765100.5"]
RAW_DURATIONS = ["600.00000000000001", "299.99999999999999", "300.000", "3E+2"]


def _cases():
    # Dùng đủ ALERT_EPOCHS (kể cả 253402300800 ngoài khoảng UTC) để thử nhánh dedup khi
    # không có đầu cửa sổ hợp lệ (review #105 của Kiệt).
    for win_ts, dur, dd, alert_ts in itertools.product(EPOCHS[:10], DURATIONS, DEDUP, ALERT_EPOCHS):
        yield win_ts, dur, dd, alert_ts
    for win_ts, alert_ts in itertools.product(EPOCHS, ALERT_EPOCHS):
        yield win_ts, 300, None, alert_ts


def _evidence(win_ts, dur, dd):
    window = {}
    if win_ts is not None:
        window["ts_epoch"] = win_ts
    if dur is not None:
        window["duration_sec"] = dur
    ev = {"window": window}
    if dd is not None:
        ev["deduplication"] = {"first_ts_epoch": dd[0], "last_ts_epoch": dd[1]}
    return ev


def _raw_payloads():
    """Chuỗi JSON thô (không qua json.dumps) để giữ nguyên chữ số."""
    for num in RAW_NUMBERS:
        yield '{"window": {"ts_epoch": %s, "duration_sec": 300}}' % num
        yield ('{"window": {"ts_epoch": 1118765400}, "deduplication": '
               '{"first_ts_epoch": %s, "last_ts_epoch": 1118766000}}' % num)
        yield ('{"window": {"ts_epoch": 1118765400}, "deduplication": '
               '{"first_ts_epoch": 1118764800, "last_ts_epoch": %s}}' % num)
    for dur in RAW_DURATIONS:
        yield '{"window": {"ts_epoch": 1118765400, "duration_sec": %s}}' % dur


def _python_bounds(alert_ts, evidence):
    try:
        q = build_loki_query({"source": "bgl", "ts_epoch": alert_ts, "evidence": evidence})
    except ValueError:
        return (None, None)
    return (q["start_epoch"], q["end_epoch"])


def test_python_matches_sql_alert_loki_bounds():
    with psycopg.connect(DSN) as conn:
        exists = conn.execute("SELECT to_regproc('public.alert_loki_bounds') IS NOT NULL").fetchone()[0]
        if not exists:
            pytest.skip("DB chưa có hàm alert_loki_bounds (PR #103)")
        set_json_loads(JSONB_LOADS, conn)  # đọc JSONB giống AlertRepository
        payloads = [(json.dumps(_evidence(win_ts, dur, dd)), alert_ts)
                    for win_ts, dur, dd, alert_ts in _cases()]
        payloads += [(raw, alert_ts) for raw in _raw_payloads() for alert_ts in (1118765400, 253402300800)]
        mismatches = []
        n = 0
        for payload, alert_ts in payloads:
            # Đọc evidence qua PostgreSQL (không json.loads phía Python) để giữ đúng đường dữ liệu của API.
            evidence = conn.execute("SELECT %s::jsonb", (payload,)).fetchone()[0]
            sql = conn.execute(
                "SELECT start_epoch, end_epoch FROM public.alert_loki_bounds(%s::bigint, %s::jsonb)",
                (alert_ts, payload),
            ).fetchone()
            py = _python_bounds(alert_ts, evidence)
            n += 1
            if tuple(sql) != py:
                mismatches.append((alert_ts, payload, tuple(sql), py))
    assert n > 1000
    assert not mismatches, f"{len(mismatches)}/{n} khác nhau, ví dụ: {mismatches[:5]}"
