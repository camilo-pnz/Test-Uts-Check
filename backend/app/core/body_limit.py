"""
Límite de tamaño del cuerpo de las peticiones (OWASP API4:2023, consumo de recursos).

Rechaza con 413 las peticiones cuyo Content-Length supere settings.MAX_BODY_BYTES antes de
leerlas. Las que llegan sin Content-Length (chunked) las mide el blindaje de entradas al
leer el cuerpo (ver input_guard.blindar_entrada).
"""

from __future__ import annotations

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import settings

MENSAJE_413 = "El cuerpo de la petición es demasiado grande."


class LimiteCuerpoMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            for nombre, valor in scope.get("headers", []):
                if nombre == b"content-length":
                    try:
                        largo = int(valor)
                    except ValueError:
                        largo = -1
                    if largo < 0 or largo > settings.MAX_BODY_BYTES:
                        respuesta = JSONResponse(
                            status_code=413,
                            content={
                                "detail": MENSAJE_413,
                                "max_bytes": settings.MAX_BODY_BYTES,
                            },
                        )
                        await respuesta(scope, receive, send)
                        return
                    break
        await self.app(scope, receive, send)
