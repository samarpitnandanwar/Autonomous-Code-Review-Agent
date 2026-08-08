"""AI service health endpoint tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_returns_service_metadata() -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "ai-service"
    assert payload["name"] == "CodeGuardian AI"


def test_liveness_probe() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "ai-service"


def test_health_includes_coordinator() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "ai-service"
    assert payload["status"] in {"ok", "degraded"}
    names = {dep["name"] for dep in payload["dependencies"]}
    assert "ai-coordinator" in names
    assert "openai" in names


def test_ready_lists_agents() -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    payload = response.json()
    assert payload["ready"] is True
    assert "bug" in payload["agents"]
    assert "security" in payload["agents"]
    assert len(payload["agents"]) == 7
