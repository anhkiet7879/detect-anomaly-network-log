"""Trạng thái ingest job trong bộ nhớ của tiến trình API."""

from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, Optional
from uuid import uuid4

from src.service.schemas import IngestJob


ACTIVE_STATUSES = {"QUEUED", "RUNNING"}


class JobStore:
    """Kho job an toàn giữa các thread trong một tiến trình."""

    def __init__(self):
        self._jobs: Dict[str, IngestJob] = {}
        self._lock = Lock()

    def add(self, job: IngestJob) -> None:
        """Lưu job theo job_id."""
        with self._lock:
            self._jobs[job.job_id] = job

    def try_add_if_idle(self, job: IngestJob) -> bool:
        """Lưu job nếu không có job nào đang chờ/chạy; kiểm tra và ghi trong cùng một lần giữ khóa."""
        with self._lock:
            if self._has_active():
                return False
            self._jobs[job.job_id] = job
            return True

    def update(self, job_id: str, **changes: Any) -> IngestJob:
        """Thay job bằng bản mới đã kiểm tra kiểu, nên bên đọc không thấy trạng thái sửa dở."""
        unknown = changes.keys() - IngestJob.model_fields.keys()
        if unknown:
            raise ValueError(f"Trường không có trong IngestJob: {sorted(unknown)}")
        with self._lock:
            job = IngestJob.model_validate({**self._jobs[job_id].model_dump(), **changes})
            self._jobs[job_id] = job
            return job

    def get(self, job_id: str) -> Optional[IngestJob]:
        """Lấy job; không có thì trả None."""
        with self._lock:
            return self._jobs.get(job_id)

    def has_running(self) -> bool:
        """Kiểm tra có job queued hoặc running không."""
        with self._lock:
            return self._has_active()

    def _has_active(self) -> bool:
        """Chỉ gọi khi đang giữ self._lock."""
        return any(job.status in ACTIVE_STATUSES for job in self._jobs.values())


_JOB_STORE = JobStore()


def new_job_id() -> str:
    """Tạo ID ingest có thời điểm UTC và hậu tố hex ngắn."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"ing_{stamp}_{uuid4().hex[:6]}"


def get_job_store() -> JobStore:
    """Trả singleton JobStore của tiến trình."""
    return _JOB_STORE
