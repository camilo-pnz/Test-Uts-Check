"""
api/v1/endpoints/evaluate.py — Endpoint de evaluación de Historias de Usuario.

POST /api/v1/evaluate
  Recibe el texto de una HU y devuelve el reporte completo de calidad.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.nlp.evaluator import evaluate, get_rubrica
from app.schemas.evaluation import HUEvaluationRequest, HUEvaluationResponse

router = APIRouter()


@router.post(
    "/evaluate",
    response_model=HUEvaluationResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluar una Historia de Usuario",
    description=(
        "Analiza el texto de una Historia de Usuario usando la rúbrica versionada "
        "y el motor de reglas spaCy. Devuelve un reporte con score global, "
        "scores por dimensión, hallazgos detallados y sugerencias de mejora."
    ),
    tags=["evaluación"],
)
def evaluate_hu(body: HUEvaluationRequest) -> HUEvaluationResponse:
    # `def` (no async): FastAPI lo ejecuta en el threadpool y spaCy no bloquea el event loop
    """
    Endpoint principal de evaluación de calidad de Historias de Usuario.

    - **texto**: Texto completo de la HU (5–4000 caracteres).
    - **metadatos**: Campos opcionales (id_hu, id_proyecto, etc.) que se devuelven en la respuesta.
    """
    try:
        resultado = evaluate(body.texto, criterios=body.criterios)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        # Modelo spaCy no instalado
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(f"El modelo NLP no está disponible: {exc}. " "Contacta al administrador."),
        ) from exc

    # Construir la respuesta validada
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
        metadatos=body.metadatos,
    )


@router.get(
    "/rubrica",
    summary="Consultar la rúbrica y el catálogo de términos vigentes",
    tags=["evaluación"],
)
def consultar_rubrica() -> dict:
    """Rúbrica activa: versión, bandas, dimensiones/reglas y catálogo de términos vagos."""
    r = get_rubrica()
    return {
        "version": r["version"],
        "catalogo_version": r.get("catalogo_version"),
        "bandas": r["bandas"],
        "dimensiones": [
            {
                "dimension": nombre,
                "peso": d["peso"],
                "descripcion": d["descripcion"],
                "reglas": [
                    {k: reg[k] for k in ("id", "nombre", "descripcion", "severidad", "descuento")}
                    for reg in d["reglas"]
                ],
            }
            for nombre, d in r["dimensiones"].items()
        ],
        "terminos_vagos": [
            t if isinstance(t, dict) else {"termino": t} for t in r.get("terminos_vagos", [])
        ],
    }
