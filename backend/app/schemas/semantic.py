"""
Esquemas Pydantic para el módulo de Similitud Semántica y Detección de Duplicados (Sprint 5).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SemanticSimilarityRequest(BaseModel):
    texto_a: str = Field(
        ..., min_length=3, max_length=4000, description="Texto de la primera historia de usuario"
    )
    texto_b: str = Field(
        ..., min_length=3, max_length=4000, description="Texto de la segunda historia de usuario"
    )


class SemanticSimilarityResponse(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0, description="Puntaje de similitud coseno entre 0 y 1")
    porcentaje: float = Field(
        ..., ge=0.0, le=100.0, description="Porcentaje de similitud (0 a 100%)"
    )
    clasificacion: str = Field(
        ..., description="DUPLICADO_EXACTO | ALTA_REDUNDANCIA | SIMILITUD_MODERADA | INDEPENDIENTE"
    )
    nivel: str = Field(
        ..., description="Nivel de severidad de la duplicidad: Crítico | Alto | Medio | Bajo"
    )
    diagnostico: str = Field(..., description="Explicación pedagógica de la similitud detectada")
    recomendacion: str = Field(..., description="Acción sugerida para el equipo de desarrollo")
    es_duplicado: bool = Field(
        ..., description="Indica si supera el umbral de alerta de duplicidad"
    )
    color: str = Field(
        ..., description="Token de color sugerido para UI: rose | amber | blue | emerald"
    )
    modelo_usado: str = Field(..., description="Nombre del modelo de embeddings empleado")


class CandidateStoryInput(BaseModel):
    id: int | None = None
    title: str = Field("Historia sin título", max_length=500)
    text: str = Field(..., max_length=4000)
    version: int = 1


class CheckDuplicatesRequest(BaseModel):
    texto_objetivo: str = Field(
        ...,
        min_length=3,
        max_length=4000,
        description="Texto de la historia que se desea contrastar",
    )
    story_id: int | None = Field(
        None, description="ID opcional para excluirse a sí misma si ya existe"
    )
    candidates: list[CandidateStoryInput] | None = Field(
        None, max_length=200, description="Lista opcional de historias candidatas"
    )
    project_id: int | None = Field(
        None, description="ID del proyecto para consultar sus historias en base de datos"
    )
    threshold: float = Field(
        0.55, ge=0.0, le=1.0, description="Umbral mínimo para reportar una coincidencia"
    )


class DuplicateMatchItem(BaseModel):
    story_id: int | None
    title: str
    text: str
    version: int
    score: float
    porcentaje: float
    clasificacion: str
    nivel: str
    diagnostico: str
    recomendacion: str
    es_duplicado: bool
    color: str


class CheckDuplicatesResponse(BaseModel):
    target_text: str
    total_evaluated: int
    duplicates_found_count: int
    matches: list[DuplicateMatchItem]
    threshold_used: float
    modelo_usado: str


class ProjectSimilarityMatrixResponse(BaseModel):
    project_id: int
    total_stories: int
    duplicate_pairs_count: int
    indice_redundancia: float
    nivel_redundancia: str
    stories: list[dict[str, Any]]
    matrix: list[list[float]]
    duplicate_pairs: list[dict[str, Any]]
    modelo_usado: str
