from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_formulario_de_opinion_solo_https(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "FEEDBACK_FORM_URL", None)
    assert client.get("/api/health").json()["formulario_opinion"] is None
    monkeypatch.setattr(settings, "FEEDBACK_FORM_URL", "javascript:alert(1)")
    assert client.get("/api/health").json()["formulario_opinion"] is None
    url = "https://forms.office.com/r/abc123"
    monkeypatch.setattr(settings, "FEEDBACK_FORM_URL", url)
    assert client.get("/api/health").json()["formulario_opinion"] == url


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
