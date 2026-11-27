"""Schemas Pydantic para autenticacion y usuarios."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import UserRole

MAX_BYTES_CLAVE = 72


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=255)
    # El registro público crea ESTUDIANTE. DOCENTE exige `codigo_invitacion`; ADMIN no se acepta.
    role: UserRole = UserRole.ESTUDIANTE
    codigo_invitacion: str | None = Field(default=None, max_length=200)

    @field_validator("password")
    @classmethod
    def _cabe_en_bcrypt(cls, valor: str) -> str:
        """
        bcrypt solo usa los primeros 72 bytes: dos claves con el mismo comienzo serían
        equivalentes. Se rechazan las más largas (las tildes ocupan 2 bytes en UTF-8).
        """
        if len(valor.encode("utf-8")) > MAX_BYTES_CLAVE:
            raise ValueError(f"La contraseña no puede superar {MAX_BYTES_CLAVE} bytes.")
        return valor


class DemoLoginRequest(BaseModel):
    email: EmailStr


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class TokenPayload(BaseModel):
    sub: str
