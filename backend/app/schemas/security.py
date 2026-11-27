"""Esquemas Pydantic para Auditoría y Checklist OWASP (Sprint 7)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class OWASPChecklistItem(BaseModel):
    codigo: str
    nombre: str
    estado: str
    descripcion: str
    mecanismo_implementado: str


class SecurityAuditResponse(BaseModel):
    cumplimiento_general_pct: float
    items: list[OWASPChecklistItem]
    rate_limit_activo: bool
    cabeceras_seguridad_activas: bool
    max_input_length: int
    servidor_seguro: str = "FastAPI + Starlette Endurecido"
    # Problemas de configuración detectados (vacío si todo está bien)
    problemas_configuracion: list[str] = []


class SecurityBlockOut(BaseModel):
    id: int
    user_id: int | None = None
    usuario: str | None = None
    usuario_rol: str | None = None
    ip: str
    tipo: str
    campo: str
    fragmento: str
    ruta: str
    estado: str
    apelacion_motivo: str | None = None
    created_at: datetime
    resuelto_at: datetime | None = None
    resuelto_por: str | None = None


class SecurityBlocksResponse(BaseModel):
    total: int
    pendientes_de_revision: int
    por_tipo: dict[str, int]
    usuarios_en_pausa: list[str]
    bloqueos: list[SecurityBlockOut]


class BlockAppealRequest(BaseModel):
    motivo: str | None = Field(default=None, max_length=500)


class BlockResolveRequest(BaseModel):
    estado: Literal["FALSO_POSITIVO", "CONFIRMADO"]
