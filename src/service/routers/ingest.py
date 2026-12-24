"""Nhận file BGL, kiểm tra mẫu rồi chạy pipeline phát hiện bất thường trong nền."""

import logging
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Tuple

import psycopg
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

from src.parser.bgl_parse_v2 import RX
from src.pipeline.bgl_pipeline import PipelineExecutionError, run_bgl_pipeline
from src.service.config import Settings, get_settings
from src.service.jobs import JobStore, get_job_store, new_job_id
from src.service.schemas import IngestAccepted, IngestJob
from src.storage import TimeOverlapError


router = APIRouter()
logger = logging.getLogger(__name__)
CHUNK_SIZE = 1024 * 1024
SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]")
QUARANTINE_NAME = "quarantine.txt"
BUSY_DETAIL = "Đang có ingest job chạy, thử lại khi job đó kết thúc"


def _safe_filename(filename: str) -> str:
    """Lấy basename và thay ký tự không an toàn bằng gạch dưới."""
    name = SAFE_FILENAME.sub("_", os.path.basename(filename or ""))
    if name in {"", ".", ".."}:
        return "upload.log"
    if name.lower() == QUARANTINE_NAME:
        # Pipeline ghi dòng lỗi vào quarantine.txt cùng thư mục (Windows không phân biệt hoa thường).
        return f"upload_{name}"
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


def _run_ingest_job(job_id: str, log_path: Path, settings: Settings, job_store: JobStore) -> None:
    """Chạy pipeline cho một job và luôn đưa job về DONE hoặc FAILED.

    Job kẹt ở RUNNING sẽ làm mọi POST /ingest sau đó nhận 409, nên không để lỗi nào thoát ra ngoài.
    """
    job = job_store.update(
        job_id, status="RUNNING", started_at=datetime.now(timezone.utc), message="Pipeline đang chạy."
    )
    result: dict[str, Any] = {"status": "FAILED", "message": "Pipeline thất bại, xem trường error."}
    try:
        summary = run_bgl_pipeline(
            log_path=log_path,
            bundle_dir=settings.model_bundle_dir,
            source=job.source,
            quarantine_path=log_path.parent / QUARANTINE_NAME,
            push_to_loki=job.push_to_loki,
            loki_url=settings.loki_url,
            write_pg=True,
            check_overlap=True,
            on_overlap="error",
        )
        result = {"status": "DONE", "message": "Pipeline đã chạy xong.", "summary": summary.to_dict()}
    except TimeOverlapError as exc:  # gồm cả PartialReplayError
        logger.warning("Ingest job %s trùng thời gian: %s", job_id, exc)
        result["error"] = (
            f"Trùng thời gian với dữ liệu đã nạp: {exc.overlap_count} cửa sổ có mốc bắt đầu trong "
            f"[{exc.overlap_min_epoch}, {exc.overlap_max_epoch}] (epoch giây, UTC). Chưa ghi gì."
        )
    except PipelineExecutionError as exc:
        # PostgreSQL đã commit hoặc Loki đã nhận một phần: giữ summary để biết đã ghi tới đâu.
        logger.exception("Ingest job %s lỗi sau khi đã ghi dữ liệu", job_id)
        result["summary"] = exc.summary.to_dict()
        result["error"] = f"Lỗi sau khi đã ghi một phần dữ liệu: {exc}"
    except psycopg.OperationalError:
        # Thông báo gốc có host/user; chỉ ghi vào log, giống handler 503 trong main.py.
        logger.exception("Ingest job %s không kết nối được PostgreSQL", job_id)
        result["error"] = "Không kết nối được PostgreSQL"
    except FileNotFoundError as exc:
        logger.exception("Ingest job %s thiếu file", job_id)
        result["error"] = f"{exc}. Nếu chưa có model bundle, chạy: python scripts/run_pipeline.py fit-bundle"
    except Exception as exc:
        logger.exception("Ingest job %s lỗi", job_id)
        result["error"] = f"{type(exc).__name__}: {exc}"
    job_store.update(job_id, finished_at=datetime.now(timezone.utc), **result)


@router.post("/ingest", response_model=IngestAccepted, status_code=202)
async def ingest(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source: str = Form(...),
    push_to_loki: bool = Form(True),
    settings: Settings = Depends(get_settings),
    job_store: JobStore = Depends(get_job_store),
) -> IngestAccepted:
    """Kiểm tra, lưu file BGL và xếp pipeline chạy nền. Mỗi lúc chỉ nhận một job."""
    if source not in {"bgl"}:
        raise HTTPException(status_code=422, detail="source hiện chỉ hỗ trợ bgl")
    if job_store.has_running():
        # Từ chối sớm cho đỡ ghi file lớn; try_add_if_idle bên dưới mới là chốt chặn chính thức.
        raise HTTPException(status_code=409, detail=BUSY_DETAIL)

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
        message = "Đã nhận file, pipeline chạy nền. Xem kết quả ở GET /ingest/{job_id}."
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
        accepted = IngestAccepted(
            job_id=job_id,
            status="QUEUED",
            file_name=file_name,
            bytes=total_bytes,
            sample_lines=len(samples),
            sample_bad_lines=len(bad),
            message=message,
        )
        if not job_store.try_add_if_idle(job):
            raise HTTPException(status_code=409, detail=BUSY_DETAIL)
        background_tasks.add_task(_run_ingest_job, job_id, destination, settings, job_store)
        return accepted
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
