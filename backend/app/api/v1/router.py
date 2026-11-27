from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1.endpoints import (
    analytics,
    assistant,
    auth,
    evaluate,
    exports,
    projects,
    requirements,
    reviews,
    security_audit,
    semantic,
    stories,
)
from app.core.input_guard import blindar_entrada

# Blindaje global: toda escritura pasa por el control de texto aleatorio, sin sentido e inyección
api_router = APIRouter(dependencies=[Depends(blindar_entrada)])

# Sprint 1: Motor de evaluacion standalone
api_router.include_router(evaluate.router, tags=["evaluacion"])

# Sprint 2: Auth + Proyectos + Historias
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(stories.router)

# Sprint 5: Similitud semántica y detección de duplicados
api_router.include_router(semantic.router)

# Sprint 6: Panel docente, valoración experta, métricas y exportación
api_router.include_router(analytics.router)
api_router.include_router(reviews.router)
api_router.include_router(exports.router)

# Sprint 7: IA Generativa desacoplada y Auditoría de Seguridad OWASP
api_router.include_router(assistant.router)
api_router.include_router(security_audit.router)

# Sprint 8: Requerimientos del docente desglosados en historias de usuario
api_router.include_router(requirements.router)


@api_router.get("/ping", tags=["utils"])
async def ping() -> dict:
    """Endpoint de prueba de conectividad de la API v1."""
    return {"message": "pong"}
