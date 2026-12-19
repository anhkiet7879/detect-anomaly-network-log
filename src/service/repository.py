"""Truy vấn danh sách alert bằng SQL tham số hóa."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from fastapi import Depends
from psycopg import Connection
from psycopg.types.json import set_json_loads

from src.service.alert_links import JSONB_LOADS
from src.service.db import get_db


@dataclass
class AlertFilters:
    from_epoch: Optional[int] = None
    to_epoch: Optional[int] = None
    source: Optional[str] = None
    severity: Optional[List[str]] = None
    min_severity_score: Optional[int] = None
    detector: Optional[str] = None
    alert_type: Optional[str] = None
    status: Optional[List[str]] = None
    min_score: Optional[float] = None
    sort: str = "ts_desc"
    limit: int = 50
    offset: int = 0


LIST_COLUMNS = (
    "alert_id, ts_epoch, ts_utc, source, detector, alert_type, severity, "
    "severity_score, score, threshold, title, playbook_id, status, operator_label"
)

DETAIL_COLUMNS = (
    LIST_COLUMNS + ", description, evidence, dedup_key, created_at, operator_note, reviewed_at"
)

# Chỉ 3 cột này được sửa qua PATCH feedback; tên cột lấy từ whitelist, giá trị qua params.
FEEDBACK_COLUMNS = ("status", "operator_label", "operator_note")

SORT_SQL = {
    "ts_desc": "ts_epoch DESC, alert_id DESC",
    "ts_asc": "ts_epoch ASC, alert_id ASC",
    "severity_desc": "severity_score DESC, ts_epoch DESC, alert_id DESC",
}


def build_alert_list_query(filters: AlertFilters) -> Tuple[str, str, Dict[str, Any]]:
    """Tạo SQL count/list; giá trị lọc chỉ đi qua params."""
    if filters.sort not in SORT_SQL:
        raise ValueError(f"Thứ tự sắp xếp không hợp lệ: {filters.sort}")

    conditions: List[str] = []
    params: Dict[str, Any] = {"limit": filters.limit, "offset": filters.offset}
    scalar_fields = [
        ("from_epoch", "ts_epoch >= %(from_epoch)s", filters.from_epoch),
        ("to_epoch", "ts_epoch < %(to_epoch)s", filters.to_epoch),
        ("source", "source = %(source)s", filters.source),
        ("detector", "detector = %(detector)s", filters.detector),
        ("alert_type", "alert_type = %(alert_type)s", filters.alert_type),
        ("min_severity_score", "severity_score >= %(min_severity_score)s", filters.min_severity_score),
        ("min_score", "score >= %(min_score)s", filters.min_score),
    ]
    for name, condition, value in scalar_fields:
        if value is not None:
            conditions.append(condition)
            params[name] = value

    for name, column, values in (
        ("severity", "severity", filters.severity),
        ("status", "status", filters.status),
    ):
        if values:
            conditions.append(f"{column} = ANY(%({name})s)")
            params[name] = values

    where_sql = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    count_sql = f"SELECT COUNT(*) AS total FROM public.alerts{where_sql}"
    list_sql = (
        f"SELECT {LIST_COLUMNS} FROM public.alerts{where_sql} "
        f"ORDER BY {SORT_SQL[filters.sort]} LIMIT %(limit)s OFFSET %(offset)s"
    )
    return count_sql, list_sql, params


def build_alert_detail_query(alert_id: str) -> Tuple[str, Dict[str, Any]]:
    """SQL lấy đủ cột một alert."""
    return (
        f"SELECT {DETAIL_COLUMNS} FROM public.alerts WHERE alert_id = %(alert_id)s",
        {"alert_id": alert_id},
    )


def build_feedback_update(alert_id: str, changes: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """SQL UPDATE các cột feedback đã gửi, luôn ghi reviewed_at = thời điểm hiện tại."""
    unknown = set(changes) - set(FEEDBACK_COLUMNS)
    if unknown:
        raise ValueError(f"Cột không được phép sửa: {sorted(unknown)}")
    if not changes:
        raise ValueError("Không có cột nào để cập nhật")
    assignments = [f"{column} = %({column})s" for column in FEEDBACK_COLUMNS if column in changes]
    assignments.append("reviewed_at = CURRENT_TIMESTAMP")
    sql = (
        f"UPDATE public.alerts SET {', '.join(assignments)} "
        f"WHERE alert_id = %(alert_id)s RETURNING {DETAIL_COLUMNS}"
    )
    params: Dict[str, Any] = {"alert_id": alert_id, **changes}
    return sql, params


class AlertRepository:
    """Đọc tổng số và trang alert từ PostgreSQL."""

    def __init__(self, conn: Connection):
        self.conn = conn

    def list_alerts(self, filters: AlertFilters) -> Tuple[int, List[dict]]:
        """Trả về tổng số khớp bộ lọc và các alert trong trang."""
        count_sql, list_sql, params = build_alert_list_query(filters)
        with self.conn.cursor() as cursor:
            cursor.execute(count_sql, params)
            total_row = cursor.fetchone()
            cursor.execute(list_sql, params)
            rows = cursor.fetchall()
        total = total_row["total"] if isinstance(total_row, dict) else total_row[0]
        return int(total), [dict(row) for row in rows]

    def get_alert(self, alert_id: str) -> Optional[dict]:
        """Trả một alert đủ cột, hoặc None nếu không có."""
        sql, params = build_alert_detail_query(alert_id)
        with self.conn.cursor() as cursor:
            set_json_loads(JSONB_LOADS, cursor)  # số thập phân trong evidence -> Decimal
            cursor.execute(sql, params)
            row = cursor.fetchone()
        return dict(row) if row is not None else None

    def update_feedback(self, alert_id: str, changes: Dict[str, Any]) -> Optional[dict]:
        """Cập nhật feedback và commit; trả bản ghi sau khi sửa, hoặc None nếu không có alert."""
        sql, params = build_feedback_update(alert_id, changes)
        try:
            with self.conn.cursor() as cursor:
                set_json_loads(JSONB_LOADS, cursor)  # số thập phân trong evidence -> Decimal
                cursor.execute(sql, params)
                row = cursor.fetchone()
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        return dict(row) if row is not None else None


def get_alert_repository(conn: Connection = Depends(get_db)) -> AlertRepository:
    """Tạo repository cho request hiện tại."""
    return AlertRepository(conn)
