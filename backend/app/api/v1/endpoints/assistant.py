"""Endpoints para el Asistente IA Generativo Desacoplado (Sprint 7)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.rate_limit import segundos_hasta_liberar
from app.llm.client import (
    assist_story_construction,
    evaluate_story_with_ai,
    explain_rule_violation,
    generate_criteria,
    get_assistant_status,
    improve_story,
)
from app.schemas.assistant import (
    AssistConstructionRequest,
    AssistConstructionResponse,
    EvaluateStoryWithAIRequest,
    EvaluateStoryWithAIResponse,
    ExplainRuleRequest,
    ExplainRuleResponse,
    GenerateCriteriaRequest,
    GenerateCriteriaResponse,
    ImproveStoryRequest,
    ImproveStoryResponse,
)

router = APIRouter(prefix="/assistant", tags=["assistant"])


def _usuario_con_cupo_ia(current_user: CurrentUser) -> None:
    """
    Las funciones de IA exigen sesión y tienen un cupo por usuario: cada llamada puede
    consumir cuota del proveedor LLM (Gemini) aunque haya respaldo heurístico.
    """
    espera = segundos_hasta_liberar(
        f"asistente:{current_user.id}", settings.ASSISTANT_MAX_REQUESTS_PER_MINUTE, 60.0
    )
    if espera:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Usaste el asistente de IA muchas veces seguidas. "
                f"Inténtalo de nuevo en {espera} s."
            ),
            headers={"Retry-After": str(espera)},
        )


CupoIA = Annotated[None, Depends(_usuario_con_cupo_ia)]


@router.post(
    "/improve-story",
    response_model=ImproveStoryResponse,
    summary="Reescritura asistida de historia de usuario con INVEST",
)
async def improve_story_endpoint(body: ImproveStoryRequest, _cupo: CupoIA) -> dict:
    return await improve_story(
        story_text=body.text,
        findings=body.findings,
        criteria=body.criteria,
    )


@router.post(
    "/generate-criteria",
    response_model=GenerateCriteriaResponse,
    summary="Generar criterios de aceptación BDD (Gherkin)",
)
async def generate_criteria_endpoint(body: GenerateCriteriaRequest, _cupo: CupoIA) -> dict:
    return await generate_criteria(
        story_text=body.text,
        count=body.count,
    )


@router.post(
    "/explain-rule",
    response_model=ExplainRuleResponse,
    summary="Explicación pedagógica de una regla INVEST",
)
async def explain_rule_endpoint(body: ExplainRuleRequest, _cupo: CupoIA) -> dict:
    return await explain_rule_violation(
        rule_id=body.rule_id,
        context=body.context or "",
    )


@router.get("/status", summary="Consultar estado de los proveedores LLM")
async def assistant_status_endpoint() -> dict:
    return await get_assistant_status()


@router.post(
    "/evaluate-story",
    response_model=EvaluateStoryWithAIResponse,
    summary="Calificación semántica cualitativa y cuantitativa con IA",
)
async def evaluate_story_with_ai_endpoint(body: EvaluateStoryWithAIRequest, _cupo: CupoIA) -> dict:
    return await evaluate_story_with_ai(
        story_text=body.text,
        criteria=body.criteria,
    )


@router.post(
    "/assist-construction",
    response_model=AssistConstructionResponse,
    summary="Co-piloto de construcción asistida de historia de usuario",
)
async def assist_construction_endpoint(body: AssistConstructionRequest, _cupo: CupoIA) -> dict:
    return await assist_story_construction(
        role=body.role or "",
        action=body.action or "",
        benefit=body.benefit or "",
        idea_previa=body.idea_previa or "",
    )
