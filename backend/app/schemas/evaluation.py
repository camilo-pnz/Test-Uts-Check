"""
schemas/evaluation.py — Schemas Pydantic para el endpoint de evaluación de HUs.
"""

from __future__ import annotations

import json
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

MAX_CRITERIOS = 30
MAX_LARGO_CRITERIO = 2000
MAX_BYTES_METADATOS = 4096

Criterio = Annotated[str, Field(max_length=MAX_LARGO_CRITERIO)]

# ─── Request ─────────────────────────────────────────────────────────────────


class HUEvaluationRequest(BaseModel):
    """Datos de entrada para evaluar una Historia de Usuario."""

    texto: str = Field(
        ...,
        min_length=5,
        max_length=4000,
        description="Texto completo de la historia de usuario a evaluar.",
        examples=[
            "Como estudiante, quiero subir mis tareas en PDF "
            "para que el profesor las revise antes de la fecha límite."
        ],
    )
    criterios: list[Criterio] | None = Field(
        default=None,
        max_length=MAX_CRITERIOS,
        description="Lista opcional de criterios de aceptación explícitos asociados a la HU.",
    )
    metadatos: dict | None = Field(
        default=None,
        description=(
            "Metadatos opcionales asociados a la HU " "(id_hu, id_proyecto, autor, etc.)."
        ),
    )

    @field_validator("texto")
    @classmethod
    def _sin_caracteres_de_control(cls, valor: str) -> str:
        """Quita NUL y otros caracteres de control (se conservan salto de línea y tabulador)."""
        return "".join(c for c in valor if c in "\n\r\t" or (ord(c) >= 32 and ord(c) != 127))

    @field_validator("metadatos")
    @classmethod
    def _metadatos_acotados(cls, valor: dict | None) -> dict | None:
        if valor is not None and len(json.dumps(valor, ensure_ascii=False)) > MAX_BYTES_METADATOS:
            raise ValueError(f"metadatos no puede superar {MAX_BYTES_METADATOS} caracteres.")
        return valor


# ─── Hallazgo individual ─────────────────────────────────────────────────────


class FindingItem(BaseModel):
    """Representa un hallazgo de calidad en la Historia de Usuario."""

    id_regla: str = Field(..., description="Identificador de la regla (p. ej. E001, C001).")
    nombre: str = Field(..., description="Nombre corto del hallazgo.")
    dimension: str = Field(default="general", description="Dimensión de la rúbrica afectada.")
    severidad: str = Field(
        ...,
        description="Severidad del hallazgo: CRÍTICO | MAYOR | MENOR.",
        pattern="^(CRÍTICO|MAYOR|MENOR)$",
    )
    mensaje: str = Field(..., description="Descripción del problema detectado.")
    sugerencia: str = Field(..., description="Recomendación concreta para corregir el hallazgo.")
    valor_detectado: str | None = Field(
        default=None,
        description="Valor o texto específico que activó el hallazgo (p. ej. términos vagos).",
    )
    impacto_dimension: float = Field(
        default=0.0,
        description="Puntos (0–100) que este hallazgo descontó de su dimensión.",
    )


# ─── Explicación del puntaje (Sprint 3) ───────────────────────────────────────────


class ExplicacionRegla(BaseModel):
    id_regla: str
    nombre: str
    severidad: str
    impacto_dimension: float = 0.0
    impacto_global: float = Field(0.0, description="Puntos que resta al score global.")


class ExplicacionDimension(BaseModel):
    dimension: str
    descripcion: str
    peso: float
    score: float
    contribucion: float = Field(..., description="score × peso: puntos que aporta al global.")
    perdida: float = Field(..., description="Puntos que esta dimensión le quita al global.")
    limitado_a_cero: bool = False
    reglas_aplicadas: list[ExplicacionRegla] = Field(default_factory=list)


class Explicacion(BaseModel):
    formula: str
    score_global: float
    perdida_total: float
    dimensiones: list[ExplicacionDimension]
    rubrica_version: str
    catalogo_version: str | None = None


# ─── Response ─────────────────────────────────────────────────────────────────


class ScoresDimensiones(BaseModel):
    """Puntuaciones individuales por cada dimensión de la rúbrica (0–100)."""

    estructura: float = Field(..., ge=0, le=100)
    claridad: float = Field(..., ge=0, le=100)
    atomicidad: float = Field(..., ge=0, le=100)
    estimabilidad: float = Field(..., ge=0, le=100)
    criterios_ac: float = Field(..., ge=0, le=100)


class HallazgosPorSeveridad(BaseModel):
    """Conteo de hallazgos agrupados por severidad."""

    CRÍTICO: int = Field(0, ge=0)
    MAYOR: int = Field(0, ge=0)
    MENOR: int = Field(0, ge=0)


class HUEvaluationResponse(BaseModel):
    """Resultado completo de la evaluación de una Historia de Usuario."""

    score_global: float = Field(
        ...,
        ge=0,
        le=100,
        description="Puntuación global ponderada (0–100).",
    )
    banda: str = Field(
        ...,
        description="Clasificación de calidad: 'Aprobada' | 'Requiere revisión' | 'Rechazada'.",
    )
    icono_banda: str = Field(
        ...,
        description="Icono representativo de la banda (✅ / 🔶 / ❌).",
    )
    scores_dimensiones: ScoresDimensiones = Field(
        ...,
        description="Puntuación desglosada por cada dimensión de la rúbrica.",
    )
    hallazgos: list[FindingItem] = Field(
        default_factory=list,
        description="Lista de hallazgos de calidad detectados.",
    )
    n_hallazgos_por_severidad: HallazgosPorSeveridad = Field(
        ...,
        description="Conteo de hallazgos agrupados por severidad.",
    )
    texto_original: str = Field(..., description="Texto de la HU tal como fue recibido.")
    rubrica_version: str = Field(..., description="Versión de la rúbrica utilizada.")
    catalogo_version: str | None = Field(
        default=None, description="Versión del catálogo de términos utilizado."
    )
    explicacion: Explicacion | None = Field(
        default=None,
        description="Desglose explicable de cómo se calculó el puntaje global.",
    )
    analisis_criterios: list[dict] | None = Field(
        default=None,
        description="Análisis detallado de cada criterio de aceptación BDD (Gherkin).",
    )
    sugerencias_plantilla: list[dict] | None = Field(
        default=None,
        description="Sugerencias de reescritura por plantilla aplicables con 1 clic.",
    )
    metadatos: dict | None = Field(
        default=None,
        description="Metadatos de la request, si se proporcionaron.",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "score_global": 75.5,
                "banda": "Requiere revisión",
                "icono_banda": "🔶",
                "scores_dimensiones": {
                    "estructura": 100.0,
                    "claridad": 70.0,
                    "atomicidad": 100.0,
                    "estimabilidad": 100.0,
                    "criterios_ac": 0.0,
                },
                "hallazgos": [
                    {
                        "id_regla": "CA001",
                        "nombre": "Sin criterios de aceptación",
                        "dimension": "criterios_ac",
                        "severidad": "MAYOR",
                        "mensaje": "No se detectaron criterios de aceptación.",
                        "sugerencia": "Agrega al menos un criterio en formato Dado/Cuando/Entonces.",
                        "valor_detectado": None,
                    }
                ],
                "n_hallazgos_por_severidad": {"CRÍTICO": 0, "MAYOR": 1, "MENOR": 0},
                "texto_original": "Como estudiante, quiero subir mis tareas...",
                "rubrica_version": "1.0.0",
                "metadatos": None,
            }
        }
    }
