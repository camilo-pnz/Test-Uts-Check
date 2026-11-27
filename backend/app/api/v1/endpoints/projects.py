"""Endpoints CRUD de proyectos."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.api.permisos import (
    proyecto_para_administrar,
    proyecto_para_trabajar,
    proyecto_visible,
)
from app.core.sanitizer import sanitize_text
from app.models.project import Project, ProjectCriterion, ProjectStatus
from app.models.user import User, UserRole
from app.schemas.project import (
    ProjectCreate,
    ProjectCriteriaUpdate,
    ProjectOut,
    ProjectOutDetail,
    ProjectUpdate,
)
from app.services.asignacion import siguiente_docente_id

router = APIRouter(prefix="/projects", tags=["projects"])


def _exigir_usuario_con_rol(db: Session, user_id: int | None, rol: UserRole, campo: str) -> None:
    """El id asignado debe ser un usuario activo con el rol esperado (None = sin asignar)."""
    if user_id is None:
        return
    usuario = db.get(User, user_id)
    if usuario is None or not usuario.is_active or usuario.role != rol:
        raise HTTPException(
            status_code=422,
            detail=f"`{campo}` debe ser un usuario {rol.value.lower()} activo.",
        )


@router.get(
    "", response_model=list[ProjectOut], summary="Listar proyectos del usuario o cohorte docente"
)
@router.get("/", response_model=list[ProjectOut], include_in_schema=False)
def list_projects(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> list[Project]:
    if current_user.role == UserRole.ADMIN:
        return (
            db.query(Project)
            .filter(Project.status == ProjectStatus.ACTIVE)
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
    elif current_user.role == UserRole.DOCENTE:
        # Solo proyectos asignados a este docente, creados por él, O sin docente asignado aún
        # Excluye estrictamente los que ya tienen asignado a OTRO docente
        return (
            db.query(Project)
            .filter(
                Project.status == ProjectStatus.ACTIVE,
                or_(
                    Project.docente_id == current_user.id,
                    Project.owner_id == current_user.id,
                    Project.docente_id.is_(None),
                ),
            )
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
    # Estudiante: proyectos creados por él o asignados a él
    return (
        db.query(Project)
        .filter(
            Project.status == ProjectStatus.ACTIVE,
            or_(
                Project.owner_id == current_user.id,
                Project.estudiante_id == current_user.id,
            ),
        )
        .order_by(Project.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post(
    "", response_model=ProjectOut, status_code=status.HTTP_201_CREATED, summary="Crear proyecto"
)
@router.post(
    "/", response_model=ProjectOut, status_code=status.HTTP_201_CREATED, include_in_schema=False
)
def create_project(
    body: ProjectCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Project:
    docente_id = body.docente_id
    estudiante_id = body.estudiante_id

    # Si el creador es docente y no asignó otro evaluador, él es el docente evaluador
    if current_user.role in (UserRole.DOCENTE, UserRole.ADMIN):
        if not docente_id:
            docente_id = current_user.id
        _exigir_usuario_con_rol(db, docente_id, UserRole.DOCENTE, "docente_id")
        _exigir_usuario_con_rol(db, estudiante_id, UserRole.ESTUDIANTE, "estudiante_id")
    # Estudiante: él es el responsable y el docente se asigna automáticamente (rotación
    # equilibrada); los ids que envíe en el cuerpo se ignoran.
    elif current_user.role == UserRole.ESTUDIANTE:
        estudiante_id = current_user.id
        docente_id = siguiente_docente_id(db)

    project = Project(
        name=sanitize_text(body.name),
        description=sanitize_text(body.description) if body.description else None,
        owner_id=current_user.id,
        docente_id=docente_id,
        estudiante_id=estudiante_id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOutDetail, summary="Detalle de proyecto")
def get_project(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Project:
    return proyecto_visible(db, project_id, current_user)


@router.post(
    "/{project_id}/claim",
    response_model=ProjectOut,
    summary="Tomar un proyecto sin docente asignado (docente)",
)
def claim_project(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Project:
    if current_user.role != UserRole.DOCENTE:
        raise HTTPException(status_code=403, detail="Solo un docente puede tomar un proyecto.")
    project = proyecto_visible(db, project_id, current_user)
    if project.docente_id is not None and project.docente_id != current_user.id:
        raise HTTPException(status_code=409, detail="El proyecto ya tiene docente asignado.")
    project.docente_id = current_user.id
    db.commit()
    db.refresh(project)
    return project


@router.put("/{project_id}", response_model=ProjectOut, summary="Actualizar proyecto")
def update_project(
    project_id: int,
    body: ProjectUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Project:
    project = proyecto_para_administrar(db, project_id, current_user)
    update_data = body.model_dump(exclude_unset=True)
    if {"docente_id", "estudiante_id"} & update_data.keys():
        # La asignación (y la rotación equilibrada de docentes) no la cambia un estudiante
        if current_user.role not in (UserRole.DOCENTE, UserRole.ADMIN):
            raise HTTPException(
                status_code=403,
                detail="Solo un docente o administrador puede cambiar la asignación del proyecto.",
            )
        if "docente_id" in update_data:
            _exigir_usuario_con_rol(db, update_data["docente_id"], UserRole.DOCENTE, "docente_id")
        if "estudiante_id" in update_data:
            _exigir_usuario_con_rol(
                db, update_data["estudiante_id"], UserRole.ESTUDIANTE, "estudiante_id"
            )
    for field, value in update_data.items():
        if field in ("name", "description") and isinstance(value, str):
            value = sanitize_text(value)
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.put(
    "/{project_id}/criteria",
    response_model=ProjectOut,
    summary="Definir criterios de aceptación generales del proyecto (docente)",
)
def set_project_criteria(
    project_id: int,
    body: ProjectCriteriaUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Project:
    if current_user.role not in (UserRole.DOCENTE, UserRole.ADMIN):
        raise HTTPException(
            status_code=403,
            detail="Solo el docente del proyecto puede definir sus criterios generales.",
        )
    project = proyecto_para_trabajar(db, project_id, current_user)
    project.general_criteria.clear()
    db.flush()
    limpios = [sanitize_text(c).strip() for c in body.criteria if c and c.strip()]
    for i, desc in enumerate(limpios, start=1):
        project.general_criteria.append(
            ProjectCriterion(description=desc, order=i, created_by_id=current_user.id)
        )
    db.commit()
    db.refresh(project)
    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    summary="Eliminar proyecto",
)
def delete_project(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> None:
    project = proyecto_para_administrar(db, project_id, current_user)
    db.delete(project)
    db.commit()
