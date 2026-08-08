"""Backend health endpoint tests."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.health import DependencyHealth, HealthResponse
from app.services.health import HealthService

client = TestClient(app)


def test_root_returns_service_metadata() -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "backend"
    assert payload["name"] == "CodeGuardian AI"
    assert "health" in payload


def test_liveness_probe() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "backend"
    assert payload["dependencies"] == []


def test_health_endpoint_uses_health_service() -> None:
    fake = HealthResponse(
        status="ok",
        service="backend",
        version="0.1.0",
        environment="test",
        dependencies=[
            DependencyHealth(name="postgres", status="ok", detail="Connected"),
            DependencyHealth(name="redis", status="ok", detail="Connected"),
            DependencyHealth(name="ai-service", status="ok", detail="Responded"),
        ],
    )

    with patch.object(HealthService, "check", return_value=fake):
        response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert len(payload["dependencies"]) == 3


def test_health_service_aggregates_degraded_when_dependency_down() -> None:
    settings = MagicMock()
    settings.app_version = "0.1.0"
    settings.environment = "test"
    settings.database_url = "postgresql+psycopg2://invalid:invalid@localhost:1/none"
    settings.redis_url = "redis://localhost:1/0"
    settings.ai_service_url = "http://localhost:1"

    service = HealthService(settings)
    result = service.check()

    assert result.service == "backend"
    assert result.status == "degraded"
    assert {dep.name for dep in result.dependencies} == {"postgres", "redis", "ai-service"}
    assert all(dep.status == "unavailable" for dep in result.dependencies)
