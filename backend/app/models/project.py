"""Modelo ORM: Project."""

from __future__ import annotations

import enum
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.story import UserStory
    from app.models.team import Team
    from app.models.user import User


class ProjectStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, name="projectstatus"),
        default=ProjectStatus.ACTIVE,
        nullable=False,
    )
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    docente_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    estudiante_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relaciones
    owner: Mapped[User] = relationship(  # type: ignore[name-defined]
        "User", back_populates="owned_projects", foreign_keys=[owner_id]
    )
    docente: Mapped[User | None] = relationship(  # type: ignore[name-defined]
        "User", foreign_keys=[docente_id]
    )
    estudiante: Mapped[User | None] = relationship(  # type: ignore[name-defined]
        "User", foreign_keys=[estudiante_id]
    )
    teams: Mapped[list[Team]] = relationship(  # type: ignore[name-defined]
        "Team", back_populates="project", cascade="all, delete-orphan"
    )
    stories: Mapped[list[UserStory]] = relationship(  # type: ignore[name-defined]
        "UserStory", back_populates="project", cascade="all, delete-orphan"
    )

    general_criteria: Mapped[list[ProjectCriterion]] = relationship(
        "ProjectCriterion",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ProjectCriterion.order",
    )

    requirements: Mapped[list[ProjectRequirement]] = relationship(
        "ProjectRequirement",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ProjectRequirement.order",
    )

    def __repr__(self) -> str:
        return f"<Project id={self.id} name={self.name!r} status={self.status}>"


class ProjectCriterion(Base):
    """Criterio de aceptación general definido por el docente para todo el proyecto."""

    __tablename__ = "project_criteria"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="general_criteria")


class RequirementType(str, enum.Enum):
    FUNCIONAL = "FUNCIONAL"
    NO_FUNCIONAL = "NO_FUNCIONAL"


class RequirementPriority(str, enum.Enum):
    ALTA = "ALTA"
    MEDIA = "MEDIA"
    BAJA = "BAJA"


class ProjectRequirement(Base):
    """
    Requerimiento del proyecto definido por el docente (Sprint 8). El estudiante lo desglosa
    en historias de usuario: cada HU puede enlazarse a un requerimiento (`requirement_id`).
    """

    __tablename__ = "project_requirements"
    __table_args__ = (
        UniqueConstraint("project_id", "code", name="uq_project_requirements_project_code"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    # Se guardan como texto (no Enum nativo) para no crear tipos en PostgreSQL
    type: Mapped[str] = mapped_column(String(20), nullable=False, default="FUNCIONAL")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(10), nullable=False, default="MEDIA")
    order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    project: Mapped[Project] = relationship("Project", back_populates="requirements")
    stories: Mapped[list[UserStory]] = relationship(  # type: ignore[name-defined]
        "UserStory", back_populates="requirement"
    )
