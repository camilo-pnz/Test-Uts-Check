"""Endpoints de Exportación Documental CSV / XLSX / JSON (Sprint 6)."""

from __future__ import annotations

import io

from fastapi import APIRouter, Depends
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.api.permisos import proyecto_visible
from app.models.project import Project
from app.models.user import User
from app.services.export_service import (
    export_project_to_csv,
    export_project_to_json,
    export_project_to_xlsx,
)

router = APIRouter(prefix="/exports", tags=["exports"])


def _check_export_access(project_id: int, current_user: User, db: Session) -> Project:
    return proyecto_visible(db, project_id, current_user)


@router.get("/projects/{project_id}/csv", summary="Descargar reporte en formato CSV (BOM UTF-8)")
def export_csv(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Response:
    _check_export_access(project_id, current_user, db)
    csv_content = export_project_to_csv(project_id, db)

    # Devolvemos con codificación UTF-8 y cabecera de descarga
    return Response(
        content=csv_content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="reporte_hucheck_proyecto_{project_id}.csv"',
        },
    )


@router.get(
    "/projects/{project_id}/xlsx", summary="Descargar reporte en formato Microsoft Excel (.xlsx)"
)
def export_xlsx(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    _check_export_access(project_id, current_user, db)
    xlsx_bytes = export_project_to_xlsx(project_id, db)

    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="reporte_hucheck_proyecto_{project_id}.xlsx"',
        },
    )


@router.get("/projects/{project_id}/json", summary="Descargar reporte estructurado en JSON")
def export_json(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    _check_export_access(project_id, current_user, db)
    return export_project_to_json(project_id, db)
