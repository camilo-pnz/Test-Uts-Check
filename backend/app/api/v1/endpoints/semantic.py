"""
Endpoints de Similitud Semántica, Detección de Duplicados y Matriz de Backlog (Sprint 5).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.api.permisos import NO_ENCONTRADO, puede_ver
from app.models.project import Project
from app.models.story import UserStory
from app.models.user import User
from app.nlp.similarity import (
    compute_project_similarity_matrix,
    compute_similarity,
    find_duplicates_for_story,
    get_similarity_model,
)
from app.schemas.semantic import (
    CheckDuplicatesRequest,
    CheckDuplicatesResponse,
    DuplicateMatchItem,
    ProjectSimilarityMatrixResponse,
    SemanticSimilarityRequest,
    SemanticSimilarityResponse,
)

router = APIRouter(prefix="/semantic", tags=["semantic"])


@router.post(
    "/similarity",
    response_model=SemanticSimilarityResponse,
    summary="Calcular similitud semántica entre dos historias",
)
def calculate_pairwise_similarity(req: SemanticSimilarityRequest) -> SemanticSimilarityResponse:
    """
    Compara semánticamente dos historias de usuario utilizando Sentence Transformers multilingüe.
    Retorna porcentaje de similitud y clasificación pedagógica conforme a INVEST.
    """
    result = compute_similarity(req.texto_a, req.texto_b)
    return SemanticSimilarityResponse(**result)


@router.post(
    "/check-duplicates",
    response_model=CheckDuplicatesResponse,
    summary="Verificar duplicados para una historia contra candidatos o un proyecto",
)
def check_duplicates(
    req: CheckDuplicatesRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> CheckDuplicatesResponse:
    """
    Busca historias redundantes o paráfrasis de una historia objetivo.
    Puede recibir una lista explícita de candidatos o un `project_id`; en ese caso se exige
    acceso al proyecto, porque la respuesta incluye el texto de sus historias.
    """
    candidates_list: list[dict] = []

    if req.candidates:
        candidates_list = [c.model_dump() for c in req.candidates]
    elif req.project_id:
        project = db.get(Project, req.project_id)
        _check_project_access(project, current_user)

        stories = db.query(UserStory).filter(UserStory.project_id == req.project_id).all()
        candidates_list = [
            {"id": s.id, "title": s.title, "text": s.text, "version": s.version} for s in stories
        ]
    else:
        raise HTTPException(
            status_code=400,
            detail="Debes proveer una lista de 'candidates' o un 'project_id'.",
        )

    matches = find_duplicates_for_story(
        target_text=req.texto_objetivo,
        candidates=candidates_list,
        target_id=req.story_id,
        threshold=req.threshold,
    )

    _, model_name = get_similarity_model()

    match_items = [DuplicateMatchItem(**m) for m in matches]
    duplicates_count = sum(1 for m in match_items if m.es_duplicado)

    return CheckDuplicatesResponse(
        target_text=req.texto_objetivo,
        total_evaluated=len(candidates_list),
        duplicates_found_count=duplicates_count,
        matches=match_items,
        threshold_used=req.threshold,
        modelo_usado=model_name,
    )


def _check_project_access(project: Project | None, current_user: User) -> None:
    """404 si el proyecto no existe o el usuario no lo puede ver (ver app.api.permisos)."""
    if project is None or not puede_ver(project, current_user):
        raise HTTPException(status_code=404, detail=NO_ENCONTRADO)


@router.get(
    "/projects/{project_id}/matrix",
    response_model=ProjectSimilarityMatrixResponse,
    summary="Obtener matriz de similitud y diagnóstico de redundancia del proyecto",
)
def get_project_similarity_matrix(
    project_id: int,
    current_user: CurrentUser,
    threshold: float = Query(0.75, ge=0.0, le=1.0, description="Umbral de reporte de duplicidad"),
    db: Session = Depends(get_db),
) -> ProjectSimilarityMatrixResponse:
    """
    Calcula la matriz NxN de similitud semántica para todas las historias de un proyecto.
    Identifica pares de historias solapadas y evalúa el índice global de redundancia del backlog.
    """
    project = db.get(Project, project_id)
    _check_project_access(project, current_user)

    stories = (
        db.query(UserStory)
        .filter(UserStory.project_id == project_id)
        .order_by(UserStory.id.asc())
        .all()
    )

    stories_data = [
        {"id": s.id, "title": s.title, "text": s.text, "version": s.version} for s in stories
    ]

    matrix_result = compute_project_similarity_matrix(
        stories=stories_data, duplicate_threshold=threshold
    )

    return ProjectSimilarityMatrixResponse(
        project_id=project_id,
        total_stories=matrix_result["total_stories"],
        duplicate_pairs_count=matrix_result["duplicate_pairs_count"],
        indice_redundancia=matrix_result["indice_redundancia"],
        nivel_redundancia=matrix_result["nivel_redundancia"],
        stories=matrix_result["stories"],
        matrix=matrix_result["matrix"],
        duplicate_pairs=matrix_result["duplicate_pairs"],
        modelo_usado=matrix_result["modelo_usado"],
    )


@router.get(
    "/stories/{story_id}/duplicates",
    response_model=CheckDuplicatesResponse,
    summary="Consultar historias similares a una historia dentro de su proyecto",
)
def get_story_duplicates_in_project(
    story_id: int,
    current_user: CurrentUser,
    threshold: float = Query(0.55, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
) -> CheckDuplicatesResponse:
    """
    Busca automáticamente en la base de datos historias redundantes o similares
    a la historia especificada dentro de su mismo proyecto.
    """
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Historia no encontrada.")

    project = db.get(Project, story.project_id)
    _check_project_access(project, current_user)

    sibling_stories = (
        db.query(UserStory)
        .filter(UserStory.project_id == story.project_id, UserStory.id != story.id)
        .all()
    )

    candidates = [
        {"id": s.id, "title": s.title, "text": s.text, "version": s.version}
        for s in sibling_stories
    ]

    matches = find_duplicates_for_story(
        target_text=story.text,
        candidates=candidates,
        target_id=story.id,
        threshold=threshold,
    )

    _, model_name = get_similarity_model()
    match_items = [DuplicateMatchItem(**m) for m in matches]
    duplicates_count = sum(1 for m in match_items if m.es_duplicado)

    return CheckDuplicatesResponse(
        target_text=story.text,
        total_evaluated=len(candidates),
        duplicates_found_count=duplicates_count,
        matches=match_items,
        threshold_used=threshold,
        modelo_usado=model_name,
    )
