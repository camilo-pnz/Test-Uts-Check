"""
Módulo de Similitud Semántica y Detección de Duplicados — Sprint 5.
HU-CHECK UTS.

Utiliza Sentence Transformers multilingüe (paraphrase-multilingual-MiniLM-L12-v2)
para calcular embeddings vectoriales densos y similitud de coseno entre
historias de usuario, permitiendo detectar redundancias, paráfrasis y
duplicados funcionales en proyectos académicos.
"""

from __future__ import annotations

import logging
import math
import os
import re
import threading
import unicodedata
from typing import Any

logger = logging.getLogger("hucheck.nlp.similarity")

# Singleton global del modelo (el lock evita cargarlo dos veces: precarga + primera petición)
_MODEL_INSTANCE: Any = None
_MODEL_NAME_LOADED: str = "none"
_CARGA_LOCK = threading.Lock()

MODELOS_SENTENCE_TRANSFORMERS = ("paraphrase-multilingual-MiniLM-L12-v2", "all-MiniLM-L6-v2")


def usa_sentence_transformers() -> bool:
    """Por defecto sí; USE_SENTENCE_TRANSFORMERS=0 fuerza los vectores de spaCy."""
    return os.getenv("USE_SENTENCE_TRANSFORMERS", "1").strip() != "0"


def _es_sentence_transformer(model: Any, model_name: str) -> bool:
    return model is not None and model_name.startswith(("paraphrase-", "all-"))


def get_similarity_model() -> tuple[Any, str]:
    """
    Obtiene o inicializa el modelo de embeddings para similitud (singleton).

    Por defecto usa Sentence Transformers multilingüe desde la caché local (sin descargar en
    tiempo de petición). Si no está disponible, o con USE_SENTENCE_TRANSFORMERS=0, cae en los
    vectores de spaCy (es_core_news_md), que distinguen peor los temas (ver N3 del reporte de
    pruebas adversarias) y se avisa en el log.
    """
    global _MODEL_INSTANCE, _MODEL_NAME_LOADED

    if _MODEL_INSTANCE is not None:
        return _MODEL_INSTANCE, _MODEL_NAME_LOADED

    with _CARGA_LOCK:
        if _MODEL_INSTANCE is not None:
            return _MODEL_INSTANCE, _MODEL_NAME_LOADED

        if usa_sentence_transformers():
            for candidate_name in MODELOS_SENTENCE_TRANSFORMERS:
                try:
                    from sentence_transformers import SentenceTransformer

                    model = SentenceTransformer(
                        candidate_name,
                        device="cpu",
                        local_files_only=True,
                        model_kwargs={"low_cpu_mem_usage": False},
                    )
                    _MODEL_INSTANCE = model
                    _MODEL_NAME_LOADED = candidate_name
                    logger.info("Modelo de similitud %s cargado desde caché local.", candidate_name)
                    return _MODEL_INSTANCE, _MODEL_NAME_LOADED
                except Exception as exc:
                    logger.info("Modelo %s no disponible en caché local (%s).", candidate_name, exc)
            logger.warning(
                "Sentence Transformers no está disponible: la similitud usará vectores de spaCy, "
                'menos precisos. Descarga el modelo con: python -c "from sentence_transformers '
                "import SentenceTransformer; SentenceTransformer('%s')\"",
                MODELOS_SENTENCE_TRANSFORMERS[0],
            )

        # Respaldo: vectores de spaCy
        try:
            from app.nlp.evaluator import _load_nlp

            _MODEL_INSTANCE = _load_nlp()
            _MODEL_NAME_LOADED = "spacy_es_core_news_md"
            return _MODEL_INSTANCE, _MODEL_NAME_LOADED
        except Exception as exc:
            logger.error("Error al cargar el respaldo de spaCy: %s", exc)
            _MODEL_NAME_LOADED = "tfidf_fallback"
            _MODEL_INSTANCE = None
            return None, _MODEL_NAME_LOADED


def modelo_de_similitud_activo() -> str:
    """Nombre del modelo cargado, o «cargando» si la precarga no ha terminado."""
    return _MODEL_NAME_LOADED if _MODEL_INSTANCE is not None else "cargando"


def precargar_modelo_en_segundo_plano() -> None:
    """Carga el modelo al arrancar la API para que la primera comparación no espere."""
    threading.Thread(target=get_similarity_model, name="precarga-similitud", daemon=True).start()


# ─── Polaridad: «quiero X» frente a «no quiero X» ───────────────────────────
_NEGACIONES = {"no", "nunca", "jamas", "tampoco", "ningun", "ninguna", "ninguno"}


def _negaciones(texto: str) -> int:
    normal = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return sum(1 for palabra in re.findall(r"[a-zñ]+", normal) if palabra in _NEGACIONES)


def polaridad_distinta(texto_a: str, texto_b: str) -> bool:
    """True si una historia niega y la otra no (pueden ser opuestas, no duplicadas)."""
    return (_negaciones(texto_a) > 0) != (_negaciones(texto_b) > 0)


def clasificar_par(score: float, texto_a: str, texto_b: str) -> dict[str, Any]:
    """
    classify_similarity() para un par concreto: si las historias difieren en una negación,
    los embeddings las ven casi iguales, pero piden lo contrario. No se marcan duplicadas.
    """
    resultado = classify_similarity(score)
    if resultado["es_duplicado"] and polaridad_distinta(texto_a, texto_b):
        moderada = classify_similarity(0.6)
        resultado.update(
            clasificacion=moderada["clasificacion"],
            nivel=moderada["nivel"],
            color=moderada["color"],
            es_duplicado=False,
            diagnostico=(
                "Las historias usan casi las mismas palabras, pero una niega lo que la otra "
                "pide: pueden ser requisitos opuestos, no un duplicado."
            ),
            recomendacion=(
                "Revisa si ambas deben existir o si se contradicen; no elimines ninguna "
                "sin confirmarlo con el equipo."
            ),
        )
    return resultado


def _cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    """Calcula la similitud de coseno entre dos vectores numéricos."""
    dot = sum(a * b for a, b in zip(vec1, vec2, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec1))
    norm_b = math.sqrt(sum(b * b for b in vec2))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    val = dot / (norm_a * norm_b)
    # Acotar a [0.0, 1.0]
    return max(0.0, min(1.0, float(val)))


def compute_similarity(text_a: str, text_b: str) -> dict[str, Any]:
    """
    Calcula la similitud semántica entre dos textos de historias de usuario.
    Retorna puntuación de 0 a 1, porcentaje y diagnóstico INVEST.
    """
    clean_a = (text_a or "").strip()
    clean_b = (text_b or "").strip()

    if not clean_a or not clean_b:
        classified = classify_similarity(0.0)
        classified["diagnostico"] = "Uno o ambos textos están vacíos."
        classified["recomendacion"] = "Ingresa ambas historias para calcular la similitud."
        classified["modelo_usado"] = "none"
        return classified

    # Si los textos son literalmente iguales
    if clean_a.lower() == clean_b.lower():
        classified = classify_similarity(1.0)
        classified["diagnostico"] = "Los textos son idénticos palabra por palabra."
        classified["recomendacion"] = "Eliminar una de las dos historias por duplicidad absoluta."
        classified["modelo_usado"] = "exact_match"
        return classified

    model, model_name = get_similarity_model()

    if _es_sentence_transformer(model, model_name):
        try:
            embeddings = model.encode([clean_a, clean_b])
            from sentence_transformers.util import cos_sim

            sim = float(cos_sim(embeddings[0], embeddings[1]).item())
            sim = max(0.0, min(1.0, sim))
        except Exception as exc:
            logger.warning("Fallo en sentence_transformers cos_sim: %s. Usando fallback.", exc)
            sim = _fallback_spacy_similarity(clean_a, clean_b)
    elif model_name == "spacy_es_core_news_md" and model is not None:
        sim = _fallback_spacy_similarity(clean_a, clean_b)
    else:
        sim = _jaccard_similarity(clean_a, clean_b)

    classified = clasificar_par(sim, clean_a, clean_b)
    classified["modelo_usado"] = model_name
    return classified


def _fallback_spacy_similarity(text_a: str, text_b: str) -> float:
    """Calcula similitud de vectores con el pipeline de spaCy."""
    try:
        from app.nlp.evaluator import _load_nlp

        nlp = _load_nlp()
        doc_a = nlp(text_a)
        doc_b = nlp(text_b)
        if (
            doc_a.has_vector
            and doc_b.has_vector
            and doc_a.vector_norm > 0
            and doc_b.vector_norm > 0
        ):
            val = float(doc_a.similarity(doc_b))
            return max(0.0, min(1.0, val))
    except Exception as exc:
        logger.warning("Fallo en spaCy similarity: %s", exc)
    return _jaccard_similarity(text_a, text_b)


def _jaccard_similarity(text_a: str, text_b: str) -> float:
    """Similitud léxica Jaccard como último recurso sin dependencias neuronales."""
    words_a = set(text_a.lower().split())
    words_b = set(text_b.lower().split())
    if not words_a or not words_b:
        return 0.0
    inter = len(words_a & words_b)
    union = len(words_a | words_b)
    return float(inter / union) if union > 0 else 0.0


def classify_similarity(score: float) -> dict[str, Any]:
    """
    Clasifica un puntaje de similitud (0.0 a 1.0) en una categoría pedagógica INVEST.
    """
    score = round(max(0.0, min(1.0, score)), 4)
    pct = round(score * 100, 1)

    if score >= 0.88:
        return {
            "score": score,
            "porcentaje": pct,
            "clasificacion": "DUPLICADO_EXACTO",
            "nivel": "Crítico",
            "diagnostico": "Historias semánticamente idénticas o paráfrasis directa del mismo requerimiento.",
            "recomendacion": "Fuerte alerta de redundancia. Fusiónate o elimina una de las historias del Sprint Backlog.",
            "es_duplicado": True,
            "color": "rose",
        }
    elif score >= 0.75:
        return {
            "score": score,
            "porcentaje": pct,
            "clasificacion": "ALTA_REDUNDANCIA",
            "nivel": "Alto",
            "diagnostico": "Alto solapamiento funcional y de negocio entre ambas historias.",
            "recomendacion": "Revisar el alcance. Es probable que ambas historias apunten a resolver la misma necesidad.",
            "es_duplicado": True,
            "color": "amber",
        }
    elif score >= 0.55:
        return {
            "score": score,
            "porcentaje": pct,
            "clasificacion": "SIMILITUD_MODERADA",
            "nivel": "Medio",
            "diagnostico": "Comparten dominio o actores, pero parecen abordar aspectos o criterios diferenciados.",
            "recomendacion": "Válido si cada historia cuenta con criterios de aceptación independientes.",
            "es_duplicado": False,
            "color": "blue",
        }
    else:
        return {
            "score": score,
            "porcentaje": pct,
            "clasificacion": "INDEPENDIENTE",
            "nivel": "Bajo",
            "diagnostico": "Historias conceptualmente independientes conforme al criterio INVEST (Independent).",
            "recomendacion": "Excelente independencia funcional. Adecuado para estimación y entrega por separado.",
            "es_duplicado": False,
            "color": "emerald",
        }


def find_duplicates_for_story(
    target_text: str,
    candidates: list[dict[str, Any]],
    target_id: int | None = None,
    threshold: float = 0.55,
) -> list[dict[str, Any]]:
    """
    Busca historias duplicadas o similares a una historia objetivo
    dentro de un conjunto de candidatos (p. ej. las historias del proyecto).
    """
    if not target_text or not candidates:
        return []

    # Filtrar la misma historia si tiene id
    valid_candidates = [
        c
        for c in candidates
        if (target_id is None or c.get("id") != target_id) and (c.get("text") or "").strip()
    ]

    if not valid_candidates:
        return []

    model, model_name = get_similarity_model()
    results: list[dict[str, Any]] = []

    if _es_sentence_transformer(model, model_name):
        try:
            all_texts = [target_text] + [c["text"] for c in valid_candidates]
            embeddings = model.encode(all_texts)
            from sentence_transformers.util import cos_sim

            target_emb = embeddings[0]
            candidate_embs = embeddings[1:]
            sims = cos_sim(target_emb, candidate_embs)[0].tolist()

            for cand, sim_val in zip(valid_candidates, sims, strict=False):
                score = max(0.0, min(1.0, float(sim_val)))
                if score >= threshold:
                    classification = clasificar_par(score, target_text, cand.get("text", ""))
                    results.append(
                        {
                            "story_id": cand.get("id"),
                            "title": cand.get("title", "Sin título"),
                            "text": cand.get("text", ""),
                            "version": cand.get("version", 1),
                            **classification,
                        }
                    )
        except Exception as exc:
            logger.warning(
                "Error calculando embeddings en bloque: %s. Usando cálculo iterativo.", exc
            )
            results = _find_duplicates_iterative(target_text, valid_candidates, threshold)
    else:
        results = _find_duplicates_iterative(target_text, valid_candidates, threshold)

    # Ordenar por puntaje descendente
    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def _find_duplicates_iterative(
    target_text: str, candidates: list[dict[str, Any]], threshold: float
) -> list[dict[str, Any]]:
    """Calcula similitud historia por historia si falla la codificación vectorial en bloque."""
    results = []
    for cand in candidates:
        cand_text = cand.get("text", "")
        sim_res = compute_similarity(target_text, cand_text)
        if sim_res["score"] >= threshold:
            results.append(
                {
                    "story_id": cand.get("id"),
                    "title": cand.get("title", "Sin título"),
                    "text": cand_text,
                    "version": cand.get("version", 1),
                    **sim_res,
                }
            )
    return results


def compute_project_similarity_matrix(
    stories: list[dict[str, Any]], duplicate_threshold: float = 0.75
) -> dict[str, Any]:
    """
    Genera la matriz de similitud NxN para todas las historias de un proyecto.
    Identifica pares duplicados y calcula el índice de redundancia del backlog.
    """
    n = len(stories)
    if n == 0:
        return {
            "total_stories": 0,
            "duplicate_pairs_count": 0,
            "indice_redundancia": 0.0,
            "nivel_redundancia": "BAJO",
            "stories": [],
            "matrix": [],
            "duplicate_pairs": [],
            "modelo_usado": _MODEL_NAME_LOADED,
        }

    story_metadata = [
        {"id": s.get("id"), "title": s.get("title", f"HU #{i+1}"), "version": s.get("version", 1)}
        for i, s in enumerate(stories)
    ]
    texts = [(s.get("text") or "").strip() for s in stories]

    # Inicializar matriz identidad
    matrix: list[list[float]] = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    duplicate_pairs: list[dict[str, Any]] = []

    model, model_name = get_similarity_model()

    if n > 1:
        if _es_sentence_transformer(model, model_name):
            try:
                embeddings = model.encode(texts)
                from sentence_transformers.util import cos_sim

                sim_tensor = cos_sim(embeddings, embeddings).tolist()
                for i in range(n):
                    for j in range(n):
                        score = max(0.0, min(1.0, float(sim_tensor[i][j])))
                        matrix[i][j] = round(score, 3)
                        if i < j and score >= duplicate_threshold:
                            classification = clasificar_par(score, texts[i], texts[j])
                            duplicate_pairs.append(
                                {
                                    "story_a": story_metadata[i],
                                    "story_b": story_metadata[j],
                                    "score": round(score, 3),
                                    "porcentaje": classification["porcentaje"],
                                    "clasificacion": classification["clasificacion"],
                                    "nivel": classification["nivel"],
                                    "diagnostico": classification["diagnostico"],
                                    "recomendacion": classification["recomendacion"],
                                }
                            )
            except Exception as exc:
                logger.warning("Fallo en cálculo de matriz con embeddings: %s", exc)
                _compute_matrix_pairwise(stories, matrix, duplicate_pairs, duplicate_threshold)
        else:
            _compute_matrix_pairwise(stories, matrix, duplicate_pairs, duplicate_threshold)

    # Ordenar pares por similitud descendente
    duplicate_pairs.sort(key=lambda p: p["score"], reverse=True)

    # Calcular índice de redundancia del backlog (% de pares con similitud >= 0.75 sobre el total de pares posibles)
    total_pairs = (n * (n - 1)) // 2 if n > 1 else 1
    redundant_pairs_count = len(duplicate_pairs)
    indice_redundancia = round((redundant_pairs_count / total_pairs) * 100, 1) if n > 1 else 0.0

    if indice_redundancia >= 25.0:
        nivel_redundancia = "ALTO"
    elif indice_redundancia >= 10.0:
        nivel_redundancia = "MEDIO"
    else:
        nivel_redundancia = "BAJO"

    return {
        "total_stories": n,
        "duplicate_pairs_count": redundant_pairs_count,
        "indice_redundancia": indice_redundancia,
        "nivel_redundancia": nivel_redundancia,
        "stories": story_metadata,
        "matrix": matrix,
        "duplicate_pairs": duplicate_pairs,
        "modelo_usado": model_name,
    }


def _compute_matrix_pairwise(
    stories: list[dict[str, Any]],
    matrix: list[list[float]],
    duplicate_pairs: list[dict[str, Any]],
    threshold: float,
) -> None:
    """Calcula la matriz par a par pre-procesando los documentos de spaCy una sola vez O(N)."""
    n = len(stories)
    texts = [(s.get("text") or "").strip() for s in stories]
    docs = None
    try:
        from app.nlp.evaluator import _load_nlp

        nlp = _load_nlp()
        docs = list(nlp.pipe(texts))
    except Exception:
        docs = None

    for i in range(n):
        for j in range(i + 1, n):
            if texts[i].lower() == texts[j].lower() and texts[i]:
                score = 1.0
            elif (
                docs is not None
                and docs[i].has_vector
                and docs[j].has_vector
                and docs[i].vector_norm > 0
                and docs[j].vector_norm > 0
            ):
                score = round(max(0.0, min(1.0, float(docs[i].similarity(docs[j])))), 3)
            else:
                score = round(_jaccard_similarity(texts[i], texts[j]), 3)
            matrix[i][j] = score
            matrix[j][i] = score
            if score >= threshold:
                classification = clasificar_par(score, texts[i], texts[j])
                duplicate_pairs.append(
                    {
                        "story_a": {
                            "id": stories[i].get("id"),
                            "title": stories[i].get("title", f"HU #{i+1}"),
                            "version": stories[i].get("version", 1),
                        },
                        "story_b": {
                            "id": stories[j].get("id"),
                            "title": stories[j].get("title", f"HU #{j+1}"),
                            "version": stories[j].get("version", 1),
                        },
                        "score": score,
                        "porcentaje": classification["porcentaje"],
                        "clasificacion": classification["clasificacion"],
                        "nivel": classification["nivel"],
                        "diagnostico": classification["diagnostico"],
                        "recomendacion": classification["recomendacion"],
                    }
                )
