"""Dependency kết nối PostgreSQL dùng psycopg 3."""

from typing import Generator

import psycopg
from fastapi import Depends
from psycopg.rows import dict_row

from src.service.config import Settings, get_settings


def get_db(settings: Settings = Depends(get_settings)) -> Generator[psycopg.Connection, None, None]:
    """Mở kết nối PostgreSQL cho request và luôn đóng sau khi dùng."""
    conn = psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
        connect_timeout=5,
        row_factory=dict_row,
    )
    try:
        yield conn
    finally:
        conn.close()


def ping_postgres(settings: Settings) -> bool:
    """Kiểm tra PostgreSQL bằng SELECT 1; lỗi kết nối trả False."""
    try:
        with psycopg.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            dbname=settings.postgres_db,
            user=settings.postgres_user,
            password=settings.postgres_password,
            connect_timeout=5,
        ) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False
