"""FastAPI app N3.10.

Chạy trên Windows:
    python -m pip install -r requirements-api.txt
    python -m uvicorn src.service.main:app --host 127.0.0.1 --port 8000 --reload
    Mở http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import psycopg

from src.service.routers import alerts, health, ingest


def create_app() -> FastAPI:
    """Tạo ứng dụng và đăng ký các router H10."""
    application = FastAPI(title="N3.10 Anomaly API", version="0.1.0")
    application.include_router(health.router)
    application.include_router(alerts.router)
    application.include_router(ingest.router)

    @application.exception_handler(psycopg.OperationalError)
    async def postgres_unavailable(_request: Request, _exc: psycopg.OperationalError):
        return JSONResponse(status_code=503, content={"detail": "Không kết nối được PostgreSQL"})

    return application


app = create_app()
