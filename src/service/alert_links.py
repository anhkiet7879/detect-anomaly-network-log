"""Tạo đường dẫn sang log thô trên Loki cho một alert (H11).

Hàm thuần Python, không gọi mạng: API chỉ trả câu LogQL + khoảng thời gian,
kỹ sư tự mở trong Grafana Explore để xem log quanh cảnh báo.
"""

import re
from datetime import datetime, timezone
from typing import Any, Dict, Mapping

DEFAULT_WINDOW_SEC = 300
# Nhãn Loki đẩy ở H9 chỉ gồm chữ, số, gạch dưới/gạch ngang; giá trị khác bị từ chối
# để chuỗi LogQL trả về không bị chèn thêm điều kiện.
SAFE_LABEL_VALUE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _iso_utc(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    return None


def build_loki_query(alert: Mapping[str, Any]) -> Dict[str, Any]:
    """Trả {logql, start, end, start_epoch, end_epoch} cho alert.

    Khoảng thời gian (start gồm, end không gồm):
    - Alert đã gộp (evidence.deduplication): từ first_ts_epoch tới last_ts_epoch + độ dài cửa sổ.
    - Alert một cửa sổ: [evidence.window.ts_epoch, + duration_sec).
    - Thiếu evidence: dùng ts_epoch của alert và cửa sổ mặc định 300 s.
    """
    source = str(alert.get("source") or "")
    if not SAFE_LABEL_VALUE.match(source):
        raise ValueError(f"source không hợp lệ cho LogQL: {source!r}")

    evidence = alert.get("evidence") if isinstance(alert.get("evidence"), Mapping) else {}
    window = evidence.get("window") if isinstance(evidence.get("window"), Mapping) else {}
    dedup = evidence.get("deduplication") if isinstance(evidence.get("deduplication"), Mapping) else {}

    window_sec = _as_int(window.get("duration_sec"))
    if window_sec is None or window_sec <= 0:
        window_sec = DEFAULT_WINDOW_SEC

    start = _as_int(window.get("ts_epoch"))
    if start is None:
        start = int(alert["ts_epoch"])
    end = start + window_sec

    first = _as_int(dedup.get("first_ts_epoch"))
    last = _as_int(dedup.get("last_ts_epoch"))
    if first is not None and last is not None and last >= first:
        start = min(start, first)
        end = max(end, last + window_sec)

    return {
        "logql": f'{{source="{source}"}}',
        "start": _iso_utc(start),
        "end": _iso_utc(end),
        "start_epoch": start,
        "end_epoch": end,
    }
