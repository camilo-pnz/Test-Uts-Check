"""Schemas Pydantic para proyectos."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.project import ProjectStatus
from app.schemas.auth import UserOut


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    docente_id: int | None = Field(
        default=None, description="Docente evaluador asignado al proyecto"
    )
    estudiante_id: int | None = Field(
        default=None, description="Estudiante responsable asignado al proyecto"
    )


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    status: ProjectStatus | None = None
    docente_id: int | None = Field(default=None, description="Docente evaluador asignado")
    estudiante_id: int | None = Field(default=None, description="Estudiante responsable asignado")


class ProjectCriterionOut(BaseModel):
    id: int
    description: str
    order: int

    model_config = {"from_attributes": True}


class ProjectCriteriaUpdate(BaseModel):
    """Lista completa de criterios generales del proyecto (reemplaza la anterior)."""

    criteria: list[str] = Field(default_factory=list, max_length=30)


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str | None
    status: ProjectStatus
    owner_id: int
    docente_id: int | None = None
    estudiante_id: int | None = None
    owner: UserOut | None = None
    docente: UserOut | None = None
    estudiante: UserOut | None = None
    general_criteria: list[ProjectCriterionOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectOutDetail(ProjectOut):
    pass
