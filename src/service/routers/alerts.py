"""Endpoint lọc và phân trang danh sách alert."""

import math
from datetime import datetime
from typing import Literal, Optional

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from src.service.repository import AlertFilters, AlertRepository, get_alert_repository
from src.service.schemas import AlertListResponse


router = APIRouter()


def _epoch(value: Optional[datetime], name: str) -> Optional[int]:
    """Kiểm tra timezone rồi đổi datetime sang epoch giây."""
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        raise HTTPException(
            status_code=422,
            detail=f"{name} phải có múi giờ, ví dụ 2005-06-14T16:00:00Z",
        )
    return int(value.timestamp())


@router.get("/alerts", response_model=AlertListResponse)
def list_alerts(
    from_value: Optional[datetime] = Query(None, alias="from"),
    to_value: Optional[datetime] = Query(None, alias="to"),
    source: Optional[str] = None,
    severity: Optional[list[Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]]] = Query(None),
    min_severity_score: Optional[int] = Query(None, ge=1, le=4),
    detector: Optional[str] = None,
    alert_type: Optional[str] = None,
    status: Optional[list[Literal["OPEN", "ACK", "RESOLVED"]]] = Query(None),
    min_score: Optional[float] = None,
    sort: Literal["ts_desc", "ts_asc", "severity_desc"] = "ts_desc",
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    repository: AlertRepository = Depends(get_alert_repository),
) -> AlertListResponse:
    """Lọc danh sách alert; không tải khối evidence lớn."""
    if min_score is not None and not math.isfinite(min_score):
        raise HTTPException(status_code=422, detail="min_score phải là số hữu hạn")
    from_epoch = _epoch(from_value, "from")
    to_epoch = _epoch(to_value, "to")
    if from_epoch is not None and to_epoch is not None and from_epoch >= to_epoch:
        raise HTTPException(status_code=422, detail="from phải nhỏ hơn to")

    filters = AlertFilters(
        from_epoch=from_epoch,
        to_epoch=to_epoch,
        source=source,
        severity=list(severity) if severity is not None else None,
        min_severity_score=min_severity_score,
        detector=detector,
        alert_type=alert_type,
        status=list(status) if status is not None else None,
        min_score=min_score,
        sort=sort,
        limit=limit,
        offset=offset,
    )
    try:
        total, items = repository.list_alerts(filters)
    except psycopg.OperationalError as exc:
        raise HTTPException(status_code=503, detail="Không kết nối được PostgreSQL") from exc
    return AlertListResponse(total=total, limit=limit, offset=offset, items=items)
