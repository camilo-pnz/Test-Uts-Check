"""Modelo ORM: User."""

from __future__ import annotations

import enum
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.evaluation import EvaluationResult
    from app.models.expert_review import ExpertReview
    from app.models.project import Project
    from app.models.story import UserStory
    from app.models.team import TeamMember


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    DOCENTE = "DOCENTE"
    ESTUDIANTE = "ESTUDIANTE"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="userrole"), default=UserRole.ESTUDIANTE, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    # Relaciones
    owned_projects: Mapped[list[Project]] = relationship(  # type: ignore[name-defined]
        "Project", back_populates="owner", foreign_keys="Project.owner_id"
    )
    team_memberships: Mapped[list[TeamMember]] = relationship(  # type: ignore[name-defined]
        "TeamMember", back_populates="user"
    )
    stories: Mapped[list[UserStory]] = relationship(  # type: ignore[name-defined]
        "UserStory", back_populates="author", foreign_keys="UserStory.author_id"
    )
    evaluations: Mapped[list[EvaluationResult]] = relationship(  # type: ignore[name-defined]
        "EvaluationResult", back_populates="evaluator"
    )
    expert_reviews: Mapped[list[ExpertReview]] = relationship(  # type: ignore[name-defined]
        "ExpertReview", back_populates="evaluator", foreign_keys="ExpertReview.evaluator_id"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"
