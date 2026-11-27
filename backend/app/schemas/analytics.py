"""Esquemas Pydantic para Métricas, Panel Docente y Analítica (Sprint 6)."""

from __future__ import annotations

from pydantic import BaseModel


class BandaDistributionItem(BaseModel):
    count: int = 0
    porcentaje: float = 0.0


class TopFindingItem(BaseModel):
    id_regla: str
    nombre: str
    severidad: str
    frecuencia: int
    porcentaje_historias: float
    sugerencia: str


class ConcordanceSummary(BaseModel):
    total_comparadas: int
    concordancia_exacta_banda_pct: float
    brecha_promedio_score: float
    tendencia: str


class ProjectAnalyticsResponse(BaseModel):
    project_id: int
    project_name: str
    total_historias: int
    historias_evaluadas: int
    historias_con_revision_docente: int
    cobertura_evaluacion_pct: float
    score_promedio_auto: float
    score_promedio_docente: float | None = None
    distribucion_bandas: dict[str, BandaDistributionItem]
    promedios_dimensiones: dict[str, float]
    dimension_mas_critica: str
    dimension_mas_solida: str
    top_hallazgos_frecuentes: list[TopFindingItem]
    concordancia_evaluadores: ConcordanceSummary | None = None
    indice_redundancia: float | None = None
    nivel_redundancia: str | None = None
