"""
Servicio de Analítica Académica y Métricas para el Panel Docente (Sprint 6).
Calcula distribución de bandas, promedios de dimensiones INVEST, top de errores
de los estudiantes, y concordancia entre evaluación automática y valoración experta.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.evaluation import EvaluationResult
from app.models.expert_review import ExpertReview
from app.models.project import Project
from app.models.story import UserStory
from app.nlp.similarity import compute_project_similarity_matrix


def normalize_banda_label(banda: str | None) -> str:
    """Normaliza las etiquetas de banda tolerando variaciones con o sin tilde."""
    if not banda:
        return ""
    clean = banda.strip().lower().replace("ó", "o")
    if "aprobada" in clean:
        return "Aprobada"
    if "revision" in clean:
        return "Requiere revision"
    if "rechazada" in clean:
        return "Rechazada"
    return banda


def get_project_analytics(project_id: int, db: Session) -> dict[str, Any]:
    project = db.get(Project, project_id)
    if not project:
        return {}

    stories: list[UserStory] = db.query(UserStory).filter(UserStory.project_id == project_id).all()

    total_historias = len(stories)
    if total_historias == 0:
        return {
            "project_id": project.id,
            "project_name": project.name,
            "total_historias": 0,
            "historias_evaluadas": 0,
            "historias_con_revision_docente": 0,
            "cobertura_evaluacion_pct": 0.0,
            "score_promedio_auto": 0.0,
            "score_promedio_docente": None,
            "distribucion_bandas": {
                "Aprobada": {"count": 0, "porcentaje": 0.0},
                "Requiere revisión": {"count": 0, "porcentaje": 0.0},
                "Requiere revision": {"count": 0, "porcentaje": 0.0},
                "Rechazada": {"count": 0, "porcentaje": 0.0},
            },
            "promedios_dimensiones": {
                "estructura": 0.0,
                "claridad": 0.0,
                "criterios_ac": 0.0,
                "atomicidad": 0.0,
                "estimabilidad": 0.0,
            },
            "dimension_mas_critica": "Ninguna",
            "dimension_mas_solida": "Ninguna",
            "top_hallazgos_frecuentes": [],
            "concordancia_evaluadores": None,
            "indice_redundancia": 0.0,
            "nivel_redundancia": "BAJO",
        }

    # Obtener la evaluación automática más reciente de cada historia
    latest_evals: list[EvaluationResult] = []
    # Obtener la revisión experta más reciente de cada historia
    latest_reviews: list[ExpertReview] = []

    # Mapa para correlación story_id -> (auto_eval, expert_review)
    story_map: dict[int, dict[str, Any]] = {}

    for s in stories:
        story_map[s.id] = {"story": s, "eval": None, "review": None}

        # Última evaluación automática
        last_eval = (
            db.query(EvaluationResult)
            .filter(EvaluationResult.story_id == s.id)
            .order_by(EvaluationResult.evaluated_at.desc())
            .first()
        )
        if last_eval:
            latest_evals.append(last_eval)
            story_map[s.id]["eval"] = last_eval

        # Última revisión del docente
        last_rev = (
            db.query(ExpertReview)
            .filter(ExpertReview.story_id == s.id)
            .order_by(ExpertReview.created_at.desc())
            .first()
        )
        if last_rev:
            latest_reviews.append(last_rev)
            story_map[s.id]["review"] = last_rev

    historias_evaluadas = len(latest_evals)
    historias_con_revision_docente = len(latest_reviews)
    cobertura_pct = round((historias_evaluadas / total_historias) * 100, 1)

    # 1. Distribución de bandas automáticas
    banda_counts = {"Aprobada": 0, "Requiere revision": 0, "Rechazada": 0}
    scores_auto: list[float] = []

    # Acumuladores de dimensiones
    dims = ["estructura", "claridad", "criterios_ac", "atomicidad", "estimabilidad"]
    dim_sums = {d: 0.0 for d in dims}

    # Frecuencia de hallazgos
    hallazgos_stats: dict[str, dict[str, Any]] = {}

    for ev in latest_evals:
        banda = normalize_banda_label(ev.banda)
        if banda in banda_counts:
            banda_counts[banda] += 1
        scores_auto.append(ev.score_global)

        # Dimensiones
        if ev.scores_dimensiones:
            for d in dims:
                dim_sums[d] += float(ev.scores_dimensiones.get(d, 0.0))

        # Hallazgos
        if ev.hallazgos:
            for h in ev.hallazgos:
                r_id = h.get("id_regla", "DESCONOCIDO")
                if r_id not in hallazgos_stats:
                    hallazgos_stats[r_id] = {
                        "id_regla": r_id,
                        "nombre": h.get("nombre", r_id),
                        "severidad": h.get("severidad", "MENOR"),
                        "frecuencia": 0,
                        "stories_afectadas": set(),
                        "sugerencia": h.get("sugerencia", "Revisar estándar INVEST"),
                    }
                hallazgos_stats[r_id]["frecuencia"] += 1
                hallazgos_stats[r_id]["stories_afectadas"].add(ev.story_id)

    # Score promedio auto
    score_promedio_auto = round(sum(scores_auto) / len(scores_auto), 1) if scores_auto else 0.0

    # Porcentajes de bandas
    total_evals_count = max(1, len(latest_evals))
    distribucion_bandas = {
        k: {
            "count": v,
            "porcentaje": round((v / total_evals_count) * 100, 1),
        }
        for k, v in banda_counts.items()
    }
    # Asegurar compatibilidad para frontend si busca con tilde 'Requiere revisión'
    distribucion_bandas["Requiere revisión"] = distribucion_bandas["Requiere revision"]

    # Promedios de dimensiones
    promedios_dimensiones = {}
    for d in dims:
        prom = round(dim_sums[d] / total_evals_count, 1) if latest_evals else 0.0
        promedios_dimensiones[d] = prom

    # Dimensión más débil y más fuerte
    dim_mas_critica = (
        min(promedios_dimensiones, key=promedios_dimensiones.get) if latest_evals else "Ninguna"
    )
    dim_mas_solida = (
        max(promedios_dimensiones, key=promedios_dimensiones.get) if latest_evals else "Ninguna"
    )

    # Top hallazgos ordenados por frecuencia descendente
    top_hallazgos: list[dict[str, Any]] = []
    for _r_id, stat in sorted(
        hallazgos_stats.items(), key=lambda item: item[1]["frecuencia"], reverse=True
    )[:6]:
        top_hallazgos.append(
            {
                "id_regla": stat["id_regla"],
                "nombre": stat["nombre"],
                "severidad": stat["severidad"],
                "frecuencia": stat["frecuencia"],
                "porcentaje_historias": round(
                    (len(stat["stories_afectadas"]) / total_evals_count) * 100, 1
                ),
                "sugerencia": stat["sugerencia"],
            }
        )

    # 2. Métricas de Valoración Docente
    scores_docente = [r.score_experto for r in latest_reviews]
    score_promedio_docente = (
        round(sum(scores_docente) / len(scores_docente), 1) if scores_docente else None
    )

    # Concordancia entre evaluador automático y docente
    concordancia_info = None
    comparables = [
        item
        for item in story_map.values()
        if item["eval"] is not None and item["review"] is not None
    ]

    if comparables:
        total_comp = len(comparables)
        coincidencias_banda = 0
        deltas: list[float] = []

        for item in comparables:
            ev: EvaluationResult = item["eval"]
            rev: ExpertReview = item["review"]
            if normalize_banda_label(ev.banda) == normalize_banda_label(rev.banda_experto):
                coincidencias_banda += 1
            deltas.append(rev.score_experto - ev.score_global)

        brecha_media = round(sum(deltas) / total_comp, 1)
        if brecha_media > 5.0:
            tendencia = "DOCENTE_MAS_PERMISIVO"
        elif brecha_media < -5.0:
            tendencia = "DOCENTE_MAS_ESTRICTO"
        else:
            tendencia = "CONCORDANTE"

        concordancia_info = {
            "total_comparadas": total_comp,
            "concordancia_exacta_banda_pct": round((coincidencias_banda / total_comp) * 100, 1),
            "brecha_promedio_score": brecha_media,
            "tendencia": tendencia,
        }

    # 3. Índice de redundancia (del motor del Sprint 5)
    stories_input = [{"id": s.id, "title": s.title, "text": s.text} for s in stories]
    try:
        matrix_res = compute_project_similarity_matrix(stories_input)
        indice_redundancia = matrix_res.get("indice_redundancia", 0.0)
        nivel_redundancia = matrix_res.get("nivel_redundancia", "BAJO")
    except Exception:
        indice_redundancia = 0.0
        nivel_redundancia = "BAJO"

    return {
        "project_id": project.id,
        "project_name": project.name,
        "total_historias": total_historias,
        "historias_evaluadas": historias_evaluadas,
        "historias_con_revision_docente": historias_con_revision_docente,
        "cobertura_evaluacion_pct": cobertura_pct,
        "score_promedio_auto": score_promedio_auto,
        "score_promedio_docente": score_promedio_docente,
        "distribucion_bandas": distribucion_bandas,
        "promedios_dimensiones": promedios_dimensiones,
        "dimension_mas_critica": dim_mas_critica,
        "dimension_mas_solida": dim_mas_solida,
        "top_hallazgos_frecuentes": top_hallazgos,
        "concordancia_evaluadores": concordancia_info,
        "indice_redundancia": indice_redundancia,
        "nivel_redundancia": nivel_redundancia,
    }
