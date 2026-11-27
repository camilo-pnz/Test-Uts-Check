"""Endpoints para Auditoría y Checklist OWASP (Sprint 7)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, UsuarioOpcional, get_db
from app.core.config import settings
from app.core.input_guard import segundos_de_pausa
from app.core.red import ip_cliente
from app.models.security_block import BlockStatus, SecurityBlock
from app.models.user import User, UserRole
from app.schemas.security import (
    BlockAppealRequest,
    BlockResolveRequest,
    OWASPChecklistItem,
    SecurityAuditResponse,
    SecurityBlockOut,
    SecurityBlocksResponse,
)

router = APIRouter(prefix="/security", tags=["security"])


@router.get(
    "/audit",
    response_model=SecurityAuditResponse,
    summary="Auditoría de seguridad y cumplimiento OWASP de la plataforma",
)
def get_security_audit() -> dict:
    """
    Estado de los controles OWASP según la configuración REAL en ejecución (antes devolvía un
    100 % fijo en el código). Un control queda «PENDIENTE» si su configuración no lo cumple.
    """
    problemas = settings.problemas_de_seguridad()
    clave_debil = any("SECRET_KEY" in p for p in problemas)
    bd_debil = any("base de datos" in p for p in problemas)
    demo_en_produccion = any("DEMO_MODE" in p for p in problemas)

    def estado(cumple: bool) -> str:
        return "CUMPLIDO" if cumple else "PENDIENTE"

    checklist = [
        OWASPChecklistItem(
            codigo="A01:2021",
            nombre="Control de acceso e inyecciones",
            estado="CUMPLIDO",
            descripcion=(
                "Permisos por proyecto en un solo módulo, blindaje de entradas y ORM "
                "parametrizado."
            ),
            mecanismo_implementado=(
                "app/api/permisos.py + input_guard.py + SQLAlchemy (consultas parametrizadas)."
            ),
        ),
        OWASPChecklistItem(
            codigo="A02:2021",
            nombre="Criptografía y datos sensibles",
            estado=estado(not clave_debil and not bd_debil),
            descripcion="Contraseñas con bcrypt y JWT firmado con una clave secreta propia.",
            mecanismo_implementado=(
                "Bcrypt con salt aleatorio (máx. 72 bytes) + JWT HS256; la app no arranca en "
                "producción con claves de ejemplo."
            ),
        ),
        OWASPChecklistItem(
            codigo="A04:2021",
            nombre="Diseño seguro y limitación de tasa",
            estado=estado(settings.RATE_LIMIT_ENABLED),
            descripcion="Límites por IP, por usuario (IA) y de tamaño de las peticiones.",
            mecanismo_implementado=(
                f"RateLimitMiddleware ({settings.RATE_LIMIT_MAX_REQUESTS} req/min por IP real), "
                f"cupo de IA ({settings.ASSISTANT_MAX_REQUESTS_PER_MINUTE}/min por usuario) y "
                f"cuerpos de hasta {settings.MAX_BODY_BYTES // 1024} KB."
            ),
        ),
        OWASPChecklistItem(
            codigo="A05:2021",
            nombre="Configuración segura (cabeceras)",
            estado=estado(settings.ENABLE_SECURITY_HEADERS and not demo_en_produccion),
            descripcion="Cabeceras contra clickjacking, MIME-sniffing y ejecución de scripts.",
            mecanismo_implementado=(
                "SecurityHeadersMiddleware (X-Frame-Options, nosniff, CSP, Referrer-Policy; "
                "HSTS sobre HTTPS)."
            ),
        ),
        OWASPChecklistItem(
            codigo="A07:2021",
            nombre="Identificación y autenticación",
            estado=estado(not demo_en_produccion),
            descripcion="Tokens efímeros, roles controlados y freno a la fuerza bruta.",
            mecanismo_implementado=(
                f"JWT de {settings.ACCESS_TOKEN_EXPIRE_MINUTES} min, registro docente con "
                "código de invitación y bloqueo tras intentos fallidos de login."
            ),
        ),
        OWASPChecklistItem(
            codigo="A08:2021",
            nombre="Integridad de software y datos",
            estado="CUMPLIDO",
            descripcion="Esquemas estrictos y el estado de cada HU ligado a su evaluación.",
            mecanismo_implementado=(
                f"Pydantic v2 con límites de tamaño ({settings.MAX_INPUT_TEXT_LENGTH} caracteres "
                "por HU) y reevaluación automática al editar."
            ),
        ),
    ]
    cumplidos = sum(1 for item in checklist if item.estado == "CUMPLIDO")
    return {
        "cumplimiento_general_pct": round(100 * cumplidos / len(checklist), 1),
        "items": checklist,
        "rate_limit_activo": settings.RATE_LIMIT_ENABLED,
        "cabeceras_seguridad_activas": settings.ENABLE_SECURITY_HEADERS,
        "max_input_length": settings.MAX_INPUT_TEXT_LENGTH,
        "servidor_seguro": "FastAPI + Starlette Endurecido",
        "problemas_configuracion": problemas,
    }


# ─── Registro de entradas bloqueadas, apelaciones y revisión docente ─────────


def _exigir_docente(user: User) -> None:
    if user.role not in (UserRole.DOCENTE, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Solo docentes pueden revisar los bloqueos.")


def _a_salida(b: SecurityBlock) -> SecurityBlockOut:
    return SecurityBlockOut(
        id=b.id,
        user_id=b.user_id,
        usuario=b.user.full_name if b.user else None,
        usuario_rol=b.user.role.value if b.user else None,
        ip=b.ip,
        tipo=b.tipo,
        campo=b.campo,
        fragmento=b.fragmento,
        ruta=b.ruta,
        estado=b.estado,
        apelacion_motivo=b.apelacion_motivo,
        created_at=b.created_at,
        resuelto_at=b.resuelto_at,
        resuelto_por=b.resuelto_por.full_name if b.resuelto_por else None,
    )


@router.get(
    "/blocks",
    response_model=SecurityBlocksResponse,
    summary="Entradas bloqueadas por el blindaje (docentes)",
)
def list_blocks(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    estado: str | None = None,
    limit: int = 100,
) -> SecurityBlocksResponse:
    _exigir_docente(current_user)
    consulta = db.query(SecurityBlock)
    if estado:
        consulta = consulta.filter(SecurityBlock.estado == estado)
    bloqueos = consulta.order_by(SecurityBlock.created_at.desc()).limit(min(limit, 500)).all()

    por_tipo = dict(
        db.query(SecurityBlock.tipo, func.count(SecurityBlock.id)).group_by(SecurityBlock.tipo)
    )
    # Usuarios (o IP anónimas) con bloqueos recientes que están actualmente en pausa
    en_pausa: list[str] = []
    vistos: set[tuple[int | None, str]] = set()
    for b in bloqueos:
        clave = (b.user_id, "" if b.user_id is not None else b.ip)
        if clave in vistos:
            continue
        vistos.add(clave)
        if segundos_de_pausa(db, b.user_id, b.ip):
            en_pausa.append(b.user.full_name if b.user else f"Anónimo ({b.ip})")

    return SecurityBlocksResponse(
        total=db.query(func.count(SecurityBlock.id)).scalar() or 0,
        pendientes_de_revision=db.query(func.count(SecurityBlock.id))
        .filter(SecurityBlock.estado == BlockStatus.APELADO.value)
        .scalar()
        or 0,
        por_tipo=por_tipo,
        usuarios_en_pausa=en_pausa,
        bloqueos=[_a_salida(b) for b in bloqueos],
    )


# Un bloqueo anónimo solo lo puede reclamar la misma IP y poco después de producirse
MINUTOS_PARA_APELAR_ANONIMO = 60


def _puede_apelar(bloqueo: SecurityBlock, usuario: User | None, request: Request) -> bool:
    if bloqueo.user_id is not None:
        return usuario is not None and usuario.id == bloqueo.user_id
    creado = bloqueo.created_at
    if creado.tzinfo is None:
        creado = creado.replace(tzinfo=UTC)
    reciente = datetime.now(UTC) - creado <= timedelta(minutes=MINUTOS_PARA_APELAR_ANONIMO)
    return reciente and ip_cliente(request) == bloqueo.ip


@router.post(
    "/blocks/{block_id}/appeal",
    response_model=SecurityBlockOut,
    summary="Reclamar un bloqueo como falso positivo («Creo que es un error»)",
)
def appeal_block(
    block_id: int,
    body: BlockAppealRequest,
    request: Request,
    usuario: UsuarioOpcional,
    db: Session = Depends(get_db),
) -> SecurityBlockOut:
    bloqueo = db.get(SecurityBlock, block_id)
    if not bloqueo or not _puede_apelar(bloqueo, usuario, request):
        # Mismo 404 si no existe o no es suyo: no se revela qué bloqueos existen
        raise HTTPException(status_code=404, detail="Bloqueo no encontrado.")
    if bloqueo.estado != BlockStatus.REGISTRADO.value:
        raise HTTPException(status_code=409, detail="Este bloqueo ya fue reclamado o revisado.")
    bloqueo.estado = BlockStatus.APELADO.value
    bloqueo.apelacion_motivo = (body.motivo or "").strip()[:500] or None
    db.commit()
    db.refresh(bloqueo)
    return _a_salida(bloqueo)


@router.put(
    "/blocks/{block_id}/resolve",
    response_model=SecurityBlockOut,
    summary="Resolver un bloqueo: falso positivo o bloqueo correcto (docentes)",
)
def resolve_block(
    block_id: int,
    body: BlockResolveRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> SecurityBlockOut:
    _exigir_docente(current_user)
    bloqueo = db.get(SecurityBlock, block_id)
    if not bloqueo:
        raise HTTPException(status_code=404, detail="Bloqueo no encontrado.")
    bloqueo.estado = body.estado
    bloqueo.resuelto_por_id = current_user.id
    bloqueo.resuelto_at = datetime.now(UTC)
    db.commit()
    db.refresh(bloqueo)
    return _a_salida(bloqueo)
