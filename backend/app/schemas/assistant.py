"""Esquemas Pydantic para el Asistente IA Generativo (Sprint 7)."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field

Criterio = Annotated[str, Field(max_length=2000)]


class ImproveStoryRequest(BaseModel):
    text: str = Field(
        ..., min_length=3, max_length=4000, description="Texto de la historia a mejorar"
    )
    findings: list[dict] | None = Field(
        None, max_length=50, description="Hallazgos opcionales de la evaluación automática"
    )
    criteria: list[Criterio] | None = Field(
        None, max_length=30, description="Criterios actuales opcionales"
    )


class ImproveStoryResponse(BaseModel):
    historia_reescrita: str
    criterios_sugeridos: list[str]
    explicacion_cambios: list[str]
    proveedor_usado: str
    latencia_ms: int
    es_valida: bool = True


class GenerateCriteriaRequest(BaseModel):
    text: str = Field(
        ..., min_length=3, max_length=4000, description="Texto de la historia de usuario"
    )
    count: int = Field(3, ge=1, le=5, description="Cantidad de escenarios a generar")


class GenerateCriteriaResponse(BaseModel):
    historia_origen: str
    criterios: list[str]
    total: int
    proveedor_usado: str
    latencia_ms: int


class ExplainRuleRequest(BaseModel):
    rule_id: str = Field(
        ...,
        min_length=2,
        max_length=20,
        description="Código de la regla (p. ej. E001, C001, CA001)",
    )
    context: str | None = Field(
        "", max_length=500, description="Texto o fragmento de contexto evaluado"
    )


class ExplainRuleResponse(BaseModel):
    id_regla: str
    nombre: str
    explicacion: str
    solucion_recomendada: str
    contexto_evaluado: str | None = None


class EvaluateStoryWithAIRequest(BaseModel):
    text: str = Field(
        ..., min_length=3, max_length=4000, description="Texto de la historia de usuario a evaluar"
    )
    criteria: list[Criterio] | None = Field(
        None, max_length=30, description="Criterios de aceptación asociados"
    )


class EvaluateStoryWithAIResponse(BaseModel):
    score_global: int
    banda: str
    icono_banda: str
    scores_dimensiones: dict[str, int]
    analisis_cualitativo: str
    fortalezas: list[str]
    recomendaciones: list[str]
    proveedor_usado: str
    latencia_ms: int


class AssistConstructionRequest(BaseModel):
    role: str | None = Field("", max_length=500, description="Rol o actor propuesto")
    action: str | None = Field("", max_length=500, description="Acción funcional deseada")
    benefit: str | None = Field("", max_length=500, description="Beneficio de negocio esperado")
    idea_previa: str | None = Field(
        "", max_length=2000, description="Idea en borrador o palabras clave"
    )


class AssistConstructionResponse(BaseModel):
    historia_sugerida: str
    criterios_sugeridos: list[str]
    rol: str
    accion: str
    beneficio: str
    consejo_pedagogico: str
    proveedor_usado: str
    latencia_ms: int
