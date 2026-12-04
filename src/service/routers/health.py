"""Endpoint health và kiểm tra hai kho dữ liệu."""

from fastapi import APIRouter, Depends, Request

from src.loki import LokiClient
from src.service.config import Settings, get_settings
from src.service.db import ping_postgres
from src.service.schemas import HealthResponse


router = APIRouter()


def check_postgres(settings: Settings = Depends(get_settings)) -> bool:
    """Kiểm tra PostgreSQL qua SELECT 1."""
    return ping_postgres(settings)


def check_loki(settings: Settings = Depends(get_settings)) -> bool:
    """Kiểm tra readiness của Loki."""
    return LokiClient(settings.loki_url, timeout=2).ready()


@router.get("/health", response_model=HealthResponse)
def health(
    request: Request,
    postgres: bool = Depends(check_postgres),
    loki: bool = Depends(check_loki),
) -> HealthResponse:
    """Trả tình trạng API và các dependency."""
    return HealthResponse(
        status="ok" if postgres and loki else "degraded",
        postgres=postgres,
        loki=loki,
        version=request.app.version,
    )
