"""Asignación automática y equilibrada de proyectos de estudiantes a docentes."""

from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.project import Project, ProjectStatus
from app.models.user import User, UserRole


def siguiente_docente_id(db: Session) -> int | None:
    """
    Devuelve el docente que debe recibir el próximo proyecto, o None si no hay docentes activos.

    Se elige al docente activo con menos proyectos activos asignados; el empate lo rompe el
    menor id (el «código» de docente es su id, por orden de registro). Con cargas iguales esto
    reproduce el ciclo 1.º, 2.º, …, último, 1.º, … y, si hay desbalance previo, primero
    nivela a quien tiene menos.
    """
    carga = func.count(Project.id).filter(Project.status == ProjectStatus.ACTIVE).label("carga")
    fila = (
        db.query(User.id, carga)
        .outerjoin(Project, Project.docente_id == User.id)
        .filter(User.role == UserRole.DOCENTE, User.is_active.is_(True))
        .group_by(User.id)
        .order_by(carga, User.id)
        .first()
    )
    return fila[0] if fila else None
