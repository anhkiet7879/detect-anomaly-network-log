"""Trạng thái ingest job trong bộ nhớ của tiến trình API."""

from datetime import datetime, timezone
from threading import Lock
from typing import Dict, Optional
from uuid import uuid4

from src.service.schemas import IngestJob


class JobStore:
    """Kho job an toàn giữa các thread trong một tiến trình."""

    def __init__(self):
        self._jobs: Dict[str, IngestJob] = {}
        self._lock = Lock()

    def add(self, job: IngestJob) -> None:
        """Lưu job theo job_id."""
        with self._lock:
            self._jobs[job.job_id] = job

    def get(self, job_id: str) -> Optional[IngestJob]:
        """Lấy job; không có thì trả None."""
        with self._lock:
            return self._jobs.get(job_id)

    def has_running(self) -> bool:
        """Kiểm tra có job queued hoặc running không."""
        with self._lock:
            return any(job.status in {"QUEUED", "RUNNING"} for job in self._jobs.values())


_JOB_STORE = JobStore()


def new_job_id() -> str:
    """Tạo ID ingest có thời điểm UTC và hậu tố hex ngắn."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"ing_{stamp}_{uuid4().hex[:6]}"


def get_job_store() -> JobStore:
    """Trả singleton JobStore của tiến trình."""
    return _JOB_STORE
