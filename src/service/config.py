"""Cấu hình API, ưu tiên biến môi trường rồi đến file .env."""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict


REPO_ROOT = Path(__file__).resolve().parents[2]


def load_env_file(path: Path | str) -> Dict[str, str]:
    """Đọc các cặp KEY=VALUE đơn giản; file không tồn tại thì trả dict rỗng."""
    env_path = Path(path)
    if not env_path.is_file():
        return {}

    values: Dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            values[key] = value
    return values


@dataclass(frozen=True)
class Settings:
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_db: str = "vnpt_log"
    postgres_user: str = "vnpt"
    postgres_password: str = ""
    loki_url: str = "http://127.0.0.1:3100"
    ingest_max_bytes: int = 200 * 1024 * 1024
    ingest_sample_lines: int = 1000
    ingest_max_bad_ratio: float = 0.2
    incoming_dir: Path = REPO_ROOT / "data" / "incoming"
    model_bundle_dir: Path = REPO_ROOT / "models" / "bgl"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Nạp cấu hình từ environment, .env ở repo root, rồi dùng mặc định."""
    file_values = load_env_file(REPO_ROOT / ".env")

    def value(name: str, default: str) -> str:
        return os.environ.get(name, file_values.get(name, default))

    max_mb = int(value("INGEST_MAX_MB", "200"))
    incoming_default = str(REPO_ROOT / "data" / "incoming")
    bundle_default = str(REPO_ROOT / "models" / "bgl")
    return Settings(
        postgres_host=value("POSTGRES_HOST", "127.0.0.1"),
        postgres_port=int(value("POSTGRES_PORT", "5432")),
        postgres_db=value("POSTGRES_DB", "vnpt_log"),
        postgres_user=value("POSTGRES_USER", "vnpt"),
        postgres_password=value("POSTGRES_PASSWORD", ""),
        loki_url=value("LOKI_URL", "http://127.0.0.1:3100"),
        ingest_max_bytes=max_mb * 1024 * 1024,
        ingest_sample_lines=int(value("INGEST_SAMPLE_LINES", "1000")),
        ingest_max_bad_ratio=float(value("INGEST_MAX_BAD_RATIO", "0.2")),
        incoming_dir=Path(value("INGEST_DIR", incoming_default)),
        model_bundle_dir=Path(value("MODEL_BUNDLE_DIR", bundle_default)),
    )
