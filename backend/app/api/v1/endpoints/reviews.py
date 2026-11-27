"""Endpoints para Valoración Experta Docente (Sprint 6)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_db
from app.api.permisos import proyecto_para_trabajar, proyecto_visible
from app.models.expert_review import ExpertReview
from app.models.story import StoryStatus, UserStory
from app.models.user import User, UserRole
from app.schemas.review import ExpertReviewCreate, ExpertReviewOut

router = APIRouter(tags=["reviews"])


def _check_story_access(
    story_id: int, current_user: User, db: Session, *, trabajar: bool = False
) -> UserStory:
    """HU visible para el usuario (o en la que puede trabajar); 404 si no la puede ver."""
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Historia de usuario no encontrada.")
    acceso = proyecto_para_trabajar if trabajar else proyecto_visible
    try:
        acceso(db, story.project_id, current_user)
    except HTTPException as exc:
        if exc.status_code == 404:
            raise HTTPException(
                status_code=404, detail="Historia de usuario no encontrada."
            ) from None
        raise
    return story


@router.post(
    "/stories/{story_id}/reviews",
    response_model=ExpertReviewOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar o actualizar valoración docente experta",
)
def create_or_update_expert_review(
    story_id: int,
    body: ExpertReviewCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict:
    if current_user.role not in (UserRole.DOCENTE, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo usuarios con rol DOCENTE o ADMIN pueden registrar valoraciones docentes.",
        )

    story = _check_story_access(story_id, current_user, db, trabajar=True)

    # La banda ya llega normalizada y validada por el esquema (ExpertReviewCreate)
    banda_normalizada = body.banda_experto
    story.status = {
        "Aprobada": StoryStatus.APPROVED,
        "Rechazada": StoryStatus.REJECTED,
    }.get(banda_normalizada, StoryStatus.EVALUATED)

    # Buscar si este evaluador ya tiene una revisión para esta historia
    existing_rev = (
        db.query(ExpertReview)
        .filter(
            ExpertReview.story_id == story_id,
            ExpertReview.evaluator_id == current_user.id,
        )
        .first()
    )

    if existing_rev:
        existing_rev.score_experto = body.score_experto
        existing_rev.banda_experto = banda_normalizada
        existing_rev.comentarios = body.comentarios
        existing_rev.scores_dimensiones = body.scores_dimensiones
        existing_rev.criterios_evaluados = body.criterios_evaluados
        existing_rev.updated_at = datetime.now(UTC)
        rev = existing_rev
    else:
        rev = ExpertReview(
            story_id=story_id,
            evaluator_id=current_user.id,
            score_experto=body.score_experto,
            banda_experto=banda_normalizada,
            comentarios=body.comentarios,
            scores_dimensiones=body.scores_dimensiones,
            criterios_evaluados=body.criterios_evaluados,
        )
        db.add(rev)

    db.commit()
    db.refresh(rev)

    return {
        "id": rev.id,
        "story_id": rev.story_id,
        "evaluator_id": rev.evaluator_id,
        "evaluator_name": current_user.full_name,
        "evaluator_email": current_user.email,
        "evaluator_role": current_user.role.value
        if hasattr(current_user.role, "value")
        else str(current_user.role),
        "score_experto": rev.score_experto,
        "banda_experto": rev.banda_experto,
        "comentarios": rev.comentarios,
        "scores_dimensiones": rev.scores_dimensiones,
        "criterios_evaluados": rev.criterios_evaluados,
        "created_at": rev.created_at,
        "updated_at": rev.updated_at,
    }


@router.get(
    "/stories/{story_id}/reviews",
    response_model=list[ExpertReviewOut],
    summary="Listar valoraciones docentes de una historia",
)
def get_story_reviews(
    story_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> list[dict]:
    _check_story_access(story_id, current_user, db)

    reviews = (
        db.query(ExpertReview)
        .filter(ExpertReview.story_id == story_id)
        .order_by(ExpertReview.created_at.desc())
        .all()
    )

    results = []
    for r in reviews:
        evaluator_user = r.evaluator
        results.append(
            {
                "id": r.id,
                "story_id": r.story_id,
                "evaluator_id": r.evaluator_id,
                "evaluator_name": evaluator_user.full_name
                if evaluator_user
                else "Docente Evaluador",
                "evaluator_email": evaluator_user.email if evaluator_user else "",
                "evaluator_role": evaluator_user.role.value
                if evaluator_user and hasattr(evaluator_user.role, "value")
                else "DOCENTE",
                "score_experto": r.score_experto,
                "banda_experto": r.banda_experto,
                "comentarios": r.comentarios,
                "scores_dimensiones": r.scores_dimensiones,
                "criterios_evaluados": r.criterios_evaluados,
                "created_at": r.created_at,
                "updated_at": r.updated_at,
            }
        )
    return results


@router.delete(
    "/reviews/{review_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Eliminar valoración docente",
)
def delete_expert_review(
    review_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Response:
    rev = db.get(ExpertReview, review_id)
    if not rev:
        raise HTTPException(status_code=404, detail="Valoración no encontrada.")

    # Solo el docente creador o ADMIN pueden borrar la valoración
    if rev.evaluator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403, detail="No puedes eliminar valoraciones de otro docente."
        )

    db.delete(rev)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
