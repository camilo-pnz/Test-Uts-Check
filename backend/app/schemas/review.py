"""Esquemas Pydantic para Valoración Experta Docente (Sprint 6)."""

from __future__ import annotations

import json
import unicodedata
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DimensionScoresInput(BaseModel):
    estructura: float = Field(..., ge=0.0, le=100.0)
    claridad: float = Field(..., ge=0.0, le=100.0)
    criterios_ac: float = Field(..., ge=0.0, le=100.0)
    atomicidad: float = Field(..., ge=0.0, le=100.0)
    estimabilidad: float = Field(..., ge=0.0, le=100.0)


DIMENSIONES_VALIDAS = {"estructura", "claridad", "criterios_ac", "atomicidad", "estimabilidad"}
BANDAS_DOCENTE = {
    "aprobada": "Aprobada",
    "requiere revision": "Requiere revisión",
    "revision": "Requiere revisión",
    "rechazada": "Rechazada",
}
MAX_CRITERIOS_EVALUADOS = 50
MAX_BYTES_CRITERIOS_EVALUADOS = 20_000


def _sin_tildes(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


def _banda_de_puntaje(score: float) -> str:
    return "Aprobada" if score >= 80 else ("Requiere revisión" if score >= 60 else "Rechazada")


_ORDEN_BANDAS = ["Rechazada", "Requiere revisión", "Aprobada"]


class ExpertReviewCreate(BaseModel):
    score_experto: float = Field(
        ..., ge=0.0, le=100.0, description="Calificación cuantitativa docente (0 - 100)"
    )
    banda_experto: str = Field(
        ..., description="Banda docente: Aprobada | Requiere revision | Rechazada"
    )
    comentarios: str | None = Field(
        None, max_length=2000, description="Observaciones y retroalimentación cualitativa"
    )
    scores_dimensiones: dict[str, float] | None = Field(
        None, description="Puntajes manuales por dimensión INVEST asignados por el docente"
    )
    criterios_evaluados: list[dict] | None = Field(
        None,
        max_length=MAX_CRITERIOS_EVALUADOS,
        description="Detalle de criterios de aceptación revisados",
    )

    @field_validator("banda_experto")
    @classmethod
    def _banda_exacta(cls, valor: str) -> str:
        """Solo las tres bandas (con o sin tilde). Antes «no aprobada» se tomaba como Aprobada."""
        clave = " ".join(_sin_tildes(valor).strip().lower().split())
        if clave not in BANDAS_DOCENTE:
            raise ValueError("banda_experto debe ser Aprobada, Requiere revisión o Rechazada.")
        return BANDAS_DOCENTE[clave]

    @field_validator("scores_dimensiones")
    @classmethod
    def _dimensiones_validas(cls, valor: dict[str, float] | None) -> dict[str, float] | None:
        if valor is None:
            return None
        desconocidas = set(valor) - DIMENSIONES_VALIDAS
        if desconocidas:
            raise ValueError(f"Dimensiones desconocidas: {sorted(desconocidas)}.")
        if any(not 0 <= v <= 100 for v in valor.values()):
            raise ValueError("Cada puntaje por dimensión debe estar entre 0 y 100.")
        return valor

    @field_validator("criterios_evaluados")
    @classmethod
    def _criterios_acotados(cls, valor: list[dict] | None) -> list[dict] | None:
        tamano = len(json.dumps(valor, ensure_ascii=False)) if valor else 0
        if tamano > MAX_BYTES_CRITERIOS_EVALUADOS:
            raise ValueError("criterios_evaluados es demasiado grande.")
        return valor

    @model_validator(mode="after")
    def _banda_coherente_con_puntaje(self) -> ExpertReviewCreate:
        """
        El docente puede ajustar la banda que sugiere su puntaje en un nivel (criterio
        experto), pero no contradecirlo: «Aprobada» con < 60 o «Rechazada» con >= 80.
        """
        sugerida = _ORDEN_BANDAS.index(_banda_de_puntaje(self.score_experto))
        elegida = _ORDEN_BANDAS.index(self.banda_experto)
        if abs(sugerida - elegida) > 1:
            raise ValueError(
                f"La banda «{self.banda_experto}» contradice el puntaje {self.score_experto:g}."
            )
        return self


class ExpertReviewUpdate(BaseModel):
    score_experto: float | None = Field(None, ge=0.0, le=100.0)
    banda_experto: str | None = None
    comentarios: str | None = None
    scores_dimensiones: dict[str, float] | None = None
    criterios_evaluados: list[dict] | None = None


class ExpertReviewOut(BaseModel):
    id: int
    story_id: int
    evaluator_id: int
    evaluator_name: str = "Docente / Evaluador"
    evaluator_email: str = ""
    evaluator_role: str = "DOCENTE"
    score_experto: float
    banda_experto: str
    comentarios: str | None = None
    scores_dimensiones: dict | None = None
    criterios_evaluados: list | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
