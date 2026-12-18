"""Tạo đường dẫn sang log thô trên Loki cho một alert (H11).

Hàm thuần Python, không gọi mạng: API chỉ trả câu LogQL + khoảng thời gian,
kỹ sư tự mở trong Grafana Explore để xem log quanh cảnh báo.

Cách tính khoảng thời gian ĐỒNG BỘ với hàm SQL `public.alert_loki_bounds`
(database/init.sql, PR #103) mà dashboard P6/P7 dùng, để API và Grafana mở cùng một khoảng log.
"""

import functools
import json
import math
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from numbers import Real
from typing import Any, Dict, Mapping, Optional

DEFAULT_WINDOW_SEC = 300
# Nhãn Loki đẩy ở H9 chỉ gồm chữ, số, gạch dưới/gạch ngang; giá trị khác bị từ chối
# để chuỗi LogQL trả về không bị chèn thêm điều kiện.
SAFE_LABEL_VALUE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")

# Mốc giây biểu diễn được bằng datetime UTC (0001-01-01T00:00:00Z .. 9999-12-31T23:59:59Z).
MIN_UTC_EPOCH = -62_135_596_800
MAX_UTC_EPOCH = 253_402_300_799
# Loki 2.9.2 đọc start/end dạng nanosecond int64 -> giây nguyên phải nằm trong khoảng này
# (khoảng 1677-09-21 .. 2262-04-11).
MIN_LOKI_EPOCH = -9_223_372_036
MAX_LOKI_EPOCH = 9_223_372_036

_EPOCH0 = datetime(1970, 1, 1, tzinfo=timezone.utc)

# Đọc JSONB với số thập phân dạng Decimal (review #105 của Khang): json.loads mặc định đổi
# 1118765100.00000001 thành float 1118765100.0 nên bị nhận nhầm là giây nguyên, trong khi
# PostgreSQL so sánh bằng numeric chính xác. Repository dùng loader này khi đọc chi tiết alert.
JSONB_LOADS = functools.partial(json.loads, parse_float=Decimal)


def plain_json_numbers(value: Any) -> Any:
    """Đổi Decimal (từ JSONB_LOADS) về float như json.loads mặc định, để API trả evidence như cũ."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: plain_json_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [plain_json_numbers(item) for item in value]
    return value


def _iso_utc(epoch: int) -> str:
    # Không dùng datetime.fromtimestamp: trên Windows nó ném OSError với mốc âm/rất lớn
    # (lỗi HTTP 500 Phước báo). Cộng timedelta cho kết quả như nhau trên mọi hệ điều hành.
    return (_EPOCH0 + timedelta(seconds=epoch)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _whole_seconds(value: Any) -> Optional[int]:
    """Số giây NGUYÊN hoặc None. Giống `jsonb_typeof = 'number' AND x = trunc(x)` bên SQL:
    bool, chuỗi, NaN/Inf và số có phần thập phân (300.5) đều coi là không hợp lệ,
    KHÔNG cắt phần thập phân như bản cũ."""
    if isinstance(value, Decimal):
        # Decimal giữ nguyên chữ số trong JSONB -> so sánh chính xác như numeric bên SQL.
        if not value.is_finite() or value != value.to_integral_value():
            return None
        return int(value)
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    if isinstance(value, int):
        return int(value)
    as_float = float(value)
    if not math.isfinite(as_float) or not as_float.is_integer():
        return None
    return int(as_float)


def _in_range(value: Optional[int], low: int, high: int) -> bool:
    return value is not None and low <= value <= high


def build_loki_query(alert: Mapping[str, Any]) -> Dict[str, Any]:
    """Trả {logql, start, end, start_epoch, end_epoch} cho alert.

    Khoảng thời gian [start, end) — cùng quy tắc với `alert_loki_bounds`:
    - Đầu cửa sổ đại diện: evidence.window.ts_epoch nếu là giây nguyên trong khoảng UTC,
      nếu không thì alerts.ts_epoch. Cả hai không hợp lệ -> không có đầu cửa sổ; khi đó chỉ
      dedup hợp lệ mới cho ra khoảng [first, last + duration) (như least/greatest bỏ qua NULL bên SQL).
    - Độ dài cửa sổ: evidence.window.duration_sec nếu là giây nguyên >= 1, nếu không 300 s.
    - Dedup hợp lệ (first/last nguyên, first <= last, trong khoảng UTC): bao cả cửa sổ đại diện
      lẫn toàn bộ sự cố: [min(window, first), max(window, last) + duration).
    - Khoảng phải nằm trong giới hạn nanosecond int64 của Loki.
    Không tạo được khoảng hợp lệ -> ValueError; API bắt lỗi và trả loki_query = null,
    alert vẫn hiển thị bình thường (không HTTP 500).
    """
    source = str(alert.get("source") or "")
    if not SAFE_LABEL_VALUE.match(source):
        raise ValueError(f"source không hợp lệ cho LogQL: {source!r}")

    evidence = alert.get("evidence") if isinstance(alert.get("evidence"), Mapping) else {}
    window = evidence.get("window") if isinstance(evidence.get("window"), Mapping) else {}
    dedup = evidence.get("deduplication") if isinstance(evidence.get("deduplication"), Mapping) else {}

    window_start = _whole_seconds(window.get("ts_epoch"))
    if not _in_range(window_start, MIN_UTC_EPOCH, MAX_UTC_EPOCH):
        window_start = _whole_seconds(alert.get("ts_epoch"))
        if not _in_range(window_start, MIN_UTC_EPOCH, MAX_UTC_EPOCH):
            # Chưa kết luận ở đây: SQL dùng least/greatest (bỏ qua NULL), nên dedup hợp lệ
            # vẫn cho ra khoảng dù không có đầu cửa sổ hợp lệ (review #105 của Kiệt).
            window_start = None

    duration = _whole_seconds(window.get("duration_sec"))
    if not _in_range(duration, 1, MAX_UTC_EPOCH - MIN_UTC_EPOCH):
        duration = DEFAULT_WINDOW_SEC

    first = _whole_seconds(dedup.get("first_ts_epoch"))
    last = _whole_seconds(dedup.get("last_ts_epoch"))
    if _in_range(first, MIN_UTC_EPOCH, MAX_UTC_EPOCH) and _in_range(last, first, MAX_UTC_EPOCH):
        if window_start is None:
            start, end = first, last + duration
        else:
            start = min(window_start, first)
            end = max(window_start, last) + duration
    elif window_start is not None:
        start = window_start
        end = window_start + duration
    else:
        raise ValueError("Không có mốc thời gian hợp lệ cho alert")

    if not (
        _in_range(start, MIN_LOKI_EPOCH, MAX_LOKI_EPOCH)
        and _in_range(end, MIN_LOKI_EPOCH, MAX_LOKI_EPOCH)
        and start < end
    ):
        raise ValueError(f"Khoảng [{start}, {end}) vượt giới hạn truy vấn của Loki")

    return {
        "logql": f'{{source="{source}"}}',
        "start": _iso_utc(start),
        "end": _iso_utc(end),
        "start_epoch": start,
        "end_epoch": end,
    }
