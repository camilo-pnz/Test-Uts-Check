"""Endpoints para métricas analíticas y panel docente (Sprint 6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.api.permisos import proyecto_visible
from app.models.project import Project
from app.models.user import User
from app.schemas.analytics import ProjectAnalyticsResponse
from app.services.analytics import get_project_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _check_project_access(project_id: int, current_user: User, db: Session) -> Project:
    return proyecto_visible(db, project_id, current_user)


@router.get(
    "/projects/{project_id}",
    response_model=ProjectAnalyticsResponse,
    summary="Obtener métricas y analítica integral de un proyecto",
)
def get_project_analytics_endpoint(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    _check_project_access(project_id, current_user, db)
    data = get_project_analytics(project_id, db)
    if not data:
        raise HTTPException(status_code=404, detail="No se pudieron generar métricas.")
    return data
