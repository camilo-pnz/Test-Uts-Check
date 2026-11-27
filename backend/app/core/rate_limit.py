"""
Middleware de Control de Tasa (Rate Limiting / Throttling - OWASP API4:2023 - Sprint 7).
Protege los endpoints contra fuerza bruta y DoS mediante ventana deslizante por IP.
"""

from __future__ import annotations

import time
from collections import defaultdict

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.red import ip_cliente

# Almacenamiento en memoria de marcas de tiempo por IP: ip -> list[timestamp]
_request_records: dict[str, list[float]] = defaultdict(list)


def clean_expired_records(now: float, window: float) -> None:
    """Limpia registros antiguos para evitar fugas de memoria."""
    cutoff = now - window
    for ip, timestamps in list(_request_records.items()):
        valid = [t for t in timestamps if t > cutoff]
        if valid:
            _request_records[ip] = valid
        else:
            _request_records.pop(ip, None)


# Ventanas por clave (p. ej. «asistente:<user_id>») para límites específicos por usuario
_registros_por_clave: dict[str, list[float]] = defaultdict(list)


def segundos_hasta_liberar(clave: str, maximo: int, ventana: float) -> int:
    """
    Registra un intento para `clave` y devuelve 0 si está dentro del límite, o los segundos que
    faltan para poder reintentar si ya lo superó (el intento rechazado no se registra).
    """
    ahora = time.time()
    vigentes = [t for t in _registros_por_clave[clave] if t > ahora - ventana]
    if len(vigentes) >= maximo:
        _registros_por_clave[clave] = vigentes
        return max(1, int(ventana - (ahora - vigentes[0])) + 1)
    vigentes.append(ahora)
    _registros_por_clave[clave] = vigentes
    return 0


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        # Eximir health checks y documentación para no afectar monitoreo
        path = request.url.path
        if path.startswith(
            ("/health", "/api/health", "/docs", "/redoc", "/openapi.json")
        ) or path.endswith("/ping"):
            return await call_next(request)

        # IP real del cliente: X-Forwarded-For solo cuenta si viene de un proxy de confianza
        client_ip = ip_cliente(request)

        now = time.time()
        window = float(settings.RATE_LIMIT_WINDOW_SECONDS)
        max_requests = settings.RATE_LIMIT_MAX_REQUESTS

        # Filtrar timestamps dentro de la ventana actual
        cutoff = now - window
        timestamps = [t for t in _request_records[client_ip] if t > cutoff]

        if len(timestamps) >= max_requests:
            retry_after = int(window - (now - timestamps[0])) + 1
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Demasiadas peticiones. Límite de tasa excedido temporalmente (OWASP Rate Limiting).",
                    "retry_after_seconds": max(1, retry_after),
                },
                headers={
                    "Retry-After": str(max(1, retry_after)),
                    "X-RateLimit-Limit": str(max_requests),
                    "X-RateLimit-Remaining": "0",
                },
            )

        # Registrar petición actual
        timestamps.append(now)
        _request_records[client_ip] = timestamps

        response: Response = await call_next(request)

        # Inyectar cabeceras informativas de Rate Limit
        remaining = max(0, max_requests - len(timestamps))
        response.headers["X-RateLimit-Limit"] = str(max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(now + window))

        return response
