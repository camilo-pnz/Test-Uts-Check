"""
Middleware de Cabeceras de Seguridad HTTP (OWASP ASVS / Top 10 - Sprint 7).
Inyecta cabeceras de endurecimiento en todas las respuestas HTTP de la API.
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core import frontend
from app.core.config import settings
from app.core.red import es_https


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response: Response = await call_next(request)

        if not settings.ENABLE_SECURITY_HEADERS:
            return response

        # Prevención de ataques MIME-sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevención de Clickjacking. Si se permite incrustar la app (p. ej. en la página de
        # Hugging Face), lo decide la CSP frame-ancestors y no se envía X-Frame-Options.
        if settings.FRAME_ANCESTORS.strip() == "'none'":
            response.headers["X-Frame-Options"] = "DENY"

        # X-XSS-Protection ya no se envía: está obsoleta y en navegadores antiguos el filtro
        # podía abrir fugas de información. La protección real es la CSP de abajo.

        # HSTS solo tiene efecto (y solo debe enviarse) sobre HTTPS
        if es_https(request):
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        # Política de Referrer para privacidad
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Restricción de permisos y APIs sensibles del dispositivo
        response.headers["Permissions-Policy"] = (
            "geolocation=(), camera=(), microphone=(), payment=()"
        )

        # Content-Security-Policy (CSP) básica para APIs REST
        # Permite Swagger UI (/docs) y ReDoc funcionar correctamente mientras protege endpoints
        # Las páginas de la interfaz (si las sirve el backend) usan su propia CSP.
        if frontend.es_ruta_de_interfaz(request.url.path):
            response.headers["Content-Security-Policy"] = frontend.CSP_FRONTEND or ""
        elif not request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
            response.headers["Content-Security-Policy"] = (
                f"default-src 'self'; frame-ancestors {settings.FRAME_ANCESTORS}; "
                "object-src 'none';"
            )

        return response
