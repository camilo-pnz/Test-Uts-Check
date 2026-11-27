"""
tests/test_frontend_estatico.py — Interfaz servida por el backend (despliegue de un contenedor).

Comprueba la SPA, la CSP con el hash del script en línea, que la API conserve su CSP y que no
se puedan leer archivos fuera del build (path traversal).
"""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core import frontend
from app.core.config import settings
from app.core.security_headers import SecurityHeadersMiddleware

SCRIPT = "document.documentElement.setAttribute('data-theme', 'oscuro');"


@pytest.fixture()
def cliente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(
        f"<html><head><script>{SCRIPT}</script></head><body>APP</body></html>", encoding="utf-8"
    )
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (dist / "logo.svg").write_text("<svg/>", encoding="utf-8")
    (tmp_path / "secreto.env").write_text("SECRET_KEY=no-debe-salir", encoding="utf-8")

    monkeypatch.setattr(settings, "FRONTEND_DIR", str(dist))
    monkeypatch.setattr(frontend, "CSP_FRONTEND", None)
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/api/health")
    def salud() -> dict:
        return {"status": "ok"}

    assert frontend.montar_frontend(app)
    return TestClient(app)


def test_spa_y_archivos(cliente: TestClient) -> None:
    assert "APP" in cliente.get("/").text
    assert cliente.head("/").status_code == 200
    assert "APP" in cliente.get("/producto-backlog/7").text
    assert cliente.get("/assets/app.js").status_code == 200
    assert cliente.get("/logo.svg").text == "<svg/>"


def test_csp_de_la_interfaz_incluye_el_hash_del_script(cliente: TestClient) -> None:
    csp = cliente.get("/").headers["content-security-policy"]
    huella = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    assert f"'sha256-{huella}'" in csp
    assert "'unsafe-inline'" not in csp.split("script-src")[1].split(";")[0]
    assert "frame-ancestors 'none'" in csp


def test_la_api_conserva_su_csp_estricta(cliente: TestClient) -> None:
    r = cliente.get("/api/health")
    assert r.json() == {"status": "ok"}
    assert r.headers["content-security-policy"].startswith("default-src 'self'; frame-ancestors")
    assert cliente.get("/api/v1/no-existe").status_code == 404


@pytest.mark.parametrize(
    "ruta",
    ["/../secreto.env", "/%2e%2e/secreto.env", "/..%2fsecreto.env", "/assets/../../secreto.env"],
)
def test_no_lee_archivos_fuera_del_build(cliente: TestClient, ruta: str) -> None:
    assert "no-debe-salir" not in cliente.get(ruta).text


def test_iframe_permitido_solo_si_se_configura(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert cliente.get("/api/health").headers["x-frame-options"] == "DENY"
    monkeypatch.setattr(settings, "FRAME_ANCESTORS", "https://huggingface.co")
    r = cliente.get("/api/health")
    assert "x-frame-options" not in r.headers
    assert "frame-ancestors https://huggingface.co" in r.headers["content-security-policy"]


def test_sin_frontend_dir_no_monta_nada(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "FRONTEND_DIR", None)
    assert frontend.montar_frontend(FastAPI()) is False
