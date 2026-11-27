"""
Cliente y Orquestador de IA Generativa Desacoplada (Sprint 7).
Soporta proveedores modulares:
1. Ollama local (http://localhost:11434)
2. Gemini API / APIs compatibles
3. Motor Heurístico UTS (fallback 100% offline y de alta precisión)
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx
from fastapi.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.sanitizer import (
    detect_prompt_injection,
    detect_sql_injection,
    is_gibberish_text,
    sanitize_text,
)
from app.llm.heuristics import (
    heuristic_explain_rule,
    heuristic_generate_criteria,
    heuristic_improve_story,
)
from app.llm.prompt_safety import (
    con_preambulo,
    dato,
    datos,
    lista_segura,
    puntaje_seguro,
    texto_seguro,
)


async def check_ollama_availability() -> tuple[bool, str]:
    """Verifica si Ollama está corriendo localmente."""
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name") for m in data.get("models", [])]
                model_name = (
                    settings.OLLAMA_MODEL
                    if settings.OLLAMA_MODEL in models
                    else (models[0] if models else settings.OLLAMA_MODEL)
                )
                return True, model_name
    except Exception:
        pass
    return False, settings.OLLAMA_MODEL


async def call_gemini(prompt: str) -> dict[str, Any] | None:
    """Invoca la API de Gemini mediante REST con salida JSON estructurada."""
    if not settings.GEMINI_API_KEY:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": con_preambulo(prompt)}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        raw_text = parts[0]["text"]
                        resultado = json.loads(raw_text)
                        return resultado if isinstance(resultado, dict) else None
    except Exception:
        pass
    return None


async def get_assistant_status() -> dict[str, Any]:
    """Retorna el estado de disponibilidad del motor de IA Generativa."""
    ollama_ok, ollama_model = await check_ollama_availability()
    gemini_ok = bool(settings.GEMINI_API_KEY)

    active_provider = "heuristico_uts"
    if settings.LLM_PROVIDER == "gemini" and gemini_ok:
        active_provider = "gemini"
    elif settings.LLM_PROVIDER == "ollama" and ollama_ok:
        active_provider = "ollama"
    elif settings.LLM_PROVIDER == "auto":
        if gemini_ok:
            active_provider = "gemini"
        elif ollama_ok:
            active_provider = "ollama"

    return {
        "proveedor_activo": active_provider,
        "ollama": {
            "disponible": ollama_ok,
            "url": settings.OLLAMA_BASE_URL,
            "modelo": ollama_model,
        },
        "gemini": {
            "configurado": gemini_ok,
            "modelo": settings.GEMINI_MODEL,
        },
        "fallback_heuristico_disponible": True,
        "modo_desacoplado": True,
    }


async def improve_story(
    story_text: str,
    findings: list[dict] | None = None,
    criteria: list[str] | None = None,
) -> dict[str, Any]:
    """
    Genera una reescritura asistida de la historia y propone/mejora criterios BDD.
    Usa Gemini u Ollama si están disponibles; de lo contrario, aplica las heurísticas UTS.
    """
    clean_story = sanitize_text(story_text)
    clean_criteria = [sanitize_text(c) for c in (criteria or []) if c and c.strip()]
    start_time = time.time()

    # 1. Blindaje contra caracteres aleatorios / gibberish en la historia
    is_gib, reason = is_gibberish_text(clean_story)
    if is_gib:
        return {
            "historia_reescrita": "",
            "criterios_sugeridos": [],
            "explicacion_cambios": [
                f"⚠️ Entrada no válida: El texto ingresado contiene caracteres aleatorios o carece de sentido lingüístico ({reason}). "
                "Por favor ingresa una idea o requerimiento funcional real para poder asistirte."
            ],
            "proveedor_usado": "filtro_seguridad_uts",
            "latencia_ms": int((time.time() - start_time) * 1000),
            "es_valida": False,
        }

    # 2. Blindaje contra Inyección de Prompt y SQL (en historia y criterios)
    has_injection = (
        detect_prompt_injection(clean_story)
        or detect_sql_injection(clean_story)
        or any(detect_prompt_injection(c) or detect_sql_injection(c) for c in clean_criteria)
    )
    if has_injection:
        return {
            "historia_reescrita": "",
            "criterios_sugeridos": [],
            "explicacion_cambios": [
                "⚠️ Alerta de Seguridad: Se detectaron comandos o patrones de inyección (SQL, Prompt Injection o etiquetas). "
                "La solicitud ha sido bloqueada conforme a los lineamientos OWASP de HU-CHECK UTS."
            ],
            "proveedor_usado": "filtro_seguridad_uts",
            "latencia_ms": int((time.time() - start_time) * 1000),
            "es_valida": False,
        }

    # Filtrar criterios con gibberish si el usuario envió criterios junto con la historia
    valid_user_criteria: list[str] = []
    discarded_gibberish_criteria = 0
    for c in clean_criteria:
        c_gib, _ = is_gibberish_text(c)
        if c_gib:
            discarded_gibberish_criteria += 1
        else:
            valid_user_criteria.append(c)

    criteria_context_prompt = ""
    if valid_user_criteria:
        crit_json = datos(valid_user_criteria)
        criteria_context_prompt = (
            f"Criterios de aceptación actuales del usuario:\n{crit_json}\n"
            "Instrucción sobre criterios: Toma los criterios de aceptación actuales del usuario, corrige cualquier término vago "
            "o falta de estructura y transfórmalos al formato Gherkin BDD estricto ('Dado que [contexto], cuando [evento], entonces [resultado]'). "
            "Si hay menos de 2 criterios, agrega escenarios BDD adicionales coherentes con la historia hasta completar entre 2 y 3. "
            "Explica en 'explicacion_cambios' cómo se mejoraron los criterios de aceptación.\n\n"
        )
    elif discarded_gibberish_criteria > 0:
        criteria_context_prompt = (
            "Nota: Los criterios de aceptación enviados por el usuario contenían caracteres aleatorios sin sentido y fueron descartados; "
            "genera 3 nuevos criterios Gherkin BDD válidos y menciónalo en 'explicacion_cambios'.\n\n"
        )

    status = await get_assistant_status()
    provider = status["proveedor_activo"]

    # 1. Intento con Gemini si está configurado
    if provider == "gemini":
        prompt = (
            "Eres un experto en calidad de software e ingeniería de requisitos ágiles (INVEST / BDD) "
            "de las Unidades Tecnológicas de Santander (UTS).\n"
            "Mejora la siguiente Historia de Usuario asegurando el formato Canónico "
            "('Como [rol], quiero [acción], para [beneficio]') y genera o refactoriza de 2 a 3 criterios Gherkin BDD concretos y medibles.\n\n"
            f"Historia original:\n{dato(clean_story)}\n"
            f"{criteria_context_prompt}"
            "Responde ÚNICAMENTE en JSON con la siguiente estructura:\n"
            "{\n"
            '  "historia_reescrita": "...",\n'
            '  "criterios_sugeridos": ["Dado que...", "Dado que..."],\n'
            '  "explicacion_cambios": ["..."]\n'
            "}"
        )
        parsed = await call_gemini(prompt)
        if parsed and "historia_reescrita" in parsed and "criterios_sugeridos" in parsed:
            return {
                "historia_reescrita": texto_seguro(parsed["historia_reescrita"], clean_story),
                "criterios_sugeridos": lista_segura(parsed["criterios_sugeridos"]),
                "explicacion_cambios": lista_segura(parsed.get("explicacion_cambios")),
                "proveedor_usado": f"gemini ({settings.GEMINI_MODEL})",
                "latencia_ms": int((time.time() - start_time) * 1000),
            }

    # 2. Intento con Ollama si está activo
    if provider == "ollama":
        try:
            prompt = (
                "Eres un experto en calidad de software e ingeniería de requisitos ágiles (INVEST / BDD) "
                "de las Unidades Tecnológicas de Santander (UTS).\n"
                "Mejora la siguiente Historia de Usuario asegurando el formato Canónico "
                "('Como [rol], quiero [acción], para [beneficio]') y genera o refactoriza 2 a 3 criterios Gherkin BDD.\n\n"
                f"Historia original:\n{dato(clean_story)}\n"
                f"{criteria_context_prompt}"
                "Responde ÚNICAMENTE en JSON con la siguiente estructura:\n"
                "{\n"
                '  "historia_reescrita": "...",\n'
                '  "criterios_sugeridos": ["Dado que...", "Dado que..."],\n'
                '  "explicacion_cambios": ["..."]\n'
                "}"
            )
            async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                resp = await client.post(
                    f"{settings.OLLAMA_BASE_URL}/api/generate",
                    json={
                        "model": status["ollama"]["modelo"],
                        "prompt": con_preambulo(prompt),
                        "stream": False,
                        "format": "json",
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    response_text = data.get("response", "{}")
                    parsed = json.loads(response_text)
                    if (
                        isinstance(parsed, dict)
                        and "historia_reescrita" in parsed
                        and "criterios_sugeridos" in parsed
                    ):
                        return {
                            "historia_reescrita": texto_seguro(
                                parsed["historia_reescrita"], clean_story
                            ),
                            "criterios_sugeridos": lista_segura(parsed["criterios_sugeridos"]),
                            "explicacion_cambios": lista_segura(parsed.get("explicacion_cambios")),
                            "proveedor_usado": f"ollama ({status['ollama']['modelo']})",
                            "latencia_ms": int((time.time() - start_time) * 1000),
                        }
        except Exception:
            pass

    # 3. Fallback Heurístico UTS (Rápido, robusto, determinístico y 100% disponible)
    from app.nlp.gherkin import analizar_criterios

    heur_res = heuristic_improve_story(clean_story, findings)
    cambios = list(heur_res["cambios_realizados"])
    sug_criteria: list[str] = []

    if discarded_gibberish_criteria > 0:
        cambios.append(
            f"Se descartaron {discarded_gibberish_criteria} criterio(s) de aceptación con caracteres aleatorios sin sentido (Regla CA000)."
        )

    if valid_user_criteria:
        ac_analysis = analizar_criterios(valid_user_criteria)
        refactored_count = 0
        for ac in ac_analysis:
            if ac["estado"] == "COMPLETO" and not ac.get("terminos_vagos"):
                sug_criteria.append(ac["texto"])
            elif ac.get("sugerencia_bdd"):
                sug_criteria.append(ac["sugerencia_bdd"])
                refactored_count += 1
            else:
                sug_criteria.append(ac["texto"])
        if refactored_count > 0:
            cambios.append(
                f"Se refactorizaron {refactored_count} criterio(s) de aceptación del usuario al formato Gherkin BDD (Dado que / Cuando / Entonces)."
            )
        else:
            cambios.append(
                f"Se conservaron y validaron los {len(valid_user_criteria)} criterio(s) de aceptación en formato Gherkin BDD."
            )

    # Completar con escenarios generados hasta tener al menos 3 criterios BDD
    if len(sug_criteria) < 3:
        generated = heuristic_generate_criteria(heur_res["historia_reescrita"], count=3)
        for g in generated:
            if len(sug_criteria) >= 3:
                break
            if g not in sug_criteria:
                sug_criteria.append(g)
        if not valid_user_criteria:
            cambios.append(
                "Se generaron 3 escenarios de aceptación en formato Gherkin BDD (Dado que / Cuando / Entonces) alineados con la historia."
            )

    return {
        "historia_reescrita": heur_res["historia_reescrita"],
        "criterios_sugeridos": sug_criteria,
        "explicacion_cambios": cambios,
        "proveedor_usado": "heuristico_uts",
        "latencia_ms": int((time.time() - start_time) * 1000),
    }


async def generate_criteria(story_text: str, count: int = 3) -> dict[str, Any]:
    """Genera criterios de aceptación BDD estructurados."""
    clean_story = sanitize_text(story_text)
    start_time = time.time()

    # Blindaje contra Gibberish / caracteres aleatorios
    is_gib, reason = is_gibberish_text(clean_story)
    if is_gib:
        return {
            "historia_origen": clean_story,
            "criterios": [
                f"⚠️ Entrada no válida: No es posible generar criterios de aceptación a partir de caracteres aleatorios ({reason})."
            ],
            "total": 0,
            "proveedor_usado": "filtro_seguridad_uts",
            "latencia_ms": int((time.time() - start_time) * 1000),
        }

    # Blindaje contra Prompt Injection y SQL Injection
    if detect_prompt_injection(clean_story) or detect_sql_injection(clean_story):
        return {
            "historia_origen": clean_story,
            "criterios": [
                "⚠️ Alerta de Seguridad: Se detectaron comandos o patrones de inyección no autorizados."
            ],
            "total": 0,
            "proveedor_usado": "filtro_seguridad_uts",
            "latencia_ms": int((time.time() - start_time) * 1000),
        }

    status = await get_assistant_status()
    if status["proveedor_activo"] == "gemini":
        prompt = (
            "Eres un experto en ingeniería de requisitos ágiles y BDD de las UTS. "
            f"Genera exactamente {count} criterios de aceptación en formato Gherkin (Dado que / Cuando / Entonces) "
            f"para la siguiente historia de usuario:\n{dato(clean_story)}\n"
            "Responde ÚNICAMENTE en JSON con el formato: "
            '{"criterios": ["Dado que...", "Dado que..."]}'
        )
        gemini_res = await call_gemini(prompt)
        criterios_ia = lista_segura(gemini_res.get("criterios")) if gemini_res else []
        if criterios_ia:
            return {
                "historia_origen": clean_story,
                "criterios": criterios_ia,
                "total": len(criterios_ia),
                "proveedor_usado": f"gemini ({settings.GEMINI_MODEL})",
                "latencia_ms": int((time.time() - start_time) * 1000),
            }

    criteria = heuristic_generate_criteria(clean_story, count=count)

    return {
        "historia_origen": clean_story,
        "criterios": criteria,
        "total": len(criteria),
        "proveedor_usado": "heuristico_uts",
        "latencia_ms": int((time.time() - start_time) * 1000),
    }


async def explain_rule_violation(rule_id: str, context: str = "") -> dict[str, Any]:
    """Explica pedagógicamente una regla de calidad infringida."""
    rule_data = heuristic_explain_rule(rule_id, context)
    return {
        "id_regla": rule_id.upper(),
        "nombre": rule_data["nombre"],
        "explicacion": rule_data["explicacion"],
        "solucion_recomendada": rule_data["solucion"],
        "contexto_evaluado": context[:200] if context else None,
    }


async def evaluate_story_with_ai(
    story_text: str,
    criteria: list[str] | None = None,
) -> dict[str, Any]:
    """
    Evalúa y califica cualitativa y cuantitativamente una historia de usuario
    usando IA Generativa (Gemini) bajo los 5 criterios de la rúbrica UTS.
    Si Gemini no está disponible, utiliza el motor de evaluación determinístico como fallback.
    """
    clean_story = sanitize_text(story_text)
    clean_criteria = [sanitize_text(c) for c in (criteria or []) if c and c.strip()]
    start_time = time.time()

    # Blindaje contra Gibberish / caracteres aleatorios en la historia
    is_gib, reason = is_gibberish_text(clean_story)
    if is_gib:
        return {
            "score_global": 0,
            "banda": "Rechazada",
            "icono_banda": "❌",
            "scores_dimensiones": {
                "estructura": 0,
                "claridad": 0,
                "atomicidad": 0,
                "estimabilidad": 0,
                "criterios_ac": 0,
            },
            "analisis_cualitativo": (
                f"⚠️ Historia Rechazada: La entrada consiste en caracteres aleatorios sin sentido lingüístico ({reason}). "
                "Conforme a los lineamientos de calidad académica UTS, se asigna una calificación de 0 / 100."
            ),
            "fortalezas": [],
            "recomendaciones": [
                "Ingresa una historia de usuario real que describa la necesidad del usuario.",
                "Evita combinaciones aleatorias de teclado (ej: asdasd, bvgñsaf).",
            ],
            "proveedor_usado": "filtro_seguridad_uts",
            "latencia_ms": int((time.time() - start_time) * 1000),
        }

    # Blindaje contra Prompt Injection y SQL Injection (en historia o en criterios)
    has_injection = (
        detect_prompt_injection(clean_story)
        or detect_sql_injection(clean_story)
        or any(detect_prompt_injection(c) or detect_sql_injection(c) for c in clean_criteria)
    )
    if has_injection:
        return {
            "score_global": 0,
            "banda": "Rechazada",
            "icono_banda": "❌",
            "scores_dimensiones": {
                "estructura": 0,
                "claridad": 0,
                "atomicidad": 0,
                "estimabilidad": 0,
                "criterios_ac": 0,
            },
            "analisis_cualitativo": (
                "⚠️ Bloqueo de Seguridad: Se detectaron patrones de inyección (SQL, Prompt Injection o etiquetas) "
                "en la historia o en los criterios de aceptación. "
                "La evaluación fue rechazada con calificación de 0 / 100 por políticas de seguridad OWASP."
            ),
            "fortalezas": [],
            "recomendaciones": [
                "Ingresa requerimientos funcionales y criterios BDD en lenguaje natural sin scripts ni comandos."
            ],
            "proveedor_usado": "filtro_seguridad_uts",
            "latencia_ms": int((time.time() - start_time) * 1000),
        }

    # Pre-evaluación determinística para tener diagnóstico exacto de Criterios BDD (Gherkin / Gibberish)
    from app.nlp.evaluator import evaluate

    pnl_result = await run_in_threadpool(evaluate, clean_story, clean_criteria)
    ac_details = pnl_result.get("analisis_criterios", [])
    completos_cnt = sum(1 for a in ac_details if a.get("estado") == "COMPLETO")
    incompletos_cnt = sum(1 for a in ac_details if a.get("estado") == "INCOMPLETO")
    no_gherkin_cnt = sum(1 for a in ac_details if a.get("estado") == "NO_GHERKIN")
    gibberish_crit_cnt = sum(1 for c in clean_criteria if is_gibberish_text(c)[0])

    if not clean_criteria:
        criterios_resumen_prompt = (
            "El usuario NO ingresó criterios de aceptación (0 criterios). "
            "Por tanto, 'criterios_ac' DEBE ser 0 y debes indicar en 'analisis_cualitativo' y 'recomendaciones' "
            "la falta de criterios en formato Gherkin BDD (Dado que / Cuando / Entonces)."
        )
    else:
        criterios_resumen_prompt = (
            f"Se recibieron {len(clean_criteria)} criterio(s) de aceptación: "
            f"{completos_cnt} en Gherkin COMPLETO, {incompletos_cnt} INCOMPLETO y {no_gherkin_cnt} NO_GHERKIN"
            + (
                f" ({gibberish_crit_cnt} con caracteres aleatorios sin sentido)."
                if gibberish_crit_cnt
                else "."
            )
            + f" Puntaje de referencia en rúbrica para 'criterios_ac': {int(pnl_result['scores_dimensiones'].get('criterios_ac', 0))}/100. "
            "Debes analizar explícitamente la calidad de estos criterios de aceptación en 'analisis_cualitativo', 'fortalezas' y 'recomendaciones'."
        )

    status = await get_assistant_status()
    if status["proveedor_activo"] == "gemini":
        crit_str = datos(clean_criteria)
        prompt = (
            "Eres un evaluador académico experto en calidad de software e ingeniería de requisitos ágiles (INVEST/BDD) "
            "de las Unidades Tecnológicas de Santander (UTS).\n"
            "Evalúa la siguiente Historia de Usuario y sus Criterios de Aceptación aplicando la Rúbrica de Calidad UTS "
            "basada en 5 dimensiones ponderadas:\n"
            "1. Estructura Canónica (20%): Como [rol], quiero [acción], para [beneficio].\n"
            "2. Claridad y Precisión (25%): Ausencia de términos vagos (rápido, fácil, etc.), pronombres ambiguos y dobles negaciones.\n"
            "3. Atomicidad (20%): Una sola funcionalidad, sin múltiples verbos coordinados ('y además').\n"
            "4. Estimabilidad (15%): Suficiente contexto técnico y sustantivos de dominio.\n"
            "5. Criterios de Aceptación (20%): Presencia y formato Gherkin BDD (Dado que / Cuando / Entonces) sin términos vagos ni texto aleatorio.\n\n"
            f"Historia:\n{dato(clean_story)}\n"
            f"Criterios de Aceptación:\n{crit_str}\n"
            f"Diagnóstico previo de Criterios BDD: {criterios_resumen_prompt}\n\n"
            "Responde ÚNICAMENTE en JSON con la siguiente estructura exacta:\n"
            "{\n"
            '  "score_global": 85,\n'
            '  "banda": "Aprobada",\n'
            '  "icono_banda": "✅",\n'
            '  "scores_dimensiones": {\n'
            '    "estructura": 90,\n'
            '    "claridad": 80,\n'
            '    "atomicidad": 100,\n'
            '    "estimabilidad": 85,\n'
            '    "criterios_ac": 70\n'
            "  },\n"
            '  "analisis_cualitativo": "Texto explicativo detallado del dictamen incluyendo el análisis de la historia y de sus criterios de aceptación...",\n'
            '  "fortalezas": ["Aspecto positivo 1", "Aspecto positivo 2"],\n'
            '  "recomendaciones": ["Recomendación 1", "Recomendación 2"]\n'
            "}\n"
            "Nota para la banda: score >= 80 es 'Aprobada' (✅), 60 a 79 es 'Requiere revisión' (🔶), menor a 60 es 'Rechazada' (❌)."
        )
        parsed = await call_gemini(prompt)
        if parsed and "score_global" in parsed and "scores_dimensiones" in parsed:
            raw_dims = parsed.get("scores_dimensiones")
            if not isinstance(raw_dims, dict):
                raw_dims = {}
            pnl_dims = pnl_result["scores_dimensiones"]
            # Cada puntaje de la IA se valida y no puede superar al motor de reglas en más de
            # MAX_VENTAJA_IA puntos: una historia manipulada no logra inflar su calificación.
            norm_dims = {
                d: puntaje_seguro(raw_dims.get(d), pnl_dims.get(d, 0))
                for d in ("estructura", "claridad", "atomicidad", "estimabilidad")
            }
            criterios_score = puntaje_seguro(
                raw_dims.get("criterios_ac", raw_dims.get("criterios")),
                pnl_dims.get("criterios_ac", 0),
            )
            if not clean_criteria:
                criterios_score = 0
            elif gibberish_crit_cnt > 0:
                criterios_score = min(criterios_score, int(pnl_dims.get("criterios_ac", 0)))
            norm_dims["criterios_ac"] = criterios_score
            score = int(
                round(
                    norm_dims["estructura"] * 0.20
                    + norm_dims["claridad"] * 0.25
                    + norm_dims["atomicidad"] * 0.20
                    + norm_dims["estimabilidad"] * 0.15
                    + norm_dims["criterios_ac"] * 0.20
                )
            )
            banda = (
                "Aprobada" if score >= 80 else ("Requiere revisión" if score >= 60 else "Rechazada")
            )
            icono = "✅" if score >= 80 else ("🔶" if score >= 60 else "❌")
            return {
                "score_global": score,
                "banda": banda,
                "icono_banda": icono,
                "scores_dimensiones": norm_dims,
                "analisis_cualitativo": texto_seguro(
                    parsed.get("analisis_cualitativo"), "Evaluación generada con IA."
                ),
                "fortalezas": lista_segura(parsed.get("fortalezas")),
                "recomendaciones": lista_segura(parsed.get("recomendaciones")),
                "proveedor_usado": f"gemini ({settings.GEMINI_MODEL})",
                "latencia_ms": int((time.time() - start_time) * 1000),
            }

    # Fallback determinístico con la rúbrica UTS
    score_pnl = int(round(pnl_result["score_global"]))
    banda_pnl = pnl_result["banda"]
    icono_pnl = pnl_result["icono_banda"]
    dims_pnl = {k: int(round(v)) for k, v in pnl_result["scores_dimensiones"].items()}

    fortalezas = []
    if dims_pnl.get("estructura", 0) >= 80:
        fortalezas.append("Cumple adecuadamente el triplete canónico Rol-Acción-Beneficio.")
    if dims_pnl.get("atomicidad", 0) >= 80:
        fortalezas.append(
            "Enfocada en una sola responsabilidad funcional (principio de Atomicidad)."
        )
    if dims_pnl.get("claridad", 0) >= 80:
        fortalezas.append("Redacción precisa sin ambigüedad excesiva ni términos vagos.")
    if dims_pnl.get("estimabilidad", 0) >= 80:
        fortalezas.append(
            "Contexto técnico claro y acotado para estimar el esfuerzo de desarrollo."
        )
    if dims_pnl.get("criterios_ac", 0) >= 80 and clean_criteria:
        fortalezas.append(
            f"Criterios de aceptación estructurados en formato Gherkin BDD ({completos_cnt}/{len(clean_criteria)} escenarios completos)."
        )

    # Priorizar hallazgos de la historia + asegurar que los hallazgos de criterios_ac siempre se incluyan
    hallazgos_all = pnl_result.get("hallazgos", [])
    hallazgos_crit = [h for h in hallazgos_all if h.get("dimension") == "criterios_ac"]
    hallazgos_otros = [h for h in hallazgos_all if h.get("dimension") != "criterios_ac"]

    recomendaciones = []
    for h in hallazgos_otros[:3]:
        recomendaciones.append(f"{h['dimension']}: {h['sugerencia']}")
    for h in hallazgos_crit[:2]:
        rec_text = f"criterios_ac: {h['mensaje']} {h['sugerencia']}"
        if rec_text not in recomendaciones:
            recomendaciones.append(rec_text)

    if not recomendaciones:
        recomendaciones.append(
            "La historia y sus criterios BDD cuentan con calidad sobresaliente para estimación y sprint."
        )

    if not clean_criteria:
        resumen_criterios_txt = (
            "Respecto a los Criterios de Aceptación (0/100): no se registraron criterios BDD; "
            "es indispensable definir al menos 2 escenarios Gherkin (Dado que / Cuando / Entonces)."
        )
    else:
        resumen_criterios_txt = (
            f"Respecto a los Criterios de Aceptación ({dims_pnl.get('criterios_ac', 0)}/100): "
            f"se analizaron {len(clean_criteria)} criterio(s) ({completos_cnt} Gherkin completo, "
            f"{incompletos_cnt} incompleto, {no_gherkin_cnt} sin formato Gherkin"
            + (
                f", {gibberish_crit_cnt} con texto aleatorio sin sentido"
                if gibberish_crit_cnt
                else ""
            )
            + ")."
        )

    return {
        "score_global": score_pnl,
        "banda": banda_pnl,
        "icono_banda": icono_pnl,
        "scores_dimensiones": dims_pnl,
        "analisis_cualitativo": (
            f"Evaluación asistida determinística UTS: Puntuación global de {score_pnl}/100 ({banda_pnl}). "
            f"Se identificaron {len(hallazgos_all)} hallazgo(s) en la rúbrica INVEST. "
            f"{resumen_criterios_txt}"
        ),
        "fortalezas": fortalezas or ["Estructura base legible para refinamiento"],
        "recomendaciones": recomendaciones,
        "proveedor_usado": "heuristico_uts",
        "latencia_ms": int((time.time() - start_time) * 1000),
    }


async def assist_story_construction(
    role: str = "",
    action: str = "",
    benefit: str = "",
    idea_previa: str = "",
) -> dict[str, Any]:
    """
    Co-piloto de construcción de historias: toma fragmentos o ideas en borrador
    y genera una historia canónica óptima con criterios BDD y guía pedagógica.
    """
    start_time = time.time()
    clean_role = sanitize_text(role)
    clean_action = sanitize_text(action)
    clean_benefit = sanitize_text(benefit)
    clean_idea = sanitize_text(idea_previa)

    # Blindaje contra Gibberish / caracteres aleatorios en los fragmentos
    for field_name, val in [
        ("rol", clean_role),
        ("acción", clean_action),
        ("beneficio", clean_benefit),
        ("idea previa", clean_idea),
    ]:
        if val and len(val) >= 3:
            is_gib, reason = is_gibberish_text(val)
            if is_gib:
                return {
                    "historia_sugerida": "",
                    "rol": "",
                    "accion": "",
                    "beneficio": "",
                    "criterios_sugeridos": [],
                    "consejo_pedagogico": f"⚠️ El campo '{field_name}' contiene caracteres aleatorios ({reason}). Por favor ingresa texto comprensible.",
                    "proveedor_usado": "filtro_seguridad_uts",
                    "latencia_ms": int((time.time() - start_time) * 1000),
                }

    status = await get_assistant_status()
    if status["proveedor_activo"] == "gemini":
        prompt = (
            "Eres un tutor y co-piloto ágil en calidad de software de las Unidades Tecnológicas de Santander (UTS).\n"
            "Ayuda al estudiante a CONSTRUIR una Historia de Usuario impecable (estándar Connextra e INVEST) "
            "a partir de las ideas o fragmentos que proporcionó:\n"
            f"- Rol propuesto:\n{dato(clean_role)}\n"
            f"- Acción propuesta:\n{dato(clean_action)}\n"
            f"- Beneficio propuesto:\n{dato(clean_benefit)}\n"
            f"- Idea previa / borrador:\n{dato(clean_idea)}\n\n"
            "Responde ÚNICAMENTE en JSON con la siguiente estructura:\n"
            "{\n"
            '  "historia_sugerida": "Como [rol], quiero [acción], para [beneficio].",\n'
            '  "rol": "...",\n'
            '  "accion": "...",\n'
            '  "beneficio": "...",\n'
            '  "criterios_sugeridos": ["Dado que...", "Dado que..."],\n'
            '  "consejo_pedagogico": "Consejo conciso de redacción ágil..."\n'
            "}"
        )
        parsed = await call_gemini(prompt)
        if parsed and "historia_sugerida" in parsed:
            return {
                "historia_sugerida": texto_seguro(parsed["historia_sugerida"], clean_idea),
                "rol": texto_seguro(parsed.get("rol"), clean_role or "usuario"),
                "accion": texto_seguro(parsed.get("accion"), clean_action or "realizar la acción"),
                "beneficio": texto_seguro(
                    parsed.get("beneficio"), clean_benefit or "obtener el beneficio"
                ),
                "criterios_sugeridos": lista_segura(parsed.get("criterios_sugeridos")),
                "consejo_pedagogico": texto_seguro(
                    parsed.get("consejo_pedagogico"),
                    "Recuerda formular la acción con verbo en infinitivo.",
                ),
                "proveedor_usado": f"gemini ({settings.GEMINI_MODEL})",
                "latencia_ms": int((time.time() - start_time) * 1000),
            }

    # Fallback heurístico
    base_text = (
        clean_idea
        or f"Como {clean_role or 'estudiante'}, quiero {clean_action or 'gestionar la funcionalidad'} para {clean_benefit or 'cumplir con el objetivo'}."
    )
    heur = heuristic_improve_story(base_text)
    crit = heuristic_generate_criteria(heur["historia_reescrita"], count=2)

    return {
        "historia_sugerida": heur["historia_reescrita"],
        "rol": heur.get("rol", clean_role or "estudiante"),
        "accion": heur.get("accion", clean_action or "gestionar la funcionalidad"),
        "beneficio": heur.get("beneficio", clean_benefit or "agilizar el proceso"),
        "criterios_sugeridos": crit,
        "consejo_pedagogico": "Asegúrate de que el beneficio aporte valor claro al usuario final o al negocio.",
        "proveedor_usado": "heuristico_uts",
        "latencia_ms": int((time.time() - start_time) * 1000),
    }
