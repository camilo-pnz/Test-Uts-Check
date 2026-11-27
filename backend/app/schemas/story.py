"""Schemas Pydantic para historias de usuario y criterios de aceptacion."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.story import StoryStatus
from app.schemas.evaluation import HUEvaluationResponse
from app.schemas.requirement import RequirementSummary
from app.schemas.review import ExpertReviewOut


class UserSummaryOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str

    model_config = {"from_attributes": True}


class EvaluationSummaryOut(BaseModel):
    id: int | None = None
    score_global: float
    banda: str
    icono_banda: str | None = None
    scores_dimensiones: dict[str, float] | None = None
    hallazgos: list[dict] = []
    rubrica_version: str | None = None
    evaluated_at: datetime | None = None

    model_config = {"from_attributes": True}


class AcceptanceCriteriaCreate(BaseModel):
    description: str = Field(..., min_length=5, max_length=2000)
    order: int = Field(default=1, ge=1)


class AcceptanceCriteriaOut(BaseModel):
    id: int
    description: str
    order: int
    by_teacher: bool = False

    model_config = {"from_attributes": True}


class TeacherCriteriaUpdate(BaseModel):
    """Criterios de aceptación específicos que el docente asigna a una historia."""

    criteria: list[str] = Field(default_factory=list, max_length=30)


class StoryCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=500)
    text: str = Field(..., min_length=10, max_length=4000)
    acceptance_criteria: list[AcceptanceCriteriaCreate] = Field(default_factory=list, max_length=30)
    requirement_id: int | None = Field(
        default=None, description="Requerimiento del proyecto que esta HU desglosa (opcional)"
    )


class StoryUpdate(BaseModel):
    """
    Edición de una HU. El estado NO se edita aquí: lo fijan el motor al evaluar y la
    valoración docente. Los campos desconocidos (p. ej. `status`) se rechazan con 422.
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=5, max_length=500)
    text: str | None = Field(default=None, min_length=10, max_length=4000)
    acceptance_criteria: list[AcceptanceCriteriaCreate] | None = Field(default=None, max_length=30)
    # Enviar `null` desvincula la HU del requerimiento; omitir el campo lo deja igual
    requirement_id: int | None = None


class StoryOut(BaseModel):
    id: int
    title: str
    text: str
    version: int
    status: StoryStatus
    project_id: int
    author_id: int
    requirement_id: int | None = None
    requirement: RequirementSummary | None = None
    created_at: datetime
    updated_at: datetime
    acceptance_criteria: list[AcceptanceCriteriaOut] = []
    author: UserSummaryOut | None = None
    last_editor: UserSummaryOut | None = None
    last_evaluation: EvaluationSummaryOut | None = None
    latest_review: ExpertReviewOut | None = None

    model_config = {"from_attributes": True}


class StoryOutWithEvaluation(StoryOut):
    """Historia con el ultimo resultado de evaluacion adjunto."""

    last_evaluation: HUEvaluationResponse | None = None


class StoryComparisonOut(BaseModel):
    """Comparativa de evolución entre dos evaluaciones de una historia."""

    story_id: int
    evaluacion_anterior_id: int
    evaluacion_actual_id: int
    score_anterior: float
    score_actual: float
    delta_score: float = Field(..., description="Diferencia de puntos: actual - anterior.")
    banda_anterior: str
    banda_actual: str
    mejora: bool = Field(..., description="True si el puntaje global aumentó o se mantuvo igual.")
    hallazgos_resueltos: list[dict] = Field(default_factory=list)
    hallazgos_nuevos: list[dict] = Field(default_factory=list)
    hallazgos_persistentes: list[dict] = Field(default_factory=list)
    delta_dimensiones: dict[str, float] = Field(default_factory=dict)
    fecha_anterior: datetime
    fecha_actual: datetime
