"""Modelo ORM: ExpertReview (Valoración Docente / Experta - Sprint 6)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.story import UserStory
    from app.models.user import User

JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class ExpertReview(Base):
    __tablename__ = "expert_reviews"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("user_stories.id"), nullable=False, index=True)
    evaluator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    score_experto: Mapped[float] = mapped_column(Float, nullable=False)
    banda_experto: Mapped[str] = mapped_column(String(50), nullable=False)
    comentarios: Mapped[str | None] = mapped_column(Text, nullable=True)
    scores_dimensiones: Mapped[dict | None] = mapped_column(JSON_TYPE, nullable=True)
    criterios_evaluados: Mapped[list | None] = mapped_column(JSON_TYPE, nullable=True)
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
    story: Mapped[UserStory] = relationship(  # type: ignore[name-defined]
        "UserStory", back_populates="expert_reviews"
    )
    evaluator: Mapped[User] = relationship(  # type: ignore[name-defined]
        "User", back_populates="expert_reviews", foreign_keys=[evaluator_id]
    )

    def __repr__(self) -> str:
        return (
            f"<ExpertReview id={self.id} story={self.story_id} "
            f"evaluator={self.evaluator_id} score={self.score_experto} banda={self.banda_experto!r}>"
        )
