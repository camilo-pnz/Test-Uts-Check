"""
api/deps.py — Dependencias reutilizables de FastAPI.

Provee:
  - get_db()           → sesion de BD
  - get_current_user() → usuario autenticado via JWT
  - require_role()     → factory de autorizacion por rol
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

DbDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(oauth2_scheme)]


def get_current_user(token: TokenDep, db: DbDep) -> User:
    """Extrae y valida el JWT; retorna el usuario activo."""
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exc
    except JWTError:
        raise credentials_exc from None

    try:
        user = db.get(User, int(user_id))
    except (TypeError, ValueError):
        raise credentials_exc from None
    if user is None:
        raise credentials_exc
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo.",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]

oauth2_opcional = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def get_usuario_opcional(
    db: DbDep, token: Annotated[str | None, Depends(oauth2_opcional)] = None
) -> User | None:
    """Usuario autenticado si envía un JWT válido; None si no hay sesión o no es válida."""
    if not token:
        return None
    try:
        return get_current_user(token, db)
    except HTTPException:
        return None


UsuarioOpcional = Annotated[User | None, Depends(get_usuario_opcional)]


def require_role(*roles: UserRole) -> Any:
    """Factory: retorna una dependencia que exige que el usuario tenga uno de los roles dados."""

    def _checker(current_user: CurrentUser) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere uno de estos roles: {[r.value for r in roles]}",
            )
        return current_user

    return Depends(_checker)
