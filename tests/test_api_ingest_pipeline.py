"""POST /ingest chạy pipeline nền (H10 bước 2). Pipeline được giả lập, không cần PostgreSQL/Loki."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
psycopg = pytest.importorskip("psycopg")

from fastapi.testclient import TestClient

from src.pipeline.bgl_pipeline import PipelineExecutionError, PipelineRunSummary
from src.service.config import Settings, get_settings
from src.service.jobs import JobStore, get_job_store
from src.service.main import create_app
from src.service.routers import ingest as ingest_router
from src.service.schemas import IngestJob
from src.storage import PartialReplayError, TimeOverlapError


LINE = (
    "- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 "
    "2005-06-03-15.42.50.675872 R02-M1-N0-C:J12-U11 RAS KERNEL INFO "
    "instruction cache parity error corrected\n"
)


@pytest.fixture
def api(tmp_path):
    app = create_app()
    settings = Settings(
        incoming_dir=tmp_path / "incoming", model_bundle_dir=tmp_path / "bundle", loki_url="http://loki.test:3100"
    )
    settings.incoming_dir.mkdir()
    store = JobStore()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_job_store] = lambda: store
    with TestClient(app) as client:
        yield client, store, settings


@pytest.fixture
def fake_pipeline(monkeypatch):
    """Thay run_bgl_pipeline; trả hàm đặt kết quả hoặc lỗi, kèm danh sách tham số đã nhận."""
    calls = []

    def install(outcome):
        def run(**kwargs):
            calls.append(kwargs)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome(kwargs) if callable(outcome) else outcome

        monkeypatch.setattr(ingest_router, "run_bgl_pipeline", run)
        return calls

    return install


def make_job(job_id="ing_1", status="QUEUED"):
    return IngestJob(
        job_id=job_id, status=status, source="bgl", file_name="a.log", bytes=1,
        push_to_loki=False, created_at=datetime.now(timezone.utc), message="m",
    )


def post(client, filename="bgl.log", **data):
    return client.post(
        "/ingest", data={"source": "bgl", **data}, files={"file": (filename, LINE.encode(), "text/plain")}
    )


def run_job(client, **kwargs):
    """TestClient chạy xong BackgroundTasks rồi mới trả response, nên đọc được kết quả ngay."""
    response = post(client, **kwargs)
    assert response.status_code == 202
    assert response.json()["status"] == "QUEUED"
    job = client.get(f"/ingest/{response.json()['job_id']}")
    assert job.status_code == 200
    return job.json()


def test_success_moves_job_to_done_with_summary(api, fake_pipeline):
    client, store, settings = api
    seen = []

    def outcome(_kwargs):
        seen.extend(job.status for job in store._jobs.values())
        return PipelineRunSummary("bgl", n_lines_parsed=1, n_pg_alerts_inserted=2)

    calls = fake_pipeline(outcome)
    job = run_job(client, push_to_loki="false")

    assert seen == ["RUNNING"]
    assert job["status"] == "DONE"
    assert job["error"] is None
    assert job["summary"]["n_pg_alerts_inserted"] == 2
    assert job["created_at"] <= job["started_at"] <= job["finished_at"]
    job_dir = settings.incoming_dir / job["job_id"]
    assert calls == [{
        "log_path": job_dir / "bgl.log", "bundle_dir": settings.model_bundle_dir, "source": "bgl",
        "quarantine_path": job_dir / "quarantine.txt", "push_to_loki": False, "loki_url": "http://loki.test:3100",
        "write_pg": True, "check_overlap": True, "on_overlap": "error",
    }]
    assert store.has_running() is False


@pytest.mark.parametrize("status", ["QUEUED", "RUNNING"])
def test_active_job_returns_409_without_saving(api, fake_pipeline, status):
    client, store, settings = api
    calls = fake_pipeline(PipelineRunSummary("bgl"))
    store.add(make_job(status=status))

    assert post(client).status_code == 409
    assert calls == []
    assert list(settings.incoming_dir.iterdir()) == []


def test_job_registered_during_upload_returns_409_and_cleans_directory(api, fake_pipeline, monkeypatch):
    """Request khác giành chỗ sau lần kiểm tra sớm: try_add_if_idle phải chặn và dọn thư mục."""
    client, store, settings = api
    calls = fake_pipeline(PipelineRunSummary("bgl"))
    original = ingest_router._sample_lines

    def sample_then_lose_race(*args):
        store.add(make_job(job_id="ing_other"))
        return original(*args)

    monkeypatch.setattr(ingest_router, "_sample_lines", sample_then_lose_race)

    assert post(client).status_code == 409
    assert calls == []
    assert list(store._jobs) == ["ing_other"]
    assert list(settings.incoming_dir.iterdir()) == []


@pytest.mark.parametrize("error", [
    TimeOverlapError("bgl", 1117838400, 1117838700, 2),
    PartialReplayError(
        "bgl", 1117838400, 1117838700, 2,
        mismatched_epochs=[1117838400], missing_epochs=[], split_alert_ids=[], shifted_alert_ids=[],
    ),
], ids=["overlap", "partial_replay"])
def test_overlap_fails_job_with_range(api, fake_pipeline, error):
    client, _, _ = api
    fake_pipeline(error)

    job = run_job(client)

    assert job["status"] == "FAILED"
    assert "[1117838400, 1117838700]" in job["error"]
    assert job["summary"] is None


def test_partial_write_fails_job_but_keeps_summary(api, fake_pipeline):
    client, _, _ = api
    summary = PipelineRunSummary("bgl", n_pg_windows_upserted=3, n_loki_pushed=5000)
    fake_pipeline(PipelineExecutionError("Loki push thất bại", summary=summary))

    job = run_job(client)

    assert job["status"] == "FAILED"
    assert "Loki push thất bại" in job["error"]
    assert job["summary"]["n_pg_windows_upserted"] == 3
    assert job["summary"]["n_loki_pushed"] == 5000


def test_postgres_error_does_not_leak_connection_details(api, fake_pipeline):
    client, _, _ = api
    fake_pipeline(psycopg.OperationalError('connection to "db.internal" failed for user "vnpt"'))

    job = run_job(client)

    assert job["status"] == "FAILED"
    assert job["error"] == "Không kết nối được PostgreSQL"


def test_missing_bundle_fails_job_with_hint(api):
    client, _, _ = api

    job = run_job(client)  # pipeline thật, thư mục bundle không tồn tại nên dừng trước khi mở kết nối

    assert job["status"] == "FAILED"
    assert "fit-bundle" in job["error"]


def test_unexpected_error_fails_job_and_next_upload_is_accepted(api, fake_pipeline):
    client, _, _ = api
    fake_pipeline(RuntimeError("hỏng"))
    job = run_job(client)
    assert (job["status"], job["error"]) == ("FAILED", "RuntimeError: hỏng")

    fake_pipeline(PipelineRunSummary("bgl"))
    assert run_job(client)["status"] == "DONE"


@pytest.mark.parametrize("filename", ["quarantine.txt", "Quarantine.TXT"])
def test_upload_named_like_quarantine_file_is_renamed(api, fake_pipeline, filename):
    client, _, _ = api
    calls = fake_pipeline(PipelineRunSummary("bgl"))

    assert run_job(client, filename=filename)["file_name"] == f"upload_{filename}"
    assert calls[0]["log_path"] != calls[0]["quarantine_path"]


def test_try_add_if_idle_accepts_only_one_of_many_threads():
    store, workers = JobStore(), 16
    barrier = Barrier(workers)

    def add(index):
        barrier.wait()
        return store.try_add_if_idle(make_job(job_id=f"ing_{index}"))

    with ThreadPoolExecutor(workers) as pool:
        assert sum(pool.map(add, range(workers))) == 1


def test_update_rejects_unknown_field_and_invalid_status():
    store = JobStore()
    store.add(make_job())

    with pytest.raises(ValueError, match="statuss"):
        store.update("ing_1", statuss="DONE")
    with pytest.raises(ValueError):
        store.update("ing_1", status="FINISHED")
    assert store.get("ing_1").status == "QUEUED"
