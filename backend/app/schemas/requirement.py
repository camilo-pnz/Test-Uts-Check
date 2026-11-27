"""Schemas Pydantic para los requerimientos del proyecto (Sprint 8)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.project import RequirementPriority, RequirementType

PATRON_CODIGO = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,19}$"


class RequirementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str | None = Field(
        default=None,
        pattern=PATRON_CODIGO,
        description="Código único en el proyecto (p. ej. RF-01). Si se omite se genera solo.",
    )
    type: RequirementType = RequirementType.FUNCIONAL
    title: str = Field(..., min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    priority: RequirementPriority = RequirementPriority.MEDIA


class RequirementUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str | None = Field(default=None, pattern=PATRON_CODIGO)
    type: RequirementType | None = None
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    priority: RequirementPriority | None = None
    order: int | None = Field(default=None, ge=1)


class RequirementSummary(BaseModel):
    """Datos mínimos del requerimiento que se muestran junto a cada historia."""

    id: int
    code: str
    title: str

    model_config = {"from_attributes": True}


class RequirementOut(RequirementSummary):
    project_id: int
    type: str
    description: str | None = None
    priority: str
    order: int
    created_by_id: int | None = None
    created_at: datetime
    updated_at: datetime
    stories_count: int = Field(
        0, description="Historias de usuario que desglosan este requerimiento"
    )
