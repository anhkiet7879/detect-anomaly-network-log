from pathlib import Path

import pytest

# Test API cần requirements-api.txt; máy chưa cài thì bỏ qua thay vì vỡ lúc collect.
pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("psycopg")

from fastapi.testclient import TestClient

from src.service.config import Settings, get_settings
from src.service.jobs import JobStore, get_job_store
from src.service.main import create_app
from src.service.routers import ingest as ingest_router


VALID_1 = (
    "- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 "
    "2005-06-03-15.42.50.675872 R02-M1-N0-C:J12-U11 RAS KERNEL INFO "
    "instruction cache parity error corrected"
)
VALID_2 = (
    "APPREAD 1117869872 2005.06.04 R04-M1-N4-I:J18-U11 "
    "2005-06-04-00.24.32.432192 R04-M1-N4-I:J18-U11 RAS APP FATAL "
    "ciod: failed to read message prefix on control stream "
    "(CioStream socket to 172.16.96.116:33569"
)


@pytest.fixture
def api(tmp_path, monkeypatch):
    # File này chỉ test phần nhận file. Không chặn thì worker sẽ ghi vào PostgreSQL thật của máy chạy test.
    monkeypatch.setattr(ingest_router, "_run_ingest_job", lambda *args: None)
    app = create_app()
    settings = Settings(incoming_dir=Path(tmp_path))
    store = JobStore()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_job_store] = lambda: store
    with TestClient(app) as client:
        yield client, store, settings
    app.dependency_overrides.clear()


def post_file(client, content: bytes, filename="bgl_new.log", source="bgl"):
    return client.post(
        "/ingest",
        data={"source": source},
        files={"file": (filename, content, "text/plain")},
    )


def test_valid_file_is_stored_and_job_can_be_read(api):
    client, store, settings = api
    content = f"{VALID_1}\n{VALID_2}\n{VALID_1}\n".encode("utf-8")

    response = post_file(client, content)

    assert response.status_code == 202
    result = response.json()
    assert result["status"] == "QUEUED"
    assert result["bytes"] == len(content)
    assert result["sample_lines"] == 3
    assert result["sample_bad_lines"] == 0
    assert result["job_id"].startswith("ing_")
    saved = settings.incoming_dir / result["job_id"] / "bgl_new.log"
    assert saved.read_bytes() == content
    assert store.get(result["job_id"]).status == "QUEUED"

    job_response = client.get(f"/ingest/{result['job_id']}")
    assert job_response.status_code == 200
    assert job_response.json()["status"] == "QUEUED"
    assert job_response.json()["created_at"].endswith("Z")


def test_unknown_job_returns_404(api):
    client, _, _ = api

    assert client.get("/ingest/missing").status_code == 404


def test_unsupported_source_returns_422_without_saving(api):
    client, _, settings = api

    response = post_file(client, VALID_1.encode(), source="openssh")

    assert response.status_code == 422
    assert list(settings.incoming_dir.iterdir()) == []


def test_bad_text_returns_examples_and_removes_job_dir(api):
    client, _, settings = api

    response = post_file(client, b"not a BGL line\n")

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail["bad_lines"] == 1
    assert detail["examples"]
    assert list(settings.incoming_dir.iterdir()) == []


def test_bad_ratio_equal_to_threshold_is_accepted(api):
    client, _, _ = api
    content = ("\n".join([VALID_1] * 4 + ["bad line"]) + "\n").encode()

    response = post_file(client, content)

    assert response.status_code == 202
    assert response.json()["sample_lines"] == 5
    assert response.json()["sample_bad_lines"] == 1


def test_upload_over_size_limit_returns_413_and_cleans_directory(api):
    client, _, settings = api
    settings = Settings(incoming_dir=settings.incoming_dir, ingest_max_bytes=100)
    client.app.dependency_overrides[get_settings] = lambda: settings

    response = post_file(client, (VALID_1 + "\n").encode())

    assert response.status_code == 413
    assert list(settings.incoming_dir.iterdir()) == []


@pytest.mark.parametrize(
    ("content", "message"),
    [(b"\x00binary\n", "File nhị phân"), (b" \n\r\n", "File rỗng")],
)
def test_binary_or_blank_file_is_rejected_and_cleaned(api, content, message):
    client, _, settings = api

    response = post_file(client, content)

    assert response.status_code == 400
    assert message in response.json()["detail"]
    assert list(settings.incoming_dir.iterdir()) == []


def test_filename_is_sanitized_inside_job_directory(api):
    client, _, settings = api

    response = post_file(client, VALID_1.encode(), filename="../../evil name.log")

    assert response.status_code == 202
    result = response.json()
    assert result["file_name"] == "evil_name.log"
    assert (settings.incoming_dir / result["job_id"] / "evil_name.log").is_file()


def test_bad_line_examples_are_numbered_from_one(api):
    client, _, _ = api
    content = "dong rac khong phai BGL\n".encode("utf-8")

    response = post_file(client, content)

    assert response.status_code == 400
    assert response.json()["detail"]["examples"][0]["line_no"] == 1


def test_unexpected_error_still_removes_job_dir(api, monkeypatch):
    from src.service.routers import ingest as ingest_router

    client, store, settings = api

    def broken_sample(*args, **kwargs):
        raise OSError("disk error giả lập")

    monkeypatch.setattr(ingest_router, "_sample_lines", broken_sample)

    with pytest.raises(OSError):
        post_file(client, f"{VALID_1}\n".encode("utf-8"))

    assert list(settings.incoming_dir.iterdir()) == []
    assert store.has_running() is False


def test_missing_file_returns_422(api):
    client, store, settings = api

    response = client.post("/ingest", data={"source": "bgl"})

    assert response.status_code == 422
    assert "file" in response.json()["detail"][0]["loc"]
    assert list(settings.incoming_dir.iterdir()) == []
    assert store.has_running() is False


def test_missing_source_returns_422(api):
    client, store, settings = api

    response = client.post(
        "/ingest",
        files={"file": ("bgl_new.log", VALID_1.encode(), "text/plain")},
    )

    assert response.status_code == 422
    assert "source" in response.json()["detail"][0]["loc"]
    assert list(settings.incoming_dir.iterdir()) == []
    assert store.has_running() is False

def test_push_to_loki_false_is_saved_in_job(api):
    client, store, _ = api
    content = f"{VALID_1}\n".encode("utf-8")

    response = client.post(
        "/ingest",
        data={
            "source": "bgl",
            "push_to_loki": "false",
        },
        files={
            "file": ("bgl_new.log", content, "text/plain")
        },
    )

    assert response.status_code == 202

    job_id = response.json()["job_id"]
    job = store.get(job_id)

    assert job is not None
    assert job.push_to_loki is False

    job_response = client.get(f"/ingest/{job_id}")

    assert job_response.status_code == 200
    assert job_response.json()["push_to_loki"] is False
