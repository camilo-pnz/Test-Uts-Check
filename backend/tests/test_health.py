from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_acepta_head() -> None:
    assert client.head("/api/health").status_code == 200


def test_health_check() -> None:
    """El endpoint /health debe retornar 200 y status ok."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_api_ping() -> None:
    """El endpoint /api/v1/ping debe retornar 200 y pong."""
    response = client.get("/api/v1/ping")
    assert response.status_code == 200
    assert response.json() == {"message": "pong"}
