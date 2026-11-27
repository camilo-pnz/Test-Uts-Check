"""Modelos ORM: UserStory y AcceptanceCriteria."""

from __future__ import annotations

import enum
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.evaluation import EvaluationResult
    from app.models.expert_review import ExpertReview
    from app.models.project import Project, ProjectRequirement
    from app.models.user import User


class StoryStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    EVALUATED = "EVALUATED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class UserStory(Base):
    __tablename__ = "user_stories"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[StoryStatus] = mapped_column(
        Enum(StoryStatus, name="storystatus"),
        default=StoryStatus.DRAFT,
        nullable=False,
    )
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    # Último usuario que modificó la historia (permite distinguir ediciones de docente/estudiante)
    last_editor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    # Requerimiento del docente que esta HU desglosa (opcional, Sprint 8)
    requirement_id: Mapped[int | None] = mapped_column(
        ForeignKey("project_requirements.id"), nullable=True, index=True
    )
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
    project: Mapped[Project] = relationship(  # type: ignore[name-defined]
        "Project", back_populates="stories"
    )
    author: Mapped[User] = relationship(  # type: ignore[name-defined]
        "User", back_populates="stories", foreign_keys=[author_id]
    )
    last_editor: Mapped[User | None] = relationship(  # type: ignore[name-defined]
        "User", foreign_keys=[last_editor_id]
    )
    requirement: Mapped[ProjectRequirement | None] = relationship(  # type: ignore[name-defined]
        "ProjectRequirement", back_populates="stories"
    )
    acceptance_criteria: Mapped[list[AcceptanceCriteria]] = relationship(
        "AcceptanceCriteria",
        back_populates="story",
        cascade="all, delete-orphan",
        order_by="AcceptanceCriteria.order",
    )
    evaluations: Mapped[list[EvaluationResult]] = relationship(  # type: ignore[name-defined]
        "EvaluationResult", back_populates="story", cascade="all, delete-orphan"
    )
    expert_reviews: Mapped[list[ExpertReview]] = relationship(  # type: ignore[name-defined]
        "ExpertReview",
        back_populates="story",
        cascade="all, delete-orphan",
        order_by="ExpertReview.created_at.desc()",
    )

    @property
    def last_evaluation(self) -> dict | None:
        if self.evaluations:
            ev = sorted(self.evaluations, key=lambda e: e.evaluated_at, reverse=True)[0]
            b_norm = (ev.banda or "").strip().lower().replace("ó", "o")
            icono = "✅" if "aprobada" in b_norm else ("🔶" if "revision" in b_norm else "❌")
            return {
                "id": ev.id,
                "score_global": ev.score_global,
                "banda": ev.banda,
                "icono_banda": icono,
                "scores_dimensiones": ev.scores_dimensiones,
                "hallazgos": ev.hallazgos or [],
                "rubrica_version": ev.rubrica_version,
                "evaluated_at": ev.evaluated_at,
            }
        return None

    @property
    def latest_review(self) -> dict | None:
        if self.expert_reviews:
            min_dt = datetime.min.replace(tzinfo=UTC)
            r = sorted(self.expert_reviews, key=lambda rev: rev.created_at or min_dt, reverse=True)[
                0
            ]
            evaluator = r.evaluator
            role_val = (
                evaluator.role.value
                if evaluator and hasattr(evaluator.role, "value")
                else str(evaluator.role if evaluator else "DOCENTE")
            )
            return {
                "id": r.id,
                "story_id": r.story_id,
                "evaluator_id": r.evaluator_id,
                "evaluator_name": evaluator.full_name if evaluator else "Docente Evaluador",
                "evaluator_email": evaluator.email if evaluator else "",
                "evaluator_role": role_val,
                "score_experto": r.score_experto,
                "banda_experto": r.banda_experto,
                "comentarios": r.comentarios,
                "scores_dimensiones": r.scores_dimensiones,
                "criterios_evaluados": r.criterios_evaluados,
                "created_at": r.created_at,
                "updated_at": r.updated_at,
            }
        return None

    def __repr__(self) -> str:
        return f"<UserStory id={self.id} title={self.title!r} v{self.version} {self.status}>"


class AcceptanceCriteria(Base):
    __tablename__ = "acceptance_criteria"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("user_stories.id"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # True si el criterio lo definió el docente (el estudiante no lo edita ni lo evalúa el motor)
    by_teacher: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relaciones
    story: Mapped[UserStory] = relationship("UserStory", back_populates="acceptance_criteria")

    def __repr__(self) -> str:
        return f"<AcceptanceCriteria id={self.id} story={self.story_id} order={self.order}>"
