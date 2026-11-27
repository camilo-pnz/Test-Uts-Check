"""
Requerimientos del proyecto (Sprint 8).

El docente registra los requerimientos funcionales y no funcionales del producto y el
estudiante los desglosa en historias de usuario (`user_stories.requirement_id`).

- Leer: cualquiera que pueda ver el proyecto (`proyecto_visible`).
- Crear, editar y eliminar: solo DOCENTE o ADMIN que pueda trabajar en el proyecto
  (`proyecto_para_trabajar`), igual que los criterios generales.
"""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.api.permisos import proyecto_para_trabajar, proyecto_visible
from app.core.sanitizer import sanitize_text
from app.models.project import Project, ProjectRequirement, RequirementType
from app.models.story import UserStory
from app.models.user import User, UserRole
from app.schemas.requirement import RequirementCreate, RequirementOut, RequirementUpdate

router = APIRouter(tags=["requerimientos"])

PREFIJOS = {RequirementType.FUNCIONAL.value: "RF", RequirementType.NO_FUNCIONAL.value: "RNF"}
SOLO_DOCENTE = "Solo el docente del proyecto puede registrar o modificar requerimientos."


def _exigir_docente(user: User) -> None:
    if user.role not in (UserRole.DOCENTE, UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=SOLO_DOCENTE)


def _conteos(db: Session, project_id: int) -> dict[int, int]:
    filas = (
        db.query(UserStory.requirement_id, func.count(UserStory.id))
        .filter(UserStory.project_id == project_id, UserStory.requirement_id.isnot(None))
        .group_by(UserStory.requirement_id)
        .all()
    )
    return dict(filas)


def _salida(req: ProjectRequirement, conteos: dict[int, int]) -> RequirementOut:
    return RequirementOut.model_validate(req).model_copy(
        update={"stories_count": conteos.get(req.id, 0)}
    )


def _siguiente_codigo(project: Project, tipo: str) -> str:
    """RF-01, RF-02… o RNF-01…: el siguiente número libre para el tipo."""
    prefijo = PREFIJOS.get(tipo, "RF")
    patron = re.compile(rf"^{prefijo}-(\d+)$", re.IGNORECASE)
    usados = [int(m.group(1)) for r in project.requirements if (m := patron.match(r.code))]
    return f"{prefijo}-{(max(usados, default=0) + 1):02d}"


def _codigo_libre(project: Project, code: str, excepto_id: int | None = None) -> None:
    for r in project.requirements:
        if r.id != excepto_id and r.code.lower() == code.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe un requerimiento con el código {code} en este proyecto.",
            )


def _requerimiento(
    db: Session, requirement_id: int, user: User, *, trabajar: bool = False
) -> tuple[ProjectRequirement, Project]:
    req = db.get(ProjectRequirement, requirement_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Requerimiento no encontrado.")
    acceso = proyecto_para_trabajar if trabajar else proyecto_visible
    try:
        project = acceso(db, req.project_id, user)
    except HTTPException as exc:
        if exc.status_code == 404:
            raise HTTPException(status_code=404, detail="Requerimiento no encontrado.") from None
        raise
    return req, project


@router.get(
    "/projects/{project_id}/requirements",
    response_model=list[RequirementOut],
    summary="Listar los requerimientos del proyecto",
)
def list_requirements(
    project_id: int, current_user: CurrentUser, db: Session = Depends(get_db)
) -> list[RequirementOut]:
    project = proyecto_visible(db, project_id, current_user)
    conteos = _conteos(db, project_id)
    return [_salida(r, conteos) for r in project.requirements]


@router.post(
    "/projects/{project_id}/requirements",
    response_model=RequirementOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un requerimiento del proyecto (docente)",
)
def create_requirement(
    project_id: int,
    body: RequirementCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> RequirementOut:
    # Primero la visibilidad (404 a quien no ve el proyecto) y después el rol (403)
    proyecto_visible(db, project_id, current_user)
    _exigir_docente(current_user)
    project = proyecto_para_trabajar(db, project_id, current_user)
    tipo = body.type.value
    code = body.code.upper() if body.code else _siguiente_codigo(project, tipo)
    _codigo_libre(project, code)
    req = ProjectRequirement(
        project_id=project.id,
        code=code,
        type=tipo,
        title=sanitize_text(body.title).strip(),
        description=sanitize_text(body.description).strip() if body.description else None,
        priority=body.priority.value,
        order=max((r.order for r in project.requirements), default=0) + 1,
        created_by_id=current_user.id,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return _salida(req, {})


@router.put(
    "/requirements/{requirement_id}",
    response_model=RequirementOut,
    summary="Editar un requerimiento (docente)",
)
def update_requirement(
    requirement_id: int,
    body: RequirementUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> RequirementOut:
    _requerimiento(db, requirement_id, current_user)
    _exigir_docente(current_user)
    req, project = _requerimiento(db, requirement_id, current_user, trabajar=True)
    if body.code is not None:
        code = body.code.upper()
        _codigo_libre(project, code, excepto_id=req.id)
        req.code = code
    if body.type is not None:
        req.type = body.type.value
    if body.title is not None:
        req.title = sanitize_text(body.title).strip()
    if "description" in body.model_fields_set:
        req.description = sanitize_text(body.description).strip() if body.description else None
    if body.priority is not None:
        req.priority = body.priority.value
    if body.order is not None:
        req.order = body.order
    db.commit()
    db.refresh(req)
    return _salida(req, _conteos(db, project.id))


@router.delete(
    "/requirements/{requirement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    summary="Eliminar un requerimiento (docente); sus historias quedan sin requerimiento",
)
def delete_requirement(
    requirement_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> None:
    _requerimiento(db, requirement_id, current_user)
    _exigir_docente(current_user)
    req, _ = _requerimiento(db, requirement_id, current_user, trabajar=True)
    # Las HU no se borran: solo se desvinculan
    db.query(UserStory).filter(UserStory.requirement_id == req.id).update(
        {UserStory.requirement_id: None}, synchronize_session=False
    )
    db.delete(req)
    db.commit()
