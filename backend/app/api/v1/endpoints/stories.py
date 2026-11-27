"""Endpoints CRUD de historias de usuario + evaluacion integrada."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.api.permisos import proyecto_para_trabajar, proyecto_visible
from app.core.sanitizer import sanitize_text
from app.models.evaluation import EvaluationResult
from app.models.project import Project, ProjectRequirement
from app.models.story import AcceptanceCriteria, StoryStatus, UserStory
from app.models.user import User, UserRole
from app.nlp.evaluator import build_explicacion, evaluate
from app.schemas.evaluation import HUEvaluationResponse
from app.schemas.story import (
    StoryComparisonOut,
    StoryCreate,
    StoryOut,
    StoryOutWithEvaluation,
    StoryUpdate,
    TeacherCriteriaUpdate,
)

router = APIRouter(tags=["stories"])


def _historia(
    db: Session, story_id: int, user: User, *, trabajar: bool = False
) -> tuple[UserStory, Project]:
    """HU y su proyecto si el usuario puede verla (o trabajar en ella); 404 si no."""
    story = db.get(UserStory, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Historia no encontrada.")
    acceso = proyecto_para_trabajar if trabajar else proyecto_visible
    try:
        project = acceso(db, story.project_id, user)
    except HTTPException as exc:
        if exc.status_code == 404:
            raise HTTPException(status_code=404, detail="Historia no encontrada.") from None
        raise
    return story, project


def _requerimiento_del_proyecto(db: Session, requirement_id: int | None, project_id: int) -> None:
    """El requerimiento enlazado debe existir y pertenecer al mismo proyecto que la HU."""
    if requirement_id is None:
        return
    req = db.get(ProjectRequirement, requirement_id)
    if req is None or req.project_id != project_id:
        raise HTTPException(
            status_code=422,
            detail="`requirement_id` debe ser un requerimiento de este mismo proyecto.",
        )


_ESTADO_POR_BANDA = {
    "Aprobada": StoryStatus.APPROVED,
    "Rechazada": StoryStatus.REJECTED,
}


def _evaluar_y_registrar(
    story: UserStory, criterios: list[str], evaluator_id: int | None, db: Session
) -> dict:
    """
    Evalúa el texto actual de la HU, guarda el resultado y actualiza el estado según la banda.
    Lo usan crear, editar y reevaluar, para que el estado nunca quede desfasado del texto.
    """
    try:
        resultado = evaluate(story.text, criterios=criterios)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    db.add(
        EvaluationResult(
            story_id=story.id,
            evaluator_id=evaluator_id,
            score_global=resultado["score_global"],
            banda=resultado["banda"],
            scores_dimensiones=resultado["scores_dimensiones"],
            hallazgos=resultado["hallazgos"],
            rubrica_version=resultado["rubrica_version"],
        )
    )
    story.status = _ESTADO_POR_BANDA.get(resultado["banda"], StoryStatus.EVALUATED)
    return resultado


def _respuesta_evaluacion(resultado: dict) -> HUEvaluationResponse:
    return HUEvaluationResponse(
        score_global=resultado["score_global"],
        banda=resultado["banda"],
        icono_banda=resultado["icono_banda"],
        scores_dimensiones=resultado["scores_dimensiones"],
        hallazgos=resultado["hallazgos"],
        n_hallazgos_por_severidad=resultado["n_hallazgos_por_severidad"],
        texto_original=resultado["texto_original"],
        rubrica_version=resultado["rubrica_version"],
        catalogo_version=resultado["catalogo_version"],
        explicacion=resultado["explicacion"],
        analisis_criterios=resultado.get("analisis_criterios"),
        sugerencias_plantilla=resultado.get("sugerencias_plantilla"),
    )


@router.get(
    "/projects/{project_id}/stories",
    response_model=list[StoryOut],
    summary="Listar HUs del proyecto",
)
def list_stories(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
) -> list[UserStory]:
    proyecto_visible(db, project_id, current_user)
    return (
        db.query(UserStory)
        .filter(UserStory.project_id == project_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post(
    "/projects/{project_id}/stories",
    response_model=StoryOutWithEvaluation,
    status_code=status.HTTP_201_CREATED,
    summary="Crear HU y evaluarla",
)
def create_story(
    project_id: int,
    body: StoryCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    proyecto_para_trabajar(db, project_id, current_user)
    _requerimiento_del_proyecto(db, body.requirement_id, project_id)

    clean_title = sanitize_text(body.title)
    clean_text = sanitize_text(body.text)

    story = UserStory(
        title=clean_title,
        text=clean_text,
        project_id=project_id,
        author_id=current_user.id,
        last_editor_id=current_user.id,
        requirement_id=body.requirement_id,
        status=StoryStatus.SUBMITTED,
    )
    db.add(story)
    db.flush()  # obtener story.id antes del commit

    criterios_desc = []
    for i, ac in enumerate(body.acceptance_criteria, start=1):
        clean_desc = sanitize_text(ac.description)
        db.add(
            AcceptanceCriteria(
                story_id=story.id,
                description=clean_desc,
                order=ac.order or i,
            )
        )
        criterios_desc.append(clean_desc)

    # Evaluación automática al crear (el evaluador es el motor: evaluator_id=None)
    eval_result = _evaluar_y_registrar(story, criterios_desc, None, db)

    db.commit()
    db.refresh(story)

    return {
        **StoryOut.model_validate(story).model_dump(),
        "last_evaluation": _respuesta_evaluacion(eval_result),
    }


@router.get(
    "/stories/{story_id}",
    response_model=StoryOutWithEvaluation,
    summary="Detalle de HU con ultima evaluacion",
)
def get_story(
    story_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    story, _ = _historia(db, story_id, current_user)

    last_ev = (
        db.query(EvaluationResult)
        .filter(EvaluationResult.story_id == story_id)
        .order_by(EvaluationResult.evaluated_at.desc())
        .first()
    )
    last_eval_out = None
    if last_ev:
        safe_hallazgos = []
        for h in last_ev.hallazgos or []:
            item = dict(h)
            if "dimension" not in item:
                item["dimension"] = "claridad"
            safe_hallazgos.append(item)

        last_eval_out = HUEvaluationResponse(
            score_global=last_ev.score_global,
            banda=last_ev.banda,
            icono_banda="✅"
            if last_ev.banda == "Aprobada"
            else ("🔶" if last_ev.banda == "Requiere revision" else "❌"),
            scores_dimensiones=last_ev.scores_dimensiones,
            hallazgos=safe_hallazgos,
            n_hallazgos_por_severidad=_count_severidades(safe_hallazgos),
            texto_original=story.text,
            rubrica_version=last_ev.rubrica_version,
            explicacion=build_explicacion(last_ev.scores_dimensiones, safe_hallazgos),
        )
    return {
        **StoryOut.model_validate(story).model_dump(),
        "last_evaluation": last_eval_out,
    }


@router.put("/stories/{story_id}", response_model=StoryOut, summary="Actualizar HU")
def update_story(
    story_id: int,
    body: StoryUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> UserStory:
    story, _ = _historia(db, story_id, current_user, trabajar=True)

    texto_anterior = story.text
    if "requirement_id" in body.model_fields_set:
        _requerimiento_del_proyecto(db, body.requirement_id, story.project_id)
        story.requirement_id = body.requirement_id
    if body.title is not None:
        story.title = sanitize_text(body.title)
    if body.text is not None:
        story.text = sanitize_text(body.text)
    story.last_editor_id = current_user.id

    # Criterios del equipo vigentes tras la edición (los del docente no los evalúa el motor)
    criterios_equipo = [a.description for a in story.acceptance_criteria if not a.by_teacher]
    if body.acceptance_criteria is not None:
        # Los criterios definidos por el docente se conservan; solo se reemplazan los demás
        for ac in [a for a in story.acceptance_criteria if not a.by_teacher]:
            db.delete(ac)
        criterios_equipo = []
        for i, ac in enumerate(body.acceptance_criteria, start=1):
            descripcion = sanitize_text(ac.description)
            db.add(
                AcceptanceCriteria(story_id=story.id, description=descripcion, order=ac.order or i)
            )
            criterios_equipo.append(descripcion)

    # Si cambió el contenido evaluable, la evaluación y el estado anteriores dejan de valer
    texto_cambio = story.text != texto_anterior
    if texto_cambio:
        story.version += 1
    if texto_cambio or body.acceptance_criteria is not None:
        _evaluar_y_registrar(story, criterios_equipo, current_user.id, db)

    db.commit()
    db.refresh(story)
    return story


@router.put(
    "/stories/{story_id}/teacher-criteria",
    response_model=StoryOut,
    summary="Asignar criterios de aceptación específicos a una HU (docente)",
)
def set_teacher_criteria(
    story_id: int,
    body: TeacherCriteriaUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> UserStory:
    if current_user.role not in (UserRole.DOCENTE, UserRole.ADMIN):
        raise HTTPException(
            status_code=403, detail="Solo un docente puede asignar criterios específicos."
        )
    story, _ = _historia(db, story_id, current_user, trabajar=True)

    for ac in [a for a in story.acceptance_criteria if a.by_teacher]:
        db.delete(ac)
    db.flush()
    base = max((a.order for a in story.acceptance_criteria if not a.by_teacher), default=0)
    limpios = [sanitize_text(c).strip() for c in body.criteria if c and c.strip()]
    for i, desc in enumerate(limpios, start=1):
        db.add(
            AcceptanceCriteria(
                story_id=story.id,
                description=desc,
                order=base + i,
                by_teacher=True,
            )
        )
    story.last_editor_id = current_user.id
    db.commit()
    db.refresh(story)
    return story


@router.delete(
    "/stories/{story_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    summary="Eliminar historia de usuario",
)
def delete_story(
    story_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> None:
    story, project = _historia(db, story_id, current_user, trabajar=True)

    # Un estudiante del proyecto solo borra sus propias HU o las de su proyecto
    es_estudiante = current_user.role == UserRole.ESTUDIANTE
    if es_estudiante and current_user.id not in (story.author_id, project.owner_id):
        raise HTTPException(status_code=403, detail="Sin permisos para eliminar esta historia.")

    db.delete(story)
    db.commit()


@router.post(
    "/stories/{story_id}/evaluate",
    response_model=HUEvaluationResponse,
    summary="Re-evaluar una HU existente",
)
def re_evaluate_story(
    story_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> HUEvaluationResponse:
    story, _ = _historia(db, story_id, current_user, trabajar=True)

    # El motor evalúa solo los criterios redactados por el equipo, no los impuestos por el docente
    criterios_desc = [ac.description for ac in story.acceptance_criteria if not ac.by_teacher]
    eval_result = _evaluar_y_registrar(story, criterios_desc, current_user.id, db)
    db.commit()
    return _respuesta_evaluacion(eval_result)


@router.get("/stories/{story_id}/history", summary="Historial de evaluaciones de una HU")
def get_story_history(
    story_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> list[dict]:
    story, _ = _historia(db, story_id, current_user)

    history = (
        db.query(EvaluationResult)
        .filter(EvaluationResult.story_id == story_id)
        .order_by(EvaluationResult.evaluated_at.desc())
        .all()
    )
    return [
        {
            "id": ev.id,
            "score_global": ev.score_global,
            "banda": ev.banda,
            "icono_banda": "✅"
            if ev.banda == "Aprobada"
            else ("🔶" if ev.banda == "Requiere revision" else "❌"),
            "scores_dimensiones": ev.scores_dimensiones,
            "hallazgos": ev.hallazgos,
            "n_hallazgos_por_severidad": _count_severidades(ev.hallazgos or []),
            "rubrica_version": ev.rubrica_version,
            "evaluated_at": ev.evaluated_at.isoformat(),
        }
        for ev in history
    ]


@router.get(
    "/stories/{story_id}/compare",
    response_model=StoryComparisonOut,
    summary="Comparar las dos últimas evaluaciones (evolución de calidad)",
)
def compare_story_versions(
    story_id: int,
    current_user: CurrentUser,
    v_anterior_id: int | None = None,
    v_actual_id: int | None = None,
    db: Session = Depends(get_db),
) -> StoryComparisonOut:
    """
    Compara la evaluación actual contra una previa (o las dos más recientes)
    mostrando delta de puntajes, hallazgos resueltos, nuevos y persistentes.
    """
    story, _ = _historia(db, story_id, current_user)

    evals = (
        db.query(EvaluationResult)
        .filter(EvaluationResult.story_id == story_id)
        .order_by(EvaluationResult.evaluated_at.desc())
        .all()
    )
    if len(evals) < 2:
        raise HTTPException(
            status_code=400,
            detail="Se requieren al menos 2 evaluaciones registradas para comparar la evolución.",
        )

    if v_actual_id and v_anterior_id:
        ev_actual = next((e for e in evals if e.id == v_actual_id), None)
        ev_anterior = next((e for e in evals if e.id == v_anterior_id), None)
        if not ev_actual or not ev_anterior:
            raise HTTPException(status_code=404, detail="Evaluaciones no encontradas.")
    else:
        ev_actual = evals[0]
        ev_anterior = evals[1]

    # Diferencial de score
    delta_score = round(ev_actual.score_global - ev_anterior.score_global, 2)
    mejora = delta_score >= 0.0

    # Diferencial de dimensiones
    delta_dimensiones = {}
    dims = ("estructura", "claridad", "atomicidad", "estimabilidad", "criterios_ac")
    for d in dims:
        s_ant = (
            ev_anterior.scores_dimensiones.get(d, 0.0) if ev_anterior.scores_dimensiones else 0.0
        )
        s_act = ev_actual.scores_dimensiones.get(d, 0.0) if ev_actual.scores_dimensiones else 0.0
        delta_dimensiones[d] = round(s_act - s_ant, 2)

    # Análisis de hallazgos resueltos vs nuevos
    # Hallazgos guardados por versiones anteriores pueden no traer «id_regla»
    reglas_ant = {_clave_hallazgo(h): h for h in (ev_anterior.hallazgos or [])}
    reglas_act = {_clave_hallazgo(h): h for h in (ev_actual.hallazgos or [])}

    hallazgos_resueltos = [h for r_id, h in reglas_ant.items() if r_id not in reglas_act]
    hallazgos_nuevos = [h for r_id, h in reglas_act.items() if r_id not in reglas_ant]
    hallazgos_persistentes = [h for r_id, h in reglas_act.items() if r_id in reglas_ant]

    return StoryComparisonOut(
        story_id=story_id,
        evaluacion_anterior_id=ev_anterior.id,
        evaluacion_actual_id=ev_actual.id,
        score_anterior=ev_anterior.score_global,
        score_actual=ev_actual.score_global,
        delta_score=delta_score,
        banda_anterior=ev_anterior.banda,
        banda_actual=ev_actual.banda,
        mejora=mejora,
        hallazgos_resueltos=hallazgos_resueltos,
        hallazgos_nuevos=hallazgos_nuevos,
        hallazgos_persistentes=hallazgos_persistentes,
        delta_dimensiones=delta_dimensiones,
        fecha_anterior=ev_anterior.evaluated_at,
        fecha_actual=ev_actual.evaluated_at,
    )


def _clave_hallazgo(h: dict) -> str:
    return str(h.get("id_regla") or h.get("nombre") or h.get("mensaje") or "sin_id")


def _count_severidades(hallazgos: list) -> dict:
    counts = {"CRÍTICO": 0, "MAYOR": 0, "MENOR": 0}
    for h in hallazgos:
        sev = h.get("severidad", "MENOR")
        if sev in ("CRITICO", "CRÍTICO"):
            counts["CRÍTICO"] += 1
        elif sev == "MAYOR":
            counts["MAYOR"] += 1
        else:
            counts["MENOR"] += 1
    return counts
