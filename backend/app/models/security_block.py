"""Modelo ORM: SecurityBlock (registro de entradas bloqueadas por el blindaje)."""

from __future__ import annotations

import enum
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class BlockStatus(str, enum.Enum):
    REGISTRADO = "REGISTRADO"  # bloqueo sin reclamo
    APELADO = "APELADO"  # el usuario indicó que es un error; pendiente de revisión
    FALSO_POSITIVO = "FALSO_POSITIVO"  # el docente confirmó que el texto era legítimo
    CONFIRMADO = "CONFIRMADO"  # el docente confirmó que el bloqueo era correcto


class SecurityBlock(Base):
    __tablename__ = "security_blocks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    ip: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tipo: Mapped[str] = mapped_column(String(32), nullable=False)
    campo: Mapped[str] = mapped_column(String(64), nullable=False)
    fragmento: Mapped[str] = mapped_column(Text, nullable=False)
    ruta: Mapped[str] = mapped_column(String(255), nullable=False)
    # Se guarda como texto (no Enum nativo) para no requerir un tipo nuevo en PostgreSQL
    estado: Mapped[str] = mapped_column(
        String(20), default=BlockStatus.REGISTRADO.value, nullable=False
    )
    apelacion_motivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    resuelto_por_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
    )
    resuelto_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User | None] = relationship("User", foreign_keys=[user_id])
    resuelto_por: Mapped[User | None] = relationship("User", foreign_keys=[resuelto_por_id])

    def __repr__(self) -> str:
        return f"<SecurityBlock id={self.id} tipo={self.tipo} estado={self.estado}>"
