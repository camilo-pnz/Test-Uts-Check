"""
Reglas de acceso a proyectos (una sola fuente para todos los endpoints).

Tres niveles:
  - ver:          leer el proyecto, sus historias, analítica, exportaciones y similitud.
  - trabajar:     escribir en el proyecto (historias, reevaluar, criterios, valoraciones).
  - administrar:  editar los datos del proyecto o eliminarlo.

Un proyecto sin docente asignado es VISIBLE para cualquier docente (para poder tomarlo con
POST /projects/{id}/claim), pero solo su dueño o un ADMIN puede trabajar en él o administrarlo.

Si el usuario no puede ver el proyecto se responde 404, igual que si no existiera, para no
revelar qué identificadores existen. Si lo ve pero no tiene permiso para la acción: 403.
"""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.user import User, UserRole

NO_ENCONTRADO = "Proyecto no encontrado."


def puede_ver(project: Project, user: User) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    if user.role == UserRole.DOCENTE:
        return project.docente_id in (None, user.id) or project.owner_id == user.id
    return user.id in (project.owner_id, project.estudiante_id)


def puede_trabajar(project: Project, user: User) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    if user.role == UserRole.DOCENTE:
        return user.id in (project.docente_id, project.owner_id)
    return user.id in (project.owner_id, project.estudiante_id)


def puede_administrar(project: Project, user: User) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    if user.role == UserRole.DOCENTE:
        return user.id in (project.docente_id, project.owner_id)
    return project.owner_id == user.id


def proyecto_visible(db: Session, project_id: int, user: User) -> Project:
    """Proyecto que el usuario puede ver; 404 si no existe o no tiene acceso."""
    project = db.get(Project, project_id)
    if project is None or not puede_ver(project, user):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NO_ENCONTRADO)
    return project


def proyecto_para_trabajar(db: Session, project_id: int, user: User) -> Project:
    project = proyecto_visible(db, project_id, user)
    if not puede_trabajar(project, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=_motivo(project, user, "trabajar en este proyecto"),
        )
    return project


def proyecto_para_administrar(db: Session, project_id: int, user: User) -> Project:
    project = proyecto_visible(db, project_id, user)
    if not puede_administrar(project, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=_motivo(project, user, "modificar o eliminar este proyecto"),
        )
    return project


def _motivo(project: Project, user: User, accion: str) -> str:
    if user.role == UserRole.DOCENTE and project.docente_id is None:
        return f"Toma primero el proyecto (sin docente asignado) para {accion}."
    return f"No tienes permiso para {accion}."
