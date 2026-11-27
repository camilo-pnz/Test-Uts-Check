"""
Servir la interfaz compilada (frontend/dist) desde el mismo backend.

Se usa en despliegues de un solo contenedor (por ejemplo, Hugging Face Spaces), donde no hay
nginx delante. Se activa con `FRONTEND_DIR`; en desarrollo y en docker-compose el frontend lo
sirven Vite o nginx y este módulo no hace nada.

Las páginas de la interfaz llevan su propia CSP: permite los estilos en línea de React, las
fuentes de Google y, mediante su hash SHA-256, el único script en línea de index.html (el que
aplica el tema antes de pintar). La API conserva su CSP estricta.
"""

from __future__ import annotations

import base64
import hashlib
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings

# CSP de las páginas de la interfaz; None mientras no se sirva el frontend
CSP_FRONTEND: str | None = None

# Rutas que nunca son de la interfaz (las atiende la API o FastAPI)
_RESERVADAS = ("api/", "docs", "redoc", "openapi.json", "health")


def _hashes_scripts_en_linea(html: str) -> list[str]:
    hashes = []
    for cuerpo in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S):
        digest = hashlib.sha256(cuerpo.encode("utf-8")).digest()
        hashes.append(f"'sha256-{base64.b64encode(digest).decode()}'")
    return hashes


def construir_csp(html: str) -> str:
    scripts = " ".join(["'self'", *_hashes_scripts_en_linea(html)])
    return (
        "default-src 'self'; "
        f"script-src {scripts}; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' data: https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; "
        f"frame-ancestors {settings.FRAME_ANCESTORS};"
    )


def montar_frontend(app: FastAPI) -> bool:
    """Registra las rutas de la interfaz si `FRONTEND_DIR` apunta a un build válido."""
    global CSP_FRONTEND
    if not settings.FRONTEND_DIR:
        return False
    raiz = Path(settings.FRONTEND_DIR).resolve()
    indice = raiz / "index.html"
    if not indice.is_file():
        return False

    CSP_FRONTEND = construir_csp(indice.read_text(encoding="utf-8"))
    if (raiz / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=raiz / "assets"), name="assets")

    # GET y HEAD: algunos monitores de disponibilidad (cron-job.org, Hugging Face) usan HEAD
    @app.api_route("/{ruta:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def interfaz(ruta: str) -> FileResponse:
        if ruta.startswith(_RESERVADAS):
            raise HTTPException(status_code=404, detail="No encontrado.")
        if ruta:
            archivo = (raiz / ruta).resolve()
            # Solo archivos dentro del build (sin salir con «..»)
            if archivo.is_file() and archivo.is_relative_to(raiz):
                return FileResponse(archivo)
        # SPA: cualquier otra ruta devuelve la aplicación
        return FileResponse(indice, headers={"Cache-Control": "no-cache"})

    return True


def es_ruta_de_interfaz(ruta: str) -> bool:
    return CSP_FRONTEND is not None and not ruta.lstrip("/").startswith(_RESERVADAS)
