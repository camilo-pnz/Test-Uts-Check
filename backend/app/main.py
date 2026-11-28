from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

import app.models.evaluation  # noqa: F401
import app.models.expert_review  # noqa: F401
import app.models.project  # noqa: F401
import app.models.security_block  # noqa: F401
import app.models.story  # noqa: F401

# Importar modelos ORM para registrar metadatos en Base
import app.models.user  # noqa: F401
from app.api.v1.router import api_router
from app.core.body_limit import LimiteCuerpoMiddleware
from app.core.config import settings
from app.core.frontend import montar_frontend
from app.core.rate_limit import RateLimitMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.db.session import engine
from app.nlp.similarity import modelo_de_similitud_activo, precargar_modelo_en_segundo_plano


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # El modelo de similitud tarda unos segundos en cargar: se precarga en un hilo para que
    # la API responda desde el inicio y la primera comparación no espere.
    precargar_modelo_en_segundo_plano()
    yield


app = FastAPI(
    title="HU-CHECK UTS API",
    description=(
        "API para la evaluación inteligente de calidad de historias de usuario "
        "en proyectos académicos de software."
    ),
    version="0.8.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── Seguridad & Endurecimiento OWASP ────────────────────────────────────────
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
# Se registra al final para ejecutarse primero: corta cuerpos enormes antes que nada
app.add_middleware(LimiteCuerpoMiddleware)

# ─── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ─────────────────────────────────────────────────────────────────
app.include_router(api_router, prefix="/api/v1")


# ─── Health check ────────────────────────────────────────────────────────────
def base_datos_activa() -> bool:
    """True si la base de datos responde a una consulta mínima (lo muestra el «led» del frontend)."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001 — cualquier fallo de conexión es «inactiva»
        return False


@app.api_route("/health", methods=["GET", "HEAD"], tags=["health"])
@app.api_route("/api/health", methods=["GET", "HEAD"], tags=["health"])
async def health_check() -> dict:
    """Endpoint de salud para monitoreo y CI."""
    bd_activa = await run_in_threadpool(base_datos_activa)
    return {
        "status": "ok",
        # Estado de la base de datos: el frontend lo muestra como un led verde o rojo
        "base_datos": "activa" if bd_activa else "inactiva",
        "version": "0.8.0",
        "sprint": 8,
        "sprint_title": "Alineación Scrum: Constructor, Producto Backlog y Requerimientos",
        # El selector oculto de cuentas de prueba (Ctrl + Alt + -) solo funciona si está activo
        "demo_mode": settings.demo_activo,
        # spacy_es_core_news_md = respaldo menos preciso (falta el modelo de Sentence Transformers)
        "modelo_similitud": modelo_de_similitud_activo(),
        # Solo enlaces https: la interfaz lo abre en otra pestaña
        "formulario_opinion": (
            settings.FEEDBACK_FORM_URL
            if (settings.FEEDBACK_FORM_URL or "").startswith("https://")
            else None
        ),
    }


# ─── Interfaz web (solo en despliegues de un contenedor, con FRONTEND_DIR) ────
# Va al final: su ruta comodín no debe tapar la API ni el health check.
montar_frontend(app)
