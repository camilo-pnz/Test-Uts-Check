"""
Servicio de Exportación Documental (Sprint 6).
Genera reportes de evaluación y backlog de proyectos en:
- CSV (con BOM UTF-8 para apertura directa en Microsoft Excel)
- XLSX (Libro de cálculo estilizado con formato condicional y resumen ejecutivo)
- JSON (Estructura de datos completa)
"""

from __future__ import annotations

import csv
import io
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from app.models.evaluation import EvaluationResult
from app.models.expert_review import ExpertReview
from app.models.project import Project
from app.models.story import UserStory
from app.services.analytics import get_project_analytics

_INICIO_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def celda_segura(valor: Any) -> Any:
    """
    Neutraliza la inyección de fórmulas (CSV/Excel injection, OWASP): un texto que empieza
    por = + - @ se exporta con un apóstrofo delante para que Excel lo trate como texto.
    """
    if isinstance(valor, str) and valor.startswith(_INICIO_FORMULA):
        return "'" + valor
    return valor


def _rol_visible(user: Any) -> str:
    """Etiqueta legible del rol de un usuario para los reportes."""
    if user is None:
        return "—"
    valor = user.role.value if hasattr(user.role, "value") else str(user.role)
    return "Docente" if valor in ("DOCENTE", "ADMIN") else "Estudiante"


def _editor_visible(story: Any) -> str:
    editor = story.last_editor
    if editor is None:
        return "—"
    return f"{editor.full_name} ({_rol_visible(editor)})"


def _criterios_equipo(story: Any) -> list[Any]:
    return [ac for ac in story.acceptance_criteria if not ac.by_teacher]


def _criterios_docente(story: Any) -> list[Any]:
    return [ac for ac in story.acceptance_criteria if ac.by_teacher]


def _requerimiento_visible(story: Any) -> str:
    """«RF-01 · Título» del requerimiento que desglosa la HU, o vacío si no tiene."""
    req = getattr(story, "requirement", None)
    return f"{req.code} · {req.title}" if req else ""


def export_project_to_csv(project_id: int, db: Session) -> str:
    """
    Genera el contenido CSV con BOM UTF-8 para compatibilidad universal con Excel.
    """
    project = db.get(Project, project_id)
    if not project:
        return ""

    stories = (
        db.query(UserStory)
        .filter(UserStory.project_id == project_id)
        .order_by(UserStory.id.asc())
        .all()
    )

    output = io.StringIO()
    # Escribir BOM UTF-8
    output.write("\ufeff")

    writer = csv.writer(output, delimiter=",", quoting=csv.QUOTE_MINIMAL)

    # Encabezados
    headers = [
        "ID",
        "Título",
        "Texto de Historia de Usuario",
        "Versión",
        "Estado",
        "Autor",
        "Score Automático",
        "Banda Automática",
        "Estructura",
        "Claridad",
        "Criterios BDD",
        "Atomicidad",
        "Estimabilidad",
        "Criterios Equipo (Cant)",
        "Hallazgos Detectados",
        "Score Docente",
        "Banda Docente",
        "Retroalimentación Docente",
        "Docente Evaluador",
        "Fecha Última Evaluación",
        "Rol Autor",
        "Última Edición Por",
        "Criterios Docente (Cant)",
        "Requerimiento",
    ]
    writer.writerow(headers)

    for s in stories:
        # Última evaluación automática
        last_eval = (
            db.query(EvaluationResult)
            .filter(EvaluationResult.story_id == s.id)
            .order_by(EvaluationResult.evaluated_at.desc())
            .first()
        )

        # Última revisión del docente
        last_rev = (
            db.query(ExpertReview)
            .filter(ExpertReview.story_id == s.id)
            .order_by(ExpertReview.created_at.desc())
            .first()
        )

        author_name = s.author.full_name if s.author else f"Usuario #{s.author_id}"
        evaluator_name = last_rev.evaluator.full_name if last_rev and last_rev.evaluator else ""

        dims = last_eval.scores_dimensiones if last_eval and last_eval.scores_dimensiones else {}
        hallazgos_str = (
            " | ".join(
                [f"{h.get('id_regla')}: {h.get('mensaje')}" for h in (last_eval.hallazgos or [])]
            )
            if last_eval and last_eval.hallazgos
            else "Sin hallazgos"
        )

        row = [
            s.id,
            s.title,
            s.text,
            f"v{s.version}",
            s.status.value if hasattr(s.status, "value") else str(s.status),
            author_name,
            f"{last_eval.score_global:.1f}" if last_eval else "N/A",
            last_eval.banda if last_eval else "Sin evaluar",
            f"{dims.get('estructura', 0.0):.1f}" if last_eval else "N/A",
            f"{dims.get('claridad', 0.0):.1f}" if last_eval else "N/A",
            f"{dims.get('criterios_ac', 0.0):.1f}" if last_eval else "N/A",
            f"{dims.get('atomicidad', 0.0):.1f}" if last_eval else "N/A",
            f"{dims.get('estimabilidad', 0.0):.1f}" if last_eval else "N/A",
            len(_criterios_equipo(s)),
            hallazgos_str,
            f"{last_rev.score_experto:.1f}" if last_rev else "N/A",
            last_rev.banda_experto if last_rev else "Pendiente",
            last_rev.comentarios if last_rev and last_rev.comentarios else "",
            evaluator_name,
            last_eval.evaluated_at.strftime("%Y-%m-%d %H:%M") if last_eval else "N/A",
            _rol_visible(s.author),
            _editor_visible(s),
            len(_criterios_docente(s)),
            _requerimiento_visible(s),
        ]
        writer.writerow([celda_segura(v) for v in row])

    return output.getvalue()


def export_project_to_xlsx(project_id: int, db: Session) -> bytes:
    """
    Genera un libro XLSX con estilos visuales profesionales:
    Pestaña 1: Backlog y Calidad con bandas de colores
    Pestaña 2: Resumen Académico del Docente con KPIs
    """
    project = db.get(Project, project_id)
    if not project:
        wb = openpyxl.Workbook()
        stream = io.BytesIO()
        wb.save(stream)
        return stream.getvalue()

    wb = openpyxl.Workbook()
    # ── Pestaña 1: Backlog y Calidad ──
    ws_backlog = wb.active
    ws_backlog.title = "Backlog y Calidad"

    # Estilos
    navy_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    Font(name="Calibri", size=11, bold=True)
    normal_font = Font(name="Calibri", size=10)
    center_align = Alignment(horizontal="center", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center")
    thin_border = Border(
        left=Side(style="thin", color="E2E8F0"),
        right=Side(style="thin", color="E2E8F0"),
        top=Side(style="thin", color="E2E8F0"),
        bottom=Side(style="thin", color="E2E8F0"),
    )

    # Relleno de bandas
    green_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    amber_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    rose_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")

    headers = [
        "ID",
        "Título de Historia",
        "Texto de la Historia",
        "Versión",
        "Estado",
        "Autor",
        "Score Auto",
        "Banda Auto",
        "Estructura",
        "Claridad",
        "Criterios",
        "Atomicidad",
        "Estimabilidad",
        "N° Criterios Equipo",
        "Score Docente",
        "Banda Docente",
        "Retroalimentación Docente",
        "Docente Evaluador",
        "Fecha Evaluación",
        "Rol Autor",
        "Última Edición Por",
        "N° Criterios Docente",
        "Requerimiento",
    ]

    ws_backlog.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws_backlog.cell(row=1, column=col_idx)
        cell.fill = navy_fill
        cell.font = header_font
        cell.alignment = center_align

    stories = (
        db.query(UserStory)
        .filter(UserStory.project_id == project_id)
        .order_by(UserStory.id.asc())
        .all()
    )

    row_idx = 2
    for s in stories:
        last_eval = (
            db.query(EvaluationResult)
            .filter(EvaluationResult.story_id == s.id)
            .order_by(EvaluationResult.evaluated_at.desc())
            .first()
        )
        last_rev = (
            db.query(ExpertReview)
            .filter(ExpertReview.story_id == s.id)
            .order_by(ExpertReview.created_at.desc())
            .first()
        )

        author_name = s.author.full_name if s.author else f"Usuario #{s.author_id}"
        evaluator_name = last_rev.evaluator.full_name if last_rev and last_rev.evaluator else ""
        dims = last_eval.scores_dimensiones if last_eval and last_eval.scores_dimensiones else {}

        row_data = [
            s.id,
            s.title,
            s.text,
            f"v{s.version}",
            s.status.value if hasattr(s.status, "value") else str(s.status),
            author_name,
            round(last_eval.score_global, 1) if last_eval else "N/A",
            last_eval.banda if last_eval else "Sin evaluar",
            round(dims.get("estructura", 0.0), 1) if last_eval else "N/A",
            round(dims.get("claridad", 0.0), 1) if last_eval else "N/A",
            round(dims.get("criterios_ac", 0.0), 1) if last_eval else "N/A",
            round(dims.get("atomicidad", 0.0), 1) if last_eval else "N/A",
            round(dims.get("estimabilidad", 0.0), 1) if last_eval else "N/A",
            len(_criterios_equipo(s)),
            round(last_rev.score_experto, 1) if last_rev else "N/A",
            last_rev.banda_experto if last_rev else "Pendiente",
            last_rev.comentarios or "" if last_rev else "",
            evaluator_name,
            last_eval.evaluated_at.strftime("%Y-%m-%d %H:%M") if last_eval else "N/A",
            _rol_visible(s.author),
            _editor_visible(s),
            len(_criterios_docente(s)),
            _requerimiento_visible(s),
        ]
        row_data = [celda_segura(v) for v in row_data]
        ws_backlog.append(row_data)

        # Formato de celda y banda
        for col_idx in range(1, len(row_data) + 1):
            cell = ws_backlog.cell(row=row_idx, column=col_idx)
            cell.font = normal_font
            cell.border = thin_border
            if col_idx in (1, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 19):
                cell.alignment = center_align
            else:
                cell.alignment = left_align

        # Color de celda para Banda Auto (columna 8)
        banda_cell = ws_backlog.cell(row=row_idx, column=8)
        if last_eval:
            b_norm = (last_eval.banda or "").strip().lower().replace("ó", "o")
            if "aprobada" in b_norm:
                banda_cell.fill = green_fill
            elif "revision" in b_norm:
                banda_cell.fill = amber_fill
            elif "rechazada" in b_norm:
                banda_cell.fill = rose_fill

        # Color de celda para Banda Docente (columna 16)
        if last_rev:
            banda_doc_cell = ws_backlog.cell(row=row_idx, column=16)
            b_doc_norm = (last_rev.banda_experto or "").strip().lower().replace("ó", "o")
            if "aprobada" in b_doc_norm:
                banda_doc_cell.fill = green_fill
            elif "revision" in b_doc_norm:
                banda_doc_cell.fill = amber_fill
            elif "rechazada" in b_doc_norm:
                banda_doc_cell.fill = rose_fill

        row_idx += 1

    # Ajuste automático del ancho de columnas
    for col in ws_backlog.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        # Límites razonables
        ws_backlog.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 45)

    # ── Pestaña 2: Resumen Académico del Docente ──
    ws_resumen = wb.create_sheet(title="Resumen Académico")
    analytics = get_project_analytics(project_id, db)

    ws_resumen.append(["HU-CHECK UTS — REPORTE ACADÉMICO DE EVALUACIÓN"])
    ws_resumen.cell(row=1, column=1).font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
    ws_resumen.append(
        [
            f"Proyecto: {project.name}",
            f"ID: {project.id}",
            f"Docente / Administrador: {project.owner.full_name}",
        ]
    )
    ws_resumen.append([])

    # Sección KPIs
    ws_resumen.append(["MÉTRICAS GLOBALES DEL PROYECTO", "VALOR"])
    ws_resumen.cell(row=4, column=1).fill = navy_fill
    ws_resumen.cell(row=4, column=1).font = header_font
    ws_resumen.cell(row=4, column=2).fill = navy_fill
    ws_resumen.cell(row=4, column=2).font = header_font

    kpis = [
        ("Total de Historias de Usuario", analytics.get("total_historias", 0)),
        ("Historias Evaluadas por el Sistema", analytics.get("historias_evaluadas", 0)),
        ("Historias con Valoración Docente", analytics.get("historias_con_revision_docente", 0)),
        ("Cobertura de Evaluación (%)", f"{analytics.get('cobertura_evaluacion_pct', 0)}%"),
        ("Score Promedio Automático", f"{analytics.get('score_promedio_auto', 0)} / 100"),
        (
            "Score Promedio Docente",
            f"{analytics.get('score_promedio_docente', 'N/A')} / 100"
            if analytics.get("score_promedio_docente") is not None
            else "N/A",
        ),
        (
            "Índice de Redundancia del Backlog",
            f"{analytics.get('indice_redundancia', 0)}% ({analytics.get('nivel_redundancia', 'BAJO')})",
        ),
    ]
    for label, val in kpis:
        ws_resumen.append([label, val])

    ws_resumen.append([])
    ws_resumen.append(["DISTRIBUCIÓN DE BANDAS DE CALIDAD", "CANTIDAD", "PORCENTAJE"])
    curr_row = ws_resumen.max_row
    for c in range(1, 4):
        cell = ws_resumen.cell(row=curr_row, column=c)
        cell.fill = navy_fill
        cell.font = header_font

    dist = analytics.get("distribucion_bandas", {})
    for b_name, b_val in dist.items():
        ws_resumen.append([b_name, b_val.get("count", 0), f"{b_val.get('porcentaje', 0)}%"])

    ws_resumen.append([])
    ws_resumen.append(["PROMEDIOS POR DIMENSIÓN INVEST", "PROMEDIO (0-100)", "ESTADO"])
    curr_row = ws_resumen.max_row
    for c in range(1, 4):
        cell = ws_resumen.cell(row=curr_row, column=c)
        cell.fill = navy_fill
        cell.font = header_font

    dim_map = {
        "estructura": "Estructura Canónica (30%)",
        "claridad": "Claridad y Precisión (25%)",
        "criterios_ac": "Criterios de Aceptación (10%)",
        "atomicidad": "Atomicidad (20%)",
        "estimabilidad": "Estimabilidad (15%)",
    }
    prom_dims = analytics.get("promedios_dimensiones", {})
    for k, label in dim_map.items():
        val = prom_dims.get(k, 0.0)
        estado = (
            "Óptimo (≥ 80)" if val >= 80 else ("Regular (60-79)" if val >= 60 else "Crítico (< 60)")
        )
        ws_resumen.append([label, f"{val:.1f}", estado])

    ws_resumen.append([])
    ws_resumen.append(
        [
            "TOP DE FALLAS Y HALLAZGOS RECURRENTES",
            "SEVERIDAD",
            "FRECUENCIA",
            "% HISTORIAS AFECTADAS",
            "SUGERENCIA DOCENTE",
        ]
    )
    curr_row = ws_resumen.max_row
    for c in range(1, 6):
        cell = ws_resumen.cell(row=curr_row, column=c)
        cell.fill = navy_fill
        cell.font = header_font

    top_hallazgos = analytics.get("top_hallazgos_frecuentes", [])
    for th in top_hallazgos:
        ws_resumen.append(
            [
                f"{th.get('id_regla')}: {th.get('nombre')}",
                th.get("severidad"),
                th.get("frecuencia"),
                f"{th.get('porcentaje_historias')}%",
                th.get("sugerencia"),
            ]
        )

    # Ajuste de columnas en hoja resumen
    for col in ws_resumen.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws_resumen.column_dimensions[col_letter].width = min(max(max_len + 3, 14), 50)

    stream = io.BytesIO()
    wb.save(stream)
    return stream.getvalue()


def export_project_to_json(project_id: int, db: Session) -> dict[str, Any]:
    """
    Genera el paquete completo estructurado del proyecto en formato JSON.
    """
    project = db.get(Project, project_id)
    if not project:
        return {}

    analytics = get_project_analytics(project_id, db)
    stories = (
        db.query(UserStory)
        .filter(UserStory.project_id == project_id)
        .order_by(UserStory.id.asc())
        .all()
    )

    stories_data = []
    for s in stories:
        last_eval = (
            db.query(EvaluationResult)
            .filter(EvaluationResult.story_id == s.id)
            .order_by(EvaluationResult.evaluated_at.desc())
            .first()
        )
        last_rev = (
            db.query(ExpertReview)
            .filter(ExpertReview.story_id == s.id)
            .order_by(ExpertReview.created_at.desc())
            .first()
        )

        stories_data.append(
            {
                "id": s.id,
                "title": s.title,
                "text": s.text,
                "version": s.version,
                "status": s.status.value if hasattr(s.status, "value") else str(s.status),
                "author": s.author.full_name if s.author else None,
                "author_role": _rol_visible(s.author),
                "last_editor": s.last_editor.full_name if s.last_editor else None,
                "last_editor_role": _rol_visible(s.last_editor) if s.last_editor else None,
                "created_at": s.created_at.isoformat(),
                "requirement": {"id": s.requirement.id, "code": s.requirement.code}
                if s.requirement
                else None,
                "acceptance_criteria": [
                    {
                        "id": ac.id,
                        "description": ac.description,
                        "order": ac.order,
                        "by_teacher": ac.by_teacher,
                    }
                    for ac in s.acceptance_criteria
                ],
                "evaluation_auto": {
                    "score_global": last_eval.score_global,
                    "banda": last_eval.banda,
                    "scores_dimensiones": last_eval.scores_dimensiones,
                    "hallazgos": last_eval.hallazgos,
                    "rubrica_version": last_eval.rubrica_version,
                    "evaluated_at": last_eval.evaluated_at.isoformat(),
                }
                if last_eval
                else None,
                "expert_review": {
                    "id": last_rev.id,
                    "score_experto": last_rev.score_experto,
                    "banda_experto": last_rev.banda_experto,
                    "comentarios": last_rev.comentarios,
                    "evaluator": last_rev.evaluator.full_name if last_rev.evaluator else None,
                    "created_at": last_rev.created_at.isoformat(),
                }
                if last_rev
                else None,
            }
        )

    return {
        "metadata": {
            "herramienta": "HU-CHECK UTS",
            "version": "0.8.0",
            "sprint": 8,
            "tipo_reporte": "Exportación Integral de Proyecto y Backlog",
        },
        "project": {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "owner": project.owner.full_name if project.owner else None,
            "general_criteria": [
                {"order": c.order, "description": c.description} for c in project.general_criteria
            ],
            "requirements": [
                {
                    "code": r.code,
                    "type": r.type,
                    "title": r.title,
                    "description": r.description,
                    "priority": r.priority,
                    "stories": sum(1 for st in project.stories if st.requirement_id == r.id),
                }
                for r in project.requirements
            ],
            "created_at": project.created_at.isoformat(),
        },
        "analytics": analytics,
        "stories": stories_data,
    }
