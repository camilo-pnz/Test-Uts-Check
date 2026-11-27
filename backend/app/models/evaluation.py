"""Modelo ORM: EvaluationResult."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.story import UserStory
    from app.models.user import User

JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("user_stories.id"), nullable=False)
    evaluator_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )  # None = evaluacion automatica
    score_global: Mapped[float] = mapped_column(Float, nullable=False)
    banda: Mapped[str] = mapped_column(String(50), nullable=False)
    scores_dimensiones: Mapped[dict] = mapped_column(JSON_TYPE, nullable=False)
    hallazgos: Mapped[list] = mapped_column(JSON_TYPE, nullable=False)
    rubrica_version: Mapped[str] = mapped_column(String(20), nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    # Relaciones
    story: Mapped[UserStory] = relationship(  # type: ignore[name-defined]
        "UserStory", back_populates="evaluations"
    )
    evaluator: Mapped[User | None] = relationship(  # type: ignore[name-defined]
        "User", back_populates="evaluations"
    )

    def __repr__(self) -> str:
        return (
            f"<EvaluationResult id={self.id} story={self.story_id} "
            f"score={self.score_global} banda={self.banda!r}>"
        )
