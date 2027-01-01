"""Tạo payload Loki và gọi HTTP Push/Query API."""

import json
import math
import time
from typing import Any, Dict, List, Optional

import pandas as pd
import requests


REQUIRED_COLUMNS = {
    "line_no", "source", "ts_epoch", "node", "component", "severity_raw", "message"
}


def build_streams(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Gom DataFrame thành Loki streams theo source/severity/component.

    Đầu vào là các dòng log đã parse; đầu ra là danh sách stream với timestamp
    nanosecond và JSON line gọn, không chứa ground-truth.
    """
    missing = sorted(REQUIRED_COLUMNS.difference(df.columns))
    if missing:
        raise ValueError(f"Thiếu cột bắt buộc: {', '.join(missing)}")

    if df.empty:
        return []

    epochs: List[int] = []
    for value in df["ts_epoch"].tolist():
        if isinstance(value, bool):
            raise ValueError("Cột ts_epoch phải chứa giá trị số hữu hạn dạng giây epoch")
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Cột ts_epoch phải chứa giá trị số hữu hạn dạng giây epoch") from exc
        if not math.isfinite(number) or not number.is_integer():
            raise ValueError("Cột ts_epoch phải chứa số giây epoch nguyên, hữu hạn")
        epochs.append(int(number))

    work = df.reset_index(drop=True)
    work["__loki_epoch"] = epochs
    streams: List[Dict[str, Any]] = []
    labels = ["source", "severity_raw", "component"]

    # sort=False giữ thứ tự xuất hiện của stream; từng stream vẫn sắp xếp theo
    # timestamp và line_no để Loki nhận dữ liệu theo trình tự.
    grouped = work.groupby(labels, sort=False, dropna=False)
    for key, group in grouped:
        source, severity, component = key
        group = group.assign(__loki_line_no=pd.to_numeric(group["line_no"], errors="raise"))
        group = group.sort_values(["__loki_epoch", "__loki_line_no"], kind="stable")
        values = []
        for record in group.to_dict(orient="records"):
            epoch = int(record["__loki_epoch"])
            log_line = {
                "line_no": record["line_no"],
                "node": record["node"],
                "component": record["component"],
                "severity": record["severity_raw"],
                "message": record["message"],
            }
            values.append([
                str(epoch * 1_000_000_000),
                json.dumps(log_line, ensure_ascii=False, separators=(",", ":")),
            ])
        streams.append({
            "stream": {
                "source": str(source),
                "severity": str(severity),
                "component": str(component),
            },
            "values": values,
        })
    return streams


def build_payload(df: pd.DataFrame) -> Dict[str, Any]:
    """Tạo body JSON cho Loki Push API từ các dòng log đầu vào."""
    return {"streams": build_streams(df)}


class LokiClient:
    """HTTP client nhỏ cho Loki Push API và range query."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:3100",
        timeout: float = 30,
        max_retries: int = 5,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries

    def ready(self) -> bool:
        """Kiểm tra endpoint /ready; trả True nếu Loki phản hồi HTTP 200."""
        try:
            response = requests.get(f"{self.base_url}/ready", timeout=self.timeout)
        except requests.RequestException:
            return False
        return response.status_code == 200 and "ready" in response.text.lower()

    def push(self, df: pd.DataFrame) -> int:
        """Gửi DataFrame lên Loki; trả số dòng log, retry 429/5xx có backoff."""
        payload = build_payload(df)
        row_count = len(df)
        url = f"{self.base_url}/loki/api/v1/push"
        for attempt in range(self.max_retries + 1):
            response = requests.post(url, json=payload, timeout=self.timeout)
            if 200 <= response.status_code < 300:
                return row_count
            if response.status_code == 429 or 500 <= response.status_code < 600:
                if attempt < self.max_retries:
                    time.sleep(min(0.5 * (2 ** attempt), 30.0))
                    continue
            raise requests.HTTPError(
                f"Loki push thất bại (HTTP {response.status_code}): {response.text}",
                response=response,
            )
        raise RuntimeError("Loki push thất bại sau số lần retry tối đa")

    def flush(self) -> int:
        """Ép ingester ghi mọi chunk đang giữ trong bộ nhớ xuống store (POST /flush).

        Bắt buộc với log lịch sử (BGL 2005): truy vấn khoảng thời gian cũ chỉ đọc từ
        store, nên phần đuôi mỗi stream còn trong bộ nhớ sẽ không truy vấn được
        (đo được: thiếu 512/1.050.000 dòng, hiện đủ ngay sau khi flush).
        Trả mã HTTP (204 = thành công).
        """
        response = requests.post(f"{self.base_url}/flush", timeout=self.timeout)
        if not response.ok:
            raise requests.HTTPError(
                f"Loki flush thất bại (HTTP {response.status_code}): {response.text}",
                response=response,
            )
        return response.status_code

    def query_range(
        self,
        logql: str,
        start_epoch: int,
        end_epoch: int,
        limit: int = 1000,
        step: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Gọi Loki query_range; thời gian đầu vào là epoch giây, gửi dưới dạng ns."""
        params: Dict[str, Any] = {
            "query": logql,
            "start": str(int(start_epoch) * 1_000_000_000),
            "end": str(int(end_epoch) * 1_000_000_000),
            "limit": limit,
        }
        if step is not None:
            params["step"] = step
        response = requests.get(
            f"{self.base_url}/loki/api/v1/query_range",
            params=params,
            timeout=self.timeout,
        )
        if not response.ok:
            raise requests.HTTPError(
                f"Loki query_range thất bại (HTTP {response.status_code}): {response.text}",
                response=response,
            )
        return response.json()

    def query_instant(self, logql: str, time_epoch: float, limit: int = 1000) -> Dict[str, Any]:
        """Gọi Loki instant query tại epoch giây (cho phép lẻ, vd 1117959471.5), gửi dạng ns."""
        response = requests.get(
            f"{self.base_url}/loki/api/v1/query",
            params={
                "query": logql,
                "time": str(int(round(float(time_epoch) * 1_000_000_000))),
                "limit": limit,
            },
            timeout=self.timeout,
        )
        if not response.ok:
            raise requests.HTTPError(
                f"Loki query thất bại (HTTP {response.status_code}): {response.text}",
                response=response,
            )
        return response.json()
