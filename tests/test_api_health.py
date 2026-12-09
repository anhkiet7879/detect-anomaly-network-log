import pytest

# Test API cần requirements-api.txt; máy chưa cài thì bỏ qua thay vì vỡ lúc collect.
pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("psycopg")

from fastapi.testclient import TestClient

from src.service.main import create_app
from src.service.routers import health


@pytest.fixture
def client():
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client, app
    app.dependency_overrides.clear()


def test_health_is_ok_when_both_dependencies_are_ready(client):
    test_client, app = client
    app.dependency_overrides[health.check_postgres] = lambda: True
    app.dependency_overrides[health.check_loki] = lambda: True

    response = test_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok", "postgres": True, "loki": True, "version": "0.1.0"
    }


@pytest.mark.parametrize(
    ("postgres", "loki"),
    [(False, True), (True, False), (False, False)],
)
def test_health_is_degraded_but_still_200(client, postgres, loki):
    test_client, app = client
    app.dependency_overrides[health.check_postgres] = lambda: postgres
    app.dependency_overrides[health.check_loki] = lambda: loki

    response = test_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["postgres"] is postgres
    assert response.json()["loki"] is loki
