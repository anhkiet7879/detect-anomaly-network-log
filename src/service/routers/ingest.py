"""Nhận file BGL, kiểm tra mẫu và lưu để xử lý ở bước sau."""

import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from src.parser.bgl_parse_v2 import RX
from src.service.config import Settings, get_settings
from src.service.jobs import JobStore, get_job_store, new_job_id
from src.service.schemas import IngestAccepted, IngestJob


router = APIRouter()
CHUNK_SIZE = 1024 * 1024
SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]")


def _safe_filename(filename: str) -> str:
    """Lấy basename và thay ký tự không an toàn bằng gạch dưới."""
    name = SAFE_FILENAME.sub("_", os.path.basename(filename or ""))
    if name in {"", ".", ".."}:
        return "upload.log"
    return name


def _sample_lines(path: Path, max_lines: int) -> list[Tuple[int, str]]:
    """Đọc tối đa N dòng không rỗng, kiểm tra NUL và giải mã UTF-8/Latin-1."""
    rows: list[Tuple[int, str]] = []
    with path.open("rb") as stream:
        physical_line = 0
        while len(rows) < max_lines:
            raw = stream.readline()
            if not raw:
                break
            physical_line += 1
            line_no = physical_line  # đánh số từ 1 như số dòng trong trình soạn thảo
            if b"\x00" in raw:
                raise ValueError("File nhị phân, không phải log văn bản")
            try:
                line = raw.decode("utf-8")
            except UnicodeDecodeError:
                line = raw.decode("latin-1")
            line = line.rstrip("\r\n")
            if line.strip():
                rows.append((line_no, line))
    if not rows:
        raise ValueError("File rỗng")
    return rows


def _remove_job_dir(path: Path) -> None:
    """Xóa thư mục tạm của upload bị từ chối hoặc lỗi giữa chừng."""
    shutil.rmtree(path, ignore_errors=True)


@router.post("/ingest", response_model=IngestAccepted, status_code=202)
async def ingest(
    file: UploadFile = File(...),
    source: str = Form(...),
    push_to_loki: bool = Form(True),
    settings: Settings = Depends(get_settings),
    job_store: JobStore = Depends(get_job_store),
) -> IngestAccepted:
    """Kiểm tra và lưu file BGL; pipeline sẽ được nối ở bước sau."""
    if source not in {"bgl"}:
        raise HTTPException(status_code=422, detail="source hiện chỉ hỗ trợ bgl")

    job_id = new_job_id()
    file_name = _safe_filename(file.filename or "")
    job_dir = settings.incoming_dir / job_id
    destination = job_dir / file_name
    job_dir.mkdir(parents=True, exist_ok=False)
    total_bytes = 0
    try:
        with destination.open("wb") as output:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > settings.ingest_max_bytes:
                    raise HTTPException(status_code=413, detail="File vượt giới hạn dung lượng")
                output.write(chunk)

        try:
            samples = _sample_lines(destination, settings.ingest_sample_lines)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        bad = [(line_no, text) for line_no, text in samples if RX.match(text) is None]
        bad_ratio = len(bad) / len(samples)
        if bad_ratio > settings.ingest_max_bad_ratio:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Tỷ lệ dòng không khớp định dạng BGL vượt ngưỡng",
                    "sample_lines": len(samples),
                    "bad_lines": len(bad),
                    "examples": [
                        {"line_no": line_no, "text": text[:200]}
                        for line_no, text in bad[:5]
                    ],
                },
            )

        created_at = datetime.now(timezone.utc)
        message = "Đã nhận file. Pipeline chưa nối (H10 bước 2, kế hoạch 07/12)."
        job = IngestJob(
            job_id=job_id,
            status="QUEUED",
            source=source,
            file_name=file_name,
            bytes=total_bytes,
            push_to_loki=push_to_loki,
            created_at=created_at,
            message=message,
        )
        job_store.add(job)
        return IngestAccepted(
            job_id=job_id,
            status="QUEUED",
            file_name=file_name,
            bytes=total_bytes,
            sample_lines=len(samples),
            sample_bad_lines=len(bad),
            message=message,
        )
    except BaseException:
        # Mọi lỗi (từ chối 4xx, OSError, client ngắt kết nối, task bị hủy) đều dọn thư mục job.
        _remove_job_dir(job_dir)
        raise
    finally:
        await file.close()


@router.get("/ingest/{job_id}", response_model=IngestJob)
def get_ingest_job(
    job_id: str,
    job_store: JobStore = Depends(get_job_store),
) -> IngestJob:
    """Trả trạng thái job hoặc 404 nếu chưa được nhận."""
    job = job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy ingest job")
    return job
