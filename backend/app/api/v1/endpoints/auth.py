"""Endpoints de autenticacion: register, login, demo-login, me, users."""

from __future__ import annotations

import hmac
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.core import login_guard
from app.core.config import settings
from app.core.demo import CUENTAS_DEMO
from app.core.red import ip_cliente
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import DemoLoginRequest, Token, UserCreate, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _validar_rol_de_registro(body: UserCreate) -> UserRole:
    """Rol con el que se crea la cuenta. Evita la escalada de privilegios en el registro."""
    if body.role == UserRole.ESTUDIANTE:
        return UserRole.ESTUDIANTE
    if body.role == UserRole.DOCENTE:
        codigo = settings.DOCENTE_INVITE_CODE
        enviado = body.codigo_invitacion or ""
        if codigo and hmac.compare_digest(enviado.encode("utf-8"), codigo.encode("utf-8")):
            return UserRole.DOCENTE
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Para registrarte como docente necesitas un código de invitación válido.",
        )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No es posible registrar cuentas de administrador.",
    )


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo usuario",
)
def register(body: UserCreate, db: Session = Depends(get_db)) -> Token:
    rol = _validar_rol_de_registro(body)
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo electronico.",
        )
    user = User(
        email=body.email,
        hashed_password=get_password_hash(body.password),
        full_name=body.full_name,
        role=rol,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(subject=str(user.id))
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=Token, summary="Iniciar sesion (JWT)")
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> Token:
    ip = ip_cliente(request)
    espera = login_guard.segundos_de_bloqueo(form_data.username, ip)
    if espera:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Demasiados intentos fallidos de inicio de sesión. "
                f"Inténtalo de nuevo en {max(1, espera // 60)} min."
            ),
            headers={"Retry-After": str(espera)},
        )
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        login_guard.registrar_fallo(form_data.username, ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contrasena incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo.",
        )
    login_guard.limpiar(form_data.username, ip)
    token = create_access_token(subject=str(user.id))
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.post(
    "/demo-login",
    response_model=Token,
    summary="Entrar con una cuenta demo (solo con DEMO_MODE activo)",
)
def demo_login(body: DemoLoginRequest, db: Session = Depends(get_db)) -> Token:
    """
    Cambio rápido entre las 16 cuentas demo sin exponer contraseñas en el navegador.
    Fuera del modo demo responde 404, como si el endpoint no existiera.
    """
    cuenta = CUENTAS_DEMO.get(str(body.email).lower())
    if not settings.demo_activo or cuenta is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    user = db.query(User).filter(User.email == cuenta["email"]).first()
    if user is None:
        # Cuenta demo aún no sembrada: se crea con una clave aleatoria (solo entra por aquí)
        user = User(
            email=cuenta["email"],
            full_name=cuenta["nombre"],
            hashed_password=get_password_hash(secrets.token_urlsafe(24)),
            role=cuenta["rol"],
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo.")
    token = create_access_token(subject=str(user.id))
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut, summary="Usuario autenticado actual")
def me(current_user: CurrentUser) -> User:
    return current_user


@router.get(
    "/users",
    response_model=list[UserOut],
    summary="Listar usuarios disponibles (por rol o activos)",
)
def list_users(
    current_user: CurrentUser,
    role: str | None = None,
    db: Session = Depends(get_db),
) -> list[User]:
    # `.is_(True)` genera el filtro SQL; `is True` en Python siempre daba False (lista vacía)
    query = db.query(User).filter(User.is_active.is_(True))
    if role:
        clean_role = role.strip().upper()
        if clean_role in UserRole.__members__:
            query = query.filter(User.role == UserRole[clean_role])
    return query.order_by(User.full_name.asc()).all()
