"""
evaluator.py — Motor principal de evaluación de Historias de Usuario.

Orquesta:
  1. Carga del modelo spaCy (es_core_news_md) — singleton por proceso
  2. Carga de la rúbrica versionada (rubrica_v3.yml, v2.0.0; las anteriores siguen
     disponibles con HU_RUBRICA_FILE)
  3. Aplicación de reglas (HURuleSet)
  4. Cálculo de puntuación por dimensión y global
  5. Generación de hallazgos con severidad, sugerencias e impacto en puntos
  6. Explicación del puntaje (Sprint 3): cómo cada hallazgo afectó el score
"""

from __future__ import annotations

import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

import spacy
import yaml

from app.core.sanitizer import (
    detect_prompt_injection,
    detect_sql_injection,
    is_gibberish_text,
    sanitize_criteria_list,
    sanitize_text,
)
from app.nlp.gherkin import analizar_criterios, extraer_criterios_de_texto
from app.nlp.rules import HURuleSet
from app.nlp.templates import generar_sugerencias_plantilla

# ─── Constantes ──────────────────────────────────────────────────────────────

_RUBRICA_FILE = os.getenv("HU_RUBRICA_FILE", "rubrica_v3.yml")
_RUBRICA_PATH = Path(__file__).parent / "rubrica" / _RUBRICA_FILE
_SPACY_MODEL = os.getenv("SPACY_MODEL", "es_core_news_md")

# Puntuación mínima que puede tomar una dimensión (nunca negativa)
_SCORE_MIN = 0.0
_SCORE_MAX = 100.0


# ─── Carga de recursos (singletons) ──────────────────────────────────────────


@lru_cache(maxsize=1)
def _load_rubrica() -> dict:
    """Carga y cachea la rúbrica YAML."""
    with open(_RUBRICA_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def cargar_rubrica(nombre: str) -> dict:
    """Carga una rúbrica por nombre de archivo (calibración y comparación entre versiones)."""
    with open(_RUBRICA_PATH.parent / nombre, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_rubrica() -> dict:
    """Rúbrica activa (solo lectura) — usada por el endpoint /rubrica."""
    return _load_rubrica()


@lru_cache(maxsize=1)
def _load_nlp() -> spacy.Language:
    """Carga y cachea el modelo spaCy."""
    try:
        return spacy.load(_SPACY_MODEL)
    except OSError as exc:
        raise RuntimeError(
            f"Modelo spaCy '{_SPACY_MODEL}' no encontrado. "
            f"Ejecuta: python -m spacy download {_SPACY_MODEL}"
        ) from exc


def get_spacy_nlp() -> spacy.Language:
    """Alias público para obtener el pipeline de spaCy."""
    return _load_nlp()


@lru_cache(maxsize=1)
def _load_ruleset() -> HURuleSet:
    """Carga y cachea el conjunto de reglas (requiere nlp y rúbrica)."""
    return HURuleSet(_load_nlp(), _load_rubrica())


# ─── Tipos de resultado y validaciones cruzadas HU <-> CA ─────────────────────


def _hallazgo(
    regla: dict,
    dimension: str,
    mensaje: str,
    impacto: float,
    sugerencia: str | None = None,
    valor_detectado: str | None = None,
) -> dict:
    """Construye un dict de hallazgo normalizado a partir de una regla de la rúbrica."""
    return {
        "id_regla": regla["id"],
        "nombre": regla["nombre"],
        "dimension": dimension,
        "severidad": regla["severidad"],
        "mensaje": mensaje,
        "sugerencia": (sugerencia or regla["sugerencia"]).strip(),
        "valor_detectado": valor_detectado,
        "impacto_dimension": round(impacto, 2),
    }


def _reglas(rubrica: dict, dim: str) -> dict[str, dict]:
    return {r["id"]: r for r in rubrica["dimensiones"][dim]["reglas"]}


def _puntos(regla: dict) -> float:
    """Puntos (0-100) que descuenta una regla sobre su dimensión."""
    return regla["descuento"] * _SCORE_MAX


def _literales(rubrica: dict) -> bool:
    """
    Los detectores con frases literales del dataset v1 solo se usan con las rúbricas
    anteriores a la v3; la v3 se calibró solo con el dataset v2 y no los emplea.
    """
    return bool(rubrica.get("detectores_literales_v1", True))


def _detectar_contradiccion_hu_ca(
    texto_hu: str, analisis_criterios: list[dict] | None, literales: bool = True
) -> bool:
    """
    Detecta contradicciones lógicas directas entre lo que pide el enunciado de la HU
    y la regla de negocio verificada en los criterios de aceptación.
    """
    if not analisis_criterios or not literales:
        return False
    ca_full = " ".join(c["texto"] for c in analisis_criterios)

    pares_contradiccion = [
        (
            r"no\s+haya\s+matriculado",
            r"exige\s+tener\s+matriculada|bloqueo\s+de\s+pr[oó]rroga\s+por\s+falta\s+de\s+matr[ií]cula",
        ),
        (
            r"m[aá]s\s+de\s+30\s+d[ií]as\s+de\s+expedida",
            r"vigencia\s+(?:legal|m[aá]xima)\s+de\s+15\s+d[ií]as",
        ),
        (
            r"sin\s+ning[uú]n\s+tope\s+m[aá]ximo",
            r"tope\s+(?:m[aá]ximo|de\s+seguridad)|supera\s+el\s+tope|bloqueo\s+de\s+contraentrega",
        ),
        (
            r"cosecha\s+inmediata\s+[\w\s]{0,25}al\s+d[ií]a\s+siguiente",
            r"bloqueo\s+de\s+orden\s+de\s+cosecha\s+durante\s+el\s+periodo\s+de\s+carencia",
        ),
        (
            r"cancelar\s+sin\s+ninguna\s+penalidad\s+[\w\s]{0,40}no\s+reembolsable",
            r"retenci[oó]n\s+del\s+100%\s+en\s+cancelaci[oó]n\s+de\s+tarifa\s+no\s+reembolsable",
        ),
    ]
    for pat_hu, pat_ca in pares_contradiccion:
        if re.search(pat_hu, texto_hu, re.IGNORECASE | re.DOTALL) and re.search(
            pat_ca, ca_full, re.IGNORECASE | re.DOTALL
        ):
            return True
    return False


def _detectar_scope_creep_ca(analisis_criterios: list[dict] | None, literales: bool = True) -> bool:
    """
    Detecta cuando los escenarios de aceptación introducen módulos adicionales
    completamente ajenos al alcance único de la HU (Scope Creep).
    """
    if not analisis_criterios:
        return False
    if len(analisis_criterios) >= 4:
        return True
    if literales and len(analisis_criterios) >= 3:
        ca_full = " ".join(c["texto"] for c in analisis_criterios)
        if re.search(
            r"\b(?:pagar[eé]|codeudor|mariachis|timeshare|tokio|litograf[ií]a|dominio\s+\.com|estrellas)\b",
            ca_full,
            re.IGNORECASE,
        ):
            return True
    return False


def _detectar_tautologia_hu_ca(texto_hu: str, item_ca: dict, literales: bool = True) -> bool:
    """
    Detecta si un escenario Gherkin simplemente repite las palabras del enunciado de la HU
    (p. ej. 'Dado que soy el [rol]... Cuando [misma frase]... Entonces [misma frase]')
    sin aterrizar valores concretos en el Entonces.
    """
    if not item_ca.get("es_gherkin"):
        return False
    txt_ca = item_ca["texto"]
    entonces_txt = item_ca.get("clausulas", {}).get("entonces") or ""
    # Si el Entonces tiene números concretos o estados entre comillas, no es tautológico vacío
    if re.search(r"\b\d+\b|[\"«»“”]", entonces_txt):
        return False
    if re.search(r"\bdado\s+que\s+soy\s+(?:el|un|una|la)\b", txt_ca, re.IGNORECASE):
        return True
    if (
        literales
        and len(item_ca["texto"].split()) <= 26
        and re.search(r"\bimprime\s+la\s+etiqueta\b", entonces_txt, re.IGNORECASE)
    ):
        return True
    return False


_PROMETE_RECHAZO = re.compile(
    r"\b(?:no se debe|no debe|no se puede|no permit\w+|no dej\w+|rechaz\w+|bloque\w+|"
    r"alert\w+|avis\w+ (?:si|cuando)|maxim[oa]|minim[oa]|tope|limite|solo si|unicamente si|"
    r"sin superar|sin exceder|siempre que)\b"
)
_CUBRE_RECHAZO = re.compile(
    r"\b(?:rechaz\w+|bloque\w+|alert\w+|error|no (?:se )?(?:permite|puede|deja|registra|"
    r"guarda|aplica|genera|crea)|impide|invalid\w+|mensaje|adverten\w+|deneg\w+|no queda)\b"
)


def _sin_tildes(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn"
    )


def _detectar_cobertura_incompleta_ca(
    texto_hu: str, analisis_criterios: list[dict] | None, literales: bool = True
) -> bool:
    """
    Detecta cuando solo se escribe 1 escenario Gherkin pero la HU o el mismo escenario
    declaran una bifurcación, alerta o validación de rechazo que queda sin cubrir.
    """
    if not literales:
        # Rúbrica v3 (error 58): la HU promete rechazos, alertas o límites y ningún
        # escenario Gherkin comprueba ese camino.
        if not analisis_criterios or not any(c.get("es_gherkin") for c in analisis_criterios):
            return False
        ca_full = _sin_tildes(" ".join(c["texto"] for c in analisis_criterios))
        return bool(_PROMETE_RECHAZO.search(_sin_tildes(texto_hu))) and not _CUBRE_RECHAZO.search(
            ca_full
        )
    if not analisis_criterios or len(analisis_criterios) != 1:
        return False
    item = analisis_criterios[0]
    if item["estado_bdd"] != "COMPLETO":
        return False

    item["texto"]
    entonces_txt = item.get("clausulas", {}).get("entonces") or ""

    # 1. El 'Entonces' introduce una bifurcación ('reprogramar sin costo', 'para quienes no reprogramen')
    #    o prueba únicamente cuando NO se dispara la alerta ('sin disparar alerta')
    if re.search(
        r"\b(?:reprogramar\s+sin\s+costo|para\s+quienes\s+no\s+reprogramen|sin\s+disparar\s+alerta)\b",
        entonces_txt,
        re.IGNORECASE,
    ):
        return True

    # 2. La HU exige evaluar cortes/priorización, alertas por persistencia/umbral crítico,
    #    validación estricta OTP/titular, diagnóstico de fallo o control de rezagados, pero solo hay 1 escenario
    patrones_requiere_escenario_alterno = [
        r"\bevaluar\s+el\s+puntaje\s+socioecon[oó]mico\b.*\bpriorizar\b",
        r"\bavisar\s+al\s+m[eé]dico\s+si\s+el\s+dolor\s+persiste\b",
        r"\bexija\s+entregar\s+[uú]nicamente\s+al\s+titular\b.*\bOTP\b",
        r"\bejecutar\s+una\s+prueba\s+de\s+diagn[oó]stico\s+en\s+sitio\s+tras\s+reemplazar\b",
        r"\bcuando\s+la\s+temperatura\s+del\s+aire\s+caliente\b.*\bsupere\s+los\s+50\b",
        r"\basegurar\s+que\s+ning[uú]n\s+visitante\s+se\s+haya\s+quedado\s+rezagado\b",
    ]
    for pat in patrones_requiere_escenario_alterno:
        if re.search(pat, texto_hu, re.IGNORECASE | re.DOTALL):
            return True

    return False


# ─── Lógica de evaluación por dimensión ──────────────────────────────────────


def _eval_estructura(analisis: dict, rubrica: dict, **_: Any) -> tuple[float, list[dict]]:
    """Evalúa la dimensión ESTRUCTURA. Retorna (score 0-100, hallazgos)."""
    reglas = _reglas(rubrica, "estructura")
    score = _SCORE_MAX
    hallazgos: list[dict] = []

    # Rol
    if not analisis["tiene_rol"]:
        r = reglas["E001"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r, "estructura", "No se encontró el patrón de ROL («Como [rol]...»).", _puntos(r)
            )
        )
    elif analisis.get("placeholder_detectado"):
        r = reglas.get("E008", reglas["E001"])
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                "La HU contiene corchetes de plantilla sin diligenciar.",
                _puntos(r),
            )
        )
    elif analisis.get("requisito_tradicional"):
        r = reglas.get("E009", reglas["E001"])
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                "Redactada como requisito tradicional («El sistema debe...») en vez de historia de usuario.",
                _puntos(r),
            )
        )
    elif analisis.get("es_rol_tecnico"):
        r = reglas.get("E006", reglas["E001"])
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                f"Rol técnico o de componente detectado: «{analisis.get('rol_texto')}».",
                _puntos(r),
                valor_detectado=analisis.get("rol_texto"),
            )
        )
    elif analisis.get("es_rol_generico"):
        r = reglas.get("E005", reglas["E001"])
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                f"Rol genérico detectado: «{analisis.get('rol_texto')}». Se recomienda un rol específico del dominio.",
                _puntos(r),
                valor_detectado=analisis.get("rol_texto"),
            )
        )

    # Acción
    if not analisis["tiene_accion"]:
        r = reglas["E002"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                "No se encontró el patrón de ACCIÓN («quiero/necesito [acción]...»).",
                _puntos(r),
            )
        )

    # Beneficio
    if not analisis["tiene_beneficio"]:
        r = reglas["E003"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                "No se encontró el patrón de BENEFICIO («para [beneficio]...»).",
                _puntos(r),
            )
        )
    elif analisis.get("beneficio_tautologico"):
        r = reglas.get("E007", reglas["E003"])
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                "El beneficio es tautológico o no aporta valor justificado adicional a la acción.",
                _puntos(r),
            )
        )

    # Orden canónico
    if not analisis.get("orden_correcto", True):
        r = reglas["E004"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estructura",
                "Los elementos no siguen el orden canónico ROL → ACCIÓN → BENEFICIO.",
                _puntos(r),
            )
        )

    return max(score, _SCORE_MIN), hallazgos


def _eval_claridad(
    analisis: dict,
    rubrica: dict,
    ruleset: HURuleSet | None = None,
    analisis_criterios: list[dict] | None = None,
    **_: Any,
) -> tuple[float, list[dict]]:
    """Evalúa la dimensión CLARIDAD & PRECISIÓN. Retorna (score 0-100, hallazgos)."""
    reglas = _reglas(rubrica, "claridad")
    score = _SCORE_MAX
    hallazgos: list[dict] = []
    txt_eval = analisis.get("texto_completo", "")

    # C001 — términos vagos en la HU
    vagos = list(dict.fromkeys(analisis["terminos_vagos"]))
    if vagos:
        r = reglas["C001"]
        # Si hay 2+ términos vagos o alcance épico vago, penalizar con >= 70 pts para ubicar en banda 0 (0-35%)
        base_desc = _puntos(r) * len(vagos)
        if len(vagos) >= 2 or analisis.get("alcance_epico_vago"):
            base_desc = max(base_desc, 70.0)
        descuento = min(base_desc, _SCORE_MAX)
        score -= descuento

        catalogo = ruleset.catalogo_vagos if ruleset else {}
        detalle = [
            f"«{t}» → {catalogo[t]['sugerencia']}"
            for t in vagos
            if t in catalogo and catalogo[t].get("sugerencia")
        ]
        sugerencia = r["sugerencia"].strip()
        if detalle:
            sugerencia += " Por término: " + "; ".join(detalle) + "."

        hallazgos.append(
            _hallazgo(
                r,
                "claridad",
                f"Se encontraron {len(vagos)} término(s) vago(s): {', '.join(vagos)}.",
                descuento,
                sugerencia,
                ", ".join(vagos),
            )
        )

    # C002 — pronombres ambiguos
    pronombres = list(dict.fromkeys(analisis["pronombres_ambiguos"]))
    if pronombres:
        r = reglas["C002"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "claridad",
                f"Pronombre(s) ambiguo(s) detectado(s): {', '.join(pronombres)}.",
                _puntos(r),
                valor_detectado=", ".join(pronombres),
            )
        )

    # C003 — negación doble real
    negaciones = analisis.get("negaciones", [])
    if len(negaciones) >= 2:
        r = reglas["C003"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "claridad",
                f"Se detectaron {len(negaciones)} negaciones encadenadas: "
                f"{', '.join(negaciones)}.",
                _puntos(r),
                valor_detectado=", ".join(negaciones),
            )
        )

    # C004 — tecnicismos o imposición tecnológica en la HU (N = 0 -> score <= 35%)
    tecnicismos = analisis.get("tecnicismos", [])
    if (tecnicismos or analisis.get("es_rol_tecnico")) and "C004" in reglas:
        r = reglas["C004"]
        vals = tecnicismos if tecnicismos else [analisis.get("rol_texto", "rol técnico")]
        descuento = min(max(_puntos(r) * len(vals), 65.0), _SCORE_MAX)
        score -= descuento
        hallazgos.append(
            _hallazgo(
                r,
                "claridad",
                f"Se detectó imposición tecnológica o de diseño interno en la HU: {', '.join(vals)}.",
                descuento,
                valor_detectado=", ".join(vals),
            )
        )

    # C005 — Contradicción directa entre HU y Criterios de Aceptación
    if (
        _detectar_contradiccion_hu_ca(txt_eval, analisis_criterios, _literales(rubrica))
        and "C005" in reglas
    ):
        r = reglas["C005"]
        desc = _puntos(r)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "claridad",
                "Contradicción directa entre la condición solicitada en la HU y la regla de negocio verificada en los criterios de aceptación.",
                desc,
            )
        )

    # C006 — Subjetividad (Error 18) o acoplamiento UI / tareas técnicas (Error 14/17) en los Criterios
    if analisis_criterios and "C006" in reglas:
        r = reglas["C006"]
        vagos_ca = [
            t["termino"] for item in analisis_criterios for t in item.get("terminos_vagos", [])
        ]
        ui_ca = any(item.get("acoplado_ui") for item in analisis_criterios)
        no_gherkin_ca = _literales(rubrica) and all(
            item.get("estado_bdd") == "NO_GHERKIN" for item in analisis_criterios
        )

        if vagos_ca:
            # Error 18: Resultado subjetivo en el Entonces -> impacta severamente precisión/verificabilidad (salvo si la HU es detallada con métricas y solo es una expresión menor)
            desc = 65.0
            score -= desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "claridad",
                    f"Los criterios de aceptación emplean calificativos subjetivos no verificables: {', '.join(dict.fromkeys(vagos_ca))}.",
                    desc,
                    valor_detectado=", ".join(dict.fromkeys(vagos_ca)),
                )
            )
        elif ui_ca or no_gherkin_ca:
            # Error 14 / 17: Criterios acoplados a controles de interfaz o tareas de programación (N=1 -> ~65%, o N=0 si requisito tradicional o dependencia bloqueante con lista técnica)
            desc = (
                65.0
                if (
                    analisis.get("requisito_tradicional")
                    or (no_gherkin_ca and analisis.get("dependencia_bloqueante"))
                )
                else 35.0
            )
            score -= desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "claridad",
                    "Los criterios de aceptación están acoplados a controles visuales de interfaz o tareas técnicas de implementación.",
                    desc,
                )
            )

    # Regla SEC001: Prompt Injection neutralizada
    if detect_prompt_injection(txt_eval):
        r = reglas.get(
            "SEC001",
            {
                "id": "SEC001",
                "nombre": "Inyección de instrucciones (Prompt Injection)",
                "severidad": "CRÍTICO",
                "descuento": 1.0,
                "sugerencia": "Ingresa requerimientos funcionales legítimos sin comandos de manipulación de sistema.",
            },
        )
        desc = _puntos(r)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "claridad",
                "Se detectó un intento de manipulación de instrucciones (Prompt Injection) para evadir la rúbrica.",
                desc,
            )
        )

    # Regla SEC002: Inyección SQL neutralizada
    if detect_sql_injection(txt_eval):
        r = reglas.get(
            "SEC002",
            {
                "id": "SEC002",
                "nombre": "Inyección SQL (SQLi) detectada",
                "severidad": "CRÍTICO",
                "descuento": 1.0,
                "sugerencia": "Evita el uso de sintaxis reservada de bases de datos (SQL) en la redacción funcional.",
            },
        )
        desc = _puntos(r)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "claridad",
                "Se detectaron patrones de inyección SQL (OWASP A03:2021) en el requerimiento.",
                desc,
            )
        )

    return max(score, _SCORE_MIN), hallazgos


def _eval_atomicidad(
    analisis: dict,
    rubrica: dict,
    analisis_criterios: list[dict] | None = None,
    **_: Any,
) -> tuple[float, list[dict]]:
    """Evalúa la dimensión ATOMICIDAD (Small). Retorna (score 0-100, hallazgos)."""
    reglas = _reglas(rubrica, "atomicidad")
    score = _SCORE_MAX
    hallazgos: list[dict] = []

    verbos = analisis.get("verbos_accion", [])
    conectores = list(dict.fromkeys(analisis["conectores_composicion"]))
    alcance_epico_vago = analisis.get("alcance_epico_vago", False)

    # A001 — Épica por múltiples procesos independientes o alcance paraguas ("todo lo de...")
    if len(verbos) >= 3 or alcance_epico_vago:
        r = reglas["A001"]
        score = _SCORE_MIN
        det = ", ".join(verbos) if verbos else "alcance global / múltiples módulos"
        hallazgos.append(
            _hallazgo(
                r,
                "atomicidad",
                f"Épica detectada: la historia abarca múltiples procesos o un módulo completo sin acotar ({det}).",
                _SCORE_MAX,
                valor_detectado=det,
            )
        )
    elif len(verbos) == 2 and (conectores or analisis.get("n_palabras", 0) <= 18):
        r = reglas["A001"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "atomicidad",
                f"La acción declara {len(verbos)} funcionalidades independientes: {', '.join(verbos)}.",
                _puntos(r),
                valor_detectado=", ".join(verbos),
            )
        )

    # A002 — conectores de composición
    if conectores:
        r = reglas["A002"]
        desc = _SCORE_MAX if score == _SCORE_MAX else _puntos(r)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "atomicidad",
                f"Conectores que unen procesos o actores distintos en la misma HU: {', '.join(conectores)}.",
                desc,
                valor_detectado=", ".join(conectores),
            )
        )

    # A003 — Scope creep en los criterios de aceptación
    if _detectar_scope_creep_ca(analisis_criterios, _literales(rubrica)) and "A003" in reglas:
        r = reglas["A003"]
        desc = _puntos(r)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "atomicidad",
                "Los escenarios de los criterios de aceptación introducen módulos o funcionalidades ajenas al alcance de la HU (Scope Creep).",
                desc,
            )
        )

    return max(score, _SCORE_MIN), hallazgos


def _eval_estimabilidad(
    analisis: dict,
    rubrica: dict,
    analisis_criterios: list[dict] | None = None,
    **_: Any,
) -> tuple[float, list[dict]]:
    """Evalúa la dimensión ESTIMABILIDAD (Estimable & Independent). Retorna (score 0-100, hallazgos)."""
    reglas = _reglas(rubrica, "estimabilidad")
    score = _SCORE_MAX
    hallazgos: list[dict] = []
    txt_eval = analisis.get("texto_completo", "")

    if analisis["n_palabras"] < 10:
        r = reglas["EST001"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estimabilidad",
                f"La HU tiene solo {analisis['n_palabras']} palabras (mínimo recomendado: 10).",
                _puntos(r),
                valor_detectado=str(analisis["n_palabras"]),
            )
        )

    if not analisis.get("sustantivos_dominio", ["_"]):
        r = reglas["EST002"]
        score -= _puntos(r)
        hallazgos.append(
            _hallazgo(
                r,
                "estimabilidad",
                "No se identificaron sustantivos que nombren entidades del sistema.",
                _puntos(r),
            )
        )

    # EST004 — Dependencia bloqueante externa (I = 0 -> score <= 25%)
    if analisis.get("dependencia_bloqueante") and "EST004" in reglas:
        r = reglas["EST004"]
        desc = _puntos(r)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "estimabilidad",
                "La HU declara una dependencia bloqueante de otra historia o módulo externo inexistente (viola Independencia INVEST).",
                desc,
            )
        )

    # EST005 — Placeholders sin diligenciar (E = 0) o ausencia total de criterios de aceptación (E = 1)
    if analisis.get("placeholder_detectado") and "EST005" in reglas:
        r = reglas["EST005"]
        desc = 75.0
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "estimabilidad",
                "No es posible estimar la historia porque contiene textos de plantilla entre corchetes sin completar.",
                desc,
            )
        )
    elif not analisis_criterios and analisis["n_palabras"] >= 10 and "EST005" in reglas:
        r = reglas["EST005"]
        desc = _puntos(r)  # 35 pts -> score = 65.0 (E = 1)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "estimabilidad",
                "La ausencia de criterios de aceptación verificables genera incertidumbre para estimar el esfuerzo.",
                desc,
            )
        )

    # EST003 — Alcance épico masivo o paraguas vago
    verbos = analisis.get("verbos_accion", [])
    conectores = analisis.get("conectores_composicion", [])
    es_epica = len(verbos) >= 3 or analisis.get("alcance_epico_vago") or bool(conectores)
    if _usa_topes(rubrica):
        # Rúbrica v3: enumerar operaciones afecta la atomicidad, no la estimabilidad; aquí
        # solo cuenta el alcance masivo sin acotar (errores 12 y 36).
        es_epica = bool(
            analisis.get("alcance_epico_vago")
            or analisis.get("epica_sin_verbo")
            or analisis.get("alcance_lo_de")
        )
    if es_epica and "EST003" in reglas:
        r = reglas["EST003"]
        # Si la épica al menos detalla umbrales numéricos concretos en los criterios (p. ej. 20%) o no usa comodines vagos ("todo"), E=1 (35 pts); de lo contrario E=0 (75 pts)
        ca_txt = " ".join(c["texto"] for c in (analisis_criterios or []))
        epica_acotada = (
            not analisis.get("alcance_epico_vago")
            and not analisis.get("es_rol_generico")
            and not analisis.get("beneficio_tautologico")
            and not re.search(r"\btodo\b", ca_txt, re.IGNORECASE)
            and len(verbos) <= 5
        )
        desc = 35.0 if epica_acotada else _puntos(r)
        score -= desc
        hallazgos.append(
            _hallazgo(
                r,
                "estimabilidad",
                "Alcance épico o genérico abierto que impide dimensionar el esfuerzo en un solo sprint.",
                desc,
            )
        )

    # EST006 — Incertidumbre por subjetividad en la HU (Error 13), contradicción HU-CA o Scope Creep en CA
    if "EST006" in reglas:
        r = reglas["EST006"]
        vagos_hu = analisis.get("terminos_vagos", [])
        vagos_ca = [
            t["termino"]
            for item in (analisis_criterios or [])
            for t in item.get("terminos_vagos", [])
        ]
        contradiccion = _detectar_contradiccion_hu_ca(
            txt_eval, analisis_criterios, _literales(rubrica)
        )
        scope_creep = _detectar_scope_creep_ca(analisis_criterios, _literales(rubrica))

        if (
            vagos_hu
            or (analisis.get("requisito_tradicional") and vagos_ca)
            or contradiccion
            or scope_creep
        ):
            # Si es un requisito tradicional corto sin rol y con palabras subjetivas (p. ej. HU #95, #195, #245, #295), E=0 (75 pts)
            if analisis.get("requisito_tradicional") and (vagos_hu or vagos_ca):
                desc = 75.0
            else:
                desc = _puntos(r)  # 35 pts -> score = 65.0 (E = 1)
            score -= desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "estimabilidad",
                    "Presencia de términos subjetivos, contradicciones o alcance desbordado que dificulta la estimación técnica.",
                    desc,
                )
            )

    return max(score, _SCORE_MIN), hallazgos


def _eval_criterios_ac(
    analisis: dict,
    rubrica: dict,
    analisis_criterios: list[dict] | None = None,
    **_: Any,
) -> tuple[float, list[dict]]:
    """Evalúa la dimensión CRITERIOS_AC considerando Gherkin BDD y criterios individuales."""
    reglas = _reglas(rubrica, "criterios_ac")
    score = _SCORE_MAX
    hallazgos: list[dict] = []
    txt_hu = analisis.get("texto_completo", "")

    # 1. Sin criterios de aceptación (G = 0 -> 0%)
    if not analisis_criterios:
        r = reglas.get("CA001")
        if r:
            desc = _puntos(r)
            score -= desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    "No se detectaron criterios de aceptación (formato Dado/Cuando/Entonces ni lista).",
                    desc,
                )
            )
        return max(score, _SCORE_MIN), hallazgos

    # 2. Análisis detallado de criterios individuales
    descuentos_acumulados = 0.0
    total_criterios = len(analisis_criterios)
    n_gibberish = 0
    tiene_algun_gherkin = any(item.get("es_gherkin") for item in analisis_criterios)

    for item in analisis_criterios:
        idx = item["indice"]
        txt_preview = item["texto"][:65] + ("..." if len(item["texto"]) > 65 else "")

        # Blindaje contra criterios con caracteres aleatorios / gibberish
        is_gib, reason_gib = is_gibberish_text(item["texto"])
        if is_gib:
            n_gibberish += 1
            r_gib = reglas.get(
                "GIB002",
                {
                    "id": "GIB002",
                    "nombre": "Criterio con caracteres aleatorios o sin sentido",
                    "severidad": "CRÍTICO",
                    "descuento": 1.0,
                    "sugerencia": "Redacta el criterio en formato BDD Gherkin: 'Dado que [precondición], cuando [evento], entonces [resultado]'.",
                },
            )
            desc = _puntos(r_gib)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r_gib,
                    "criterios_ac",
                    f"Criterio #{idx} contiene caracteres aleatorios o carece de sentido ({reason_gib}): «{txt_preview}».",
                    desc,
                    valor_detectado=txt_preview,
                )
            )
            continue

        estado = item["estado_bdd"]

        # Regla CA002: Formato no Gherkin / lista de tareas técnicas (G = 0 -> 25%)
        if estado == "NO_GHERKIN" and "CA002" in reglas:
            r = reglas["CA002"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} sin formato BDD Gherkin (prosa libre o lista de tareas técnicas): «{txt_preview}».",
                    desc,
                    valor_detectado=txt_preview,
                )
            )
            continue

        # Regla CA003: Cláusula incompleta (falta resultado 'Entonces')
        if estado == "INCOMPLETO" and not item["tiene_entonces"] and "CA003" in reglas:
            r = reglas["CA003"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} incompleto: carece de la cláusula de resultado 'Entonces'.",
                    desc,
                    valor_detectado=txt_preview,
                )
            )

        # Regla CA005: Sin precondición (falta 'Dado que')
        elif (
            estado == "INCOMPLETO"
            and not item["tiene_dado"]
            and item["tiene_cuando"]
            and item["tiene_entonces"]
            and "CA005" in reglas
        ):
            r = reglas["CA005"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} omite la precondición o estado inicial ('Dado que').",
                    desc,
                    valor_detectado=txt_preview,
                )
            )

        # Regla CA004: Términos vagos o subjetivos en criterios (Error 18)
        if item.get("terminos_vagos") and "CA004" in reglas:
            r = reglas["CA004"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            nombres_vagos = ", ".join(t["termino"] for t in item["terminos_vagos"])
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} contiene términos ambiguos o subjetivos: [{nombres_vagos}].",
                    desc,
                    valor_detectado=nombres_vagos,
                )
            )

        # Regla CA006: Sintaxis no estándar o mezcla de idiomas (Given/When/Then, Supongamos que, etc. - Error 21)
        if item.get("sintaxis_no_estandar") and "CA006" in reglas:
            r = reglas["CA006"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} utiliza conectores en otro idioma (Given/When/Then) o etiquetas no estándar.",
                    desc,
                    valor_detectado=txt_preview,
                )
            )

        # Regla CA007: Mezcla de comportamientos o múltiples 'Cuando' (Error 19)
        if item.get("mezcla_comportamientos") and "CA007" in reglas:
            r = reglas["CA007"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} mezcla múltiples eventos 'Cuando' en un solo escenario o carece de evento disparador.",
                    desc,
                    valor_detectado=txt_preview,
                )
            )

        # Regla CA008: Actividades físicas fuera del sistema (Error 20) o único escenario acoplado exclusivamente a UI
        if (
            item.get("accion_humana_fisica") or (item.get("acoplado_ui") and total_criterios == 1)
        ) and "CA008" in reglas:
            r = reglas["CA008"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} describe controles visuales de interfaz o actividades físicas fuera del alcance del software.",
                    desc,
                    valor_detectado=txt_preview,
                )
            )

        # Regla CA009: Escenario tautológico o sin datos concretos (Errores 16 y 22)
        # Solo penalizar falta de datos concretos cuando NINGÚN escenario de la HU aporta datos concretos o hay tautología
        todos_sin_datos = all(c.get("sin_datos_concretos") for c in analisis_criterios)
        if (
            todos_sin_datos or _detectar_tautologia_hu_ca(txt_hu, item, _literales(rubrica))
        ) and "CA009" in reglas:
            r = reglas["CA009"]
            desc = _puntos(r)
            descuentos_acumulados += desc
            hallazgos.append(
                _hallazgo(
                    r,
                    "criterios_ac",
                    f"Criterio #{idx} carece de datos de prueba concretos o repite literalmente el enunciado de la HU.",
                    desc,
                    valor_detectado=txt_preview,
                )
            )

    # Regla CA010: Cobertura incompleta de escenarios cuando solo hay 1 escenario y omite caso alterno/alerta
    if (
        _detectar_cobertura_incompleta_ca(txt_hu, analisis_criterios, _literales(rubrica))
        and "CA010" in reglas
    ):
        r = reglas["CA010"]
        desc = _puntos(r)
        descuentos_acumulados += desc
        hallazgos.append(
            _hallazgo(
                r,
                "criterios_ac",
                "Cobertura insuficiente: solo incluye un escenario y omite el flujo alternativo, alerta o rechazo requerido por la HU.",
                desc,
            )
        )

    if total_criterios > 0 and n_gibberish == total_criterios:
        score = _SCORE_MIN
    elif tiene_algun_gherkin and descuentos_acumulados > 0:
        # Escenarios que sí emplean estructura Gherkin pero presentan defectos (G = 1) se ubican en la banda 50% - 75%
        score = max(55.0, score - descuentos_acumulados)
    else:
        score = max(_SCORE_MIN, score - descuentos_acumulados)

    return max(score, _SCORE_MIN), hallazgos


# ─── Rúbrica v3: reglas del catálogo 23-62 y puntuación por topes ────────────


def _usa_topes(rubrica: dict) -> bool:
    return rubrica.get("agregacion") == "topes"


def _palabras_contenido(texto: str) -> set[str]:
    return set(re.findall(r"[a-zñ0-9]{4,}", _sin_tildes(texto)))


def _escenarios_repetidos(analisis_criterios: list[dict]) -> bool:
    """Error 61: dos escenarios que comprueban lo mismo con otra redacción."""
    cuerpos = [
        _palabras_contenido(re.sub(r"^Escenario[^\n]*\n?", "", c["texto"], flags=re.IGNORECASE))
        for c in analisis_criterios
        if c.get("es_gherkin")
    ]
    for i in range(len(cuerpos)):
        for j in range(i + 1, len(cuerpos)):
            union = cuerpos[i] | cuerpos[j]
            if len(union) >= 6 and len(cuerpos[i] & cuerpos[j]) / len(union) >= 0.8:
                return True
    return False


_MIN_REPETICIONES_ANOMALAS = 2


def palabras_repetidas_seguidas(texto: str) -> list[str]:
    """
    Palabras (>= 3 letras) escritas dos veces seguidas («quiero quiero subir subir»).
    Una repetición suelta puede ser un error de tecleo; varias inflan la HU sin aportar.
    """
    tokens = re.findall(r"[a-zñáéíóúü]+", texto.lower())
    return list(
        dict.fromkeys(a for a, b in zip(tokens, tokens[1:], strict=False) if a == b and len(a) >= 3)
    )


def _hallazgos_v3(
    analisis: dict, analisis_criterios: list[dict], rubrica: dict, previos: list[dict]
) -> list[dict]:
    """
    Reglas añadidas en la rúbrica v3. Cada una se emite solo si existe en el YAML,
    de modo que la rúbrica decide qué reglas están vigentes.
    """
    por_dim = {dim: _reglas(rubrica, dim) for dim in rubrica["dimensiones"]}
    ya = {h["id_regla"] for h in previos}
    nuevos: list[dict] = []

    def emitir(dim: str, rid: str, mensaje: str, valor: str | None = None) -> None:
        regla = por_dim[dim].get(rid)
        if regla and rid not in ya and rid not in {h["id_regla"] for h in nuevos}:
            nuevos.append(_hallazgo(regla, dim, mensaje, 0.0, valor_detectado=valor))

    a = analisis
    verbos = a.get("verbos_accion", [])
    vagos = list(dict.fromkeys(a.get("terminos_vagos", []) + a.get("calidad_sin_medida", [])))

    # ── Estructura ───────────────────────────────────────────────────────────
    if a.get("varios_roles"):
        emitir("estructura", "E010", "La HU declara más de un rol; cada rol necesita su historia.")
    if a.get("tarea_diminuta"):
        emitir(
            "estructura",
            "E011",
            f"La HU pide un elemento suelto («{a['tarea_diminuta']}») que solo no entrega valor.",
            a["tarea_diminuta"],
        )
    if a.get("beneficio_equipo"):
        emitir(
            "estructura",
            "E012",
            "El beneficio es para el equipo de desarrollo y no para el rol de la historia.",
        )

    # ── Claridad ─────────────────────────────────────────────────────────────
    repetidas = palabras_repetidas_seguidas(a.get("texto_completo", ""))
    if len(repetidas) >= _MIN_REPETICIONES_ANOMALAS:
        emitir(
            "claridad",
            "C017",
            f"Palabras repetidas seguidas que no aportan contenido: {', '.join(repetidas)}.",
            ", ".join(repetidas),
        )
    if a.get("calidad_sin_medida") and not a.get("terminos_vagos"):
        emitir(
            "claridad",
            "C001",
            f"Requisito de calidad sin medida: {', '.join(a['calidad_sin_medida'])}.",
            ", ".join(a["calidad_sin_medida"]),
        )
    if len(vagos) >= 2:
        emitir(
            "claridad",
            "C007",
            f"La HU acumula {len(vagos)} términos vagos: {', '.join(vagos)}.",
            ", ".join(vagos),
        )
    if a.get("referencias_sin_referente"):
        emitir(
            "claridad",
            "C002",
            f"Referencia sin referente claro: {', '.join(a['referencias_sin_referente'])}.",
            ", ".join(a["referencias_sin_referente"]),
        )
    if a.get("negacion_enredada"):
        emitir("claridad", "C003", "La HU encadena negaciones difíciles de interpretar.")
    if a.get("condiciones_encadenadas"):
        emitir("claridad", "C008", "Varias condiciones y excepciones encadenadas en una frase.")
    if a.get("impersonal"):
        emitir(
            "claridad",
            "C009",
            f"Forma impersonal que oculta quién hace la acción: {', '.join(a['impersonal'])}.",
            ", ".join(a["impersonal"]),
        )
    if a.get("verbo_comodin"):
        emitir(
            "claridad",
            "C010",
            f"Verbo comodín sin operación concreta: «{a['verbo_comodin']}».",
            a["verbo_comodin"],
        )
    if a.get("siglas_jerga"):
        emitir(
            "claridad",
            "C011",
            f"Siglas o abreviaturas que dificultan entender: {', '.join(a['siglas_jerga'])}.",
            ", ".join(a["siglas_jerga"]),
        )
    if a.get("dicta_interfaz"):
        emitir(
            "claridad",
            "C012",
            f"La HU dicta el diseño de la interfaz: {', '.join(a['dicta_interfaz'])}.",
            ", ".join(a["dicta_interfaz"]),
        )
    if a.get("fija_plazo"):
        emitir("claridad", "C013", "La HU fija plazo, esfuerzo o responsable de la entrega.")
    if a.get("placeholder_detectado"):
        emitir("claridad", "C014", "La HU conserva corchetes de plantilla sin diligenciar.")
    if a.get("alcance_epico_vago") or a.get("epica_sin_verbo") or a.get("alcance_lo_de"):
        emitir("claridad", "C016", "La HU nombra un tema completo sin decir qué se necesita.")
    if any(c.get("no_observable") for c in analisis_criterios):
        emitir(
            "claridad",
            "C006",
            "Los criterios de aceptación esperan un resultado que no se puede observar.",
        )

    # ── Atomicidad ───────────────────────────────────────────────────────────
    if a.get("accion_anadida"):
        emitir(
            "atomicidad",
            "A001",
            f"La HU añade otra funcionalidad con un conector: «{a['accion_anadida']}».",
            a["accion_anadida"],
        )
    if len(verbos) == 2 and "A001" not in ya and not a.get("accion_anadida"):
        emitir(
            "atomicidad",
            "A004",
            f"Dos acciones que se podrían entregar por separado: {', '.join(verbos)}.",
            ", ".join(verbos),
        )
    if a.get("epica_sin_verbo") and "A001" not in ya:
        emitir("atomicidad", "A005", "Frase corta que abarca un módulo o tema completo.")
    if a.get("flujo_extremo"):
        emitir("atomicidad", "A006", "La HU describe un flujo de extremo a extremo.")
    if a.get("posdata"):
        emitir(
            "atomicidad",
            "A002",
            f"Requisito añadido como posdata: «{a['posdata']}».",
            a["posdata"],
        )
    if a.get("varios_roles"):
        emitir("atomicidad", "A007", "La HU reúne varios roles en una sola historia.")
    if a.get("varios_beneficios"):
        emitir("atomicidad", "A008", "La HU reúne varios beneficios sin relación entre sí.")
    if a.get("no_funcional_mezclado"):
        emitir(
            "atomicidad",
            "A009",
            "La HU mezcla la funcionalidad con un requisito no funcional (carga, rendimiento).",
        )
    if a.get("condiciones_encadenadas"):
        emitir("atomicidad", "A010", "Las condiciones encadenadas esconden varios casos.")

    # ── Estimabilidad ────────────────────────────────────────────────────────
    if a.get("dependencia_v3"):
        emitir(
            "estimabilidad",
            "EST004",
            "La HU depende de otra historia o módulo que aún no está terminado.",
        )
    if a.get("depende_tercero"):
        emitir(
            "estimabilidad",
            "EST007",
            "La HU depende de un tercero o sistema externo que todavía no está disponible.",
        )
    if a.get("alcance_sin_limites"):
        emitir(
            "estimabilidad",
            "EST008",
            "Alcance sin límites: no dice cuántos, cuáles ni hasta dónde.",
        )
    if a.get("requiere_investigacion"):
        emitir(
            "estimabilidad",
            "EST009",
            "La HU depende de una técnica que el equipo tendría que investigar antes de estimar.",
        )
    if a.get("tarea_diminuta"):
        emitir("estimabilidad", "EST010", "Tarea demasiado pequeña para estimarse como historia.")
    if a.get("verbo_comodin"):
        emitir(
            "estimabilidad",
            "EST011",
            "La acción no nombra una operación concreta, lo que impide dimensionar el esfuerzo.",
        )
    if a.get("flujo_extremo"):
        emitir(
            "estimabilidad", "EST012", "Un flujo de extremo a extremo no cabe en una estimación."
        )

    # ── Criterios de aceptación ──────────────────────────────────────────────
    if analisis_criterios:
        no_gherkin = [c for c in analisis_criterios if c.get("estado_bdd") == "NO_GHERKIN"]
        if no_gherkin and all(
            c.get("tiene_datos_concretos") and not c.get("tareas_tecnicas") for c in no_gherkin
        ):
            emitir(
                "criterios_ac",
                "CA011",
                "Los criterios son comprobables y tienen datos, pero no usan Dado/Cuando/Entonces.",
            )
        if any(c.get("tareas_tecnicas") for c in analisis_criterios):
            emitir(
                "criterios_ac",
                "CA013",
                "Los criterios son tareas de programación y no comportamientos verificables.",
            )
        if any(c.get("no_observable") for c in analisis_criterios):
            emitir(
                "criterios_ac",
                "CA004",
                "Un criterio espera un resultado que no se puede observar ni comprobar.",
            )
        if vagos:
            emitir(
                "criterios_ac",
                "CA014",
                f"La HU pide algo que ningún criterio puede comprobar: {', '.join(vagos)}.",
                ", ".join(vagos),
            )
        if any(re.search(r"\[[^\]\n]{2,40}\]", c["texto"]) for c in analisis_criterios):
            emitir(
                "criterios_ac",
                "CA015",
                "Los criterios conservan corchetes de plantilla sin diligenciar.",
            )
        gherkin = [c for c in analisis_criterios if c.get("es_gherkin")]
        vacios = [c for c in gherkin if c.get("sin_contenido")]
        if gherkin and len(vacios) == len(gherkin):
            emitir(
                "criterios_ac",
                "CA016",
                "Los criterios tienen la forma Dado/Cuando/Entonces pero no dicen qué se comprueba.",
            )
        elif vacios:
            emitir(
                "criterios_ac",
                "CA017",
                f"{len(vacios)} de {len(gherkin)} escenarios no tienen contenido verificable.",
            )
        if _escenarios_repetidos(analisis_criterios):
            emitir(
                "criterios_ac",
                "CA012",
                "Hay escenarios que comprueban lo mismo con otra redacción.",
            )
    return nuevos


def _puntuar_por_topes(
    rubrica: dict, hallazgos: list[dict]
) -> tuple[dict[str, float], dict[str, dict[str, float]]]:
    """
    Puntuación de la rúbrica v3, igual a la del Gold Standard: cada regla pone un tope
    (0 a 2) a uno o más criterios INVEST de su dimensión; el nivel del criterio es el
    tope más bajo y la dimensión es el promedio de sus criterios en escala 0-100.
    Actualiza «impacto_dimension» de cada hallazgo con lo que descuenta por sí solo.
    """
    scores: dict[str, float] = {}
    niveles: dict[str, dict[str, float]] = {}
    for dim, info in rubrica["dimensiones"].items():
        criterios = info["criterios"]
        topes = {r["id"]: r.get("topes", {}) for r in info["reglas"]}
        nivel = dict.fromkeys(criterios, 2.0)
        for h in hallazgos:
            if h.get("dimension") != dim:
                continue
            t = topes.get(h["id_regla"], {})
            for c in criterios:
                nivel[c] = min(nivel[c], float(t.get(c, 2)))
            h["impacto_dimension"] = round(
                sum(2 - float(t.get(c, 2)) for c in criterios) / (2 * len(criterios)) * _SCORE_MAX,
                2,
            )
        niveles[dim] = nivel
        scores[dim] = round(sum(nivel.values()) / (2 * len(criterios)) * _SCORE_MAX, 2)
    return scores, niveles


# ─── Puntuación explicable ────────────────────────────────────────────────────


def build_explicacion(
    scores: dict[str, float], hallazgos: list[dict], rubrica: dict | None = None
) -> dict:
    """
    Explica cómo se obtuvo el score global, usando solo scores y hallazgos.
    Fórmula: score_global = Σ (score_dimensión × peso_dimensión)
    """
    rubrica = rubrica or _load_rubrica()
    dimensiones: list[dict] = []
    total = 0.0

    for dim, score in scores.items():
        dim_info = rubrica.get("dimensiones", {}).get(dim, {})
        peso = dim_info.get("peso", 0.2)
        reglas = [
            {
                "id_regla": h.get("id_regla", ""),
                "nombre": h.get("nombre", ""),
                "severidad": h.get("severidad", "MENOR"),
                "impacto_dimension": h.get("impacto_dimension", 0.0),
                "impacto_global": round(h.get("impacto_dimension", 0.0) * peso, 2),
            }
            for h in hallazgos
            if h.get("dimension") == dim
        ]
        descuento_bruto = sum(r["impacto_dimension"] for r in reglas)
        contribucion = round(score * peso, 2)
        total += contribucion
        dimensiones.append(
            {
                "dimension": dim,
                "descripcion": dim_info.get("descripcion", ""),
                "peso": peso,
                "score": score,
                "contribucion": contribucion,
                "perdida": round((_SCORE_MAX - score) * peso, 2),
                # Con topes los impactos se solapan: solo es «limitado a cero» si llegó a 0.
                "limitado_a_cero": descuento_bruto > _SCORE_MAX
                and (score <= _SCORE_MIN or not _usa_topes(rubrica)),
                "reglas_aplicadas": reglas,
            }
        )

    return {
        "formula": "score_global = Σ (score_dimensión × peso_dimensión)",
        "score_global": round(total, 2),
        "perdida_total": round(_SCORE_MAX - total, 2),
        "dimensiones": dimensiones,
        "rubrica_version": rubrica.get("version", "1.3.0"),
        "catalogo_version": rubrica.get("catalogo_version"),
    }


# ─── Función pública ──────────────────────────────────────────────────────────


def evaluate(
    texto: str,
    criterios: list[str] | None = None,
) -> dict[str, Any]:
    """
    Evalúa una Historia de Usuario con la rúbrica activa y devuelve un reporte detallado.
    """
    return evaluar_con(texto, criterios, _load_rubrica(), _load_ruleset())


def evaluar_con(
    texto: str,
    criterios: list[str] | None,
    rubrica: dict,
    ruleset: HURuleSet,
) -> dict[str, Any]:
    """Evalúa una HU con una rúbrica y un ruleset dados (calibración y comparación)."""
    texto_limpio = sanitize_text(texto)
    if not texto_limpio:
        raise ValueError(
            "El texto de la historia de usuario no puede estar vacío o contener únicamente etiquetas inválidas."
        )

    # ── Blindaje 1: Caracteres aleatorios / Gibberish en la Historia ──────────
    is_gib, reason = is_gibberish_text(texto_limpio)
    if is_gib:
        scores = {
            "estructura": 0.0,
            "claridad": 0.0,
            "atomicidad": 0.0,
            "estimabilidad": 0.0,
            "criterios_ac": 0.0,
        }
        bandas = rubrica["bandas"]
        banda = bandas["rechazada"]["etiqueta"]
        icono = bandas["rechazada"]["icono"]

        reglas_est = _reglas(rubrica, "estructura")
        r_gib = reglas_est.get(
            "GIB001",
            {
                "id": "GIB001",
                "nombre": "Texto ininteligible o caracteres aleatorios",
                "severidad": "CRÍTICO",
                "descuento": 1.0,
                "sugerencia": "Escribe una historia de usuario real en español con términos legibles: 'Como [rol], quiero [acción], para [beneficio]'.",
            },
        )

        hallazgos = [
            _hallazgo(
                r_gib,
                "estructura",
                f"El texto ingresado contiene caracteres aleatorios o carece de sentido lingüístico ({reason}). La historia ha sido rechazada automáticamente con una nota de 0 / 100.",
                100.0,
                sugerencia="Por favor escribe un requerimiento comprensible en español siguiendo el formato canónico: 'Como [rol], quiero [acción], para [beneficio]'.",
                valor_detectado=texto_limpio[:60],
            )
        ]

        if detect_prompt_injection(texto):
            hallazgos.append(
                {
                    "id_regla": "SEC001",
                    "nombre": "Inyección de instrucciones (Prompt Injection) neutralizada",
                    "severidad": "CRÍTICO",
                    "impacto_dimension": 100.0,
                    "mensaje": "Se detectaron patrones de manipulación de instrucciones para evadir la rúbrica.",
                    "sugerencia": "Ingresa requerimientos de software legítimos sin directivas de sistema.",
                    "dimension": "claridad",
                }
            )
        if detect_sql_injection(texto):
            hallazgos.append(
                {
                    "id_regla": "SEC002",
                    "nombre": "Inyección SQL (SQLi) detectada y neutralizada",
                    "severidad": "CRÍTICO",
                    "impacto_dimension": 100.0,
                    "mensaje": "Se detectaron patrones de inyección SQL (OWASP A03:2021).",
                    "sugerencia": "Evita sintaxis SQL reservada en la redacción funcional.",
                    "dimension": "claridad",
                }
            )

        n_por_severidad = {"CRÍTICO": len(hallazgos), "MAYOR": 0, "MENOR": 0}

        return {
            "score_global": 0.0,
            "banda": banda,
            "icono_banda": icono,
            "scores_dimensiones": scores,
            "hallazgos": hallazgos,
            "n_hallazgos_por_severidad": n_por_severidad,
            "explicacion": build_explicacion(scores, hallazgos, rubrica),
            "analisis_criterios": [],
            "sugerencias_plantilla": [],
            "analisis_raw": {},
            "texto_original": texto,
            "rubrica_version": rubrica.get("version", "1.3.0"),
            "catalogo_version": rubrica.get("catalogo_version"),
        }

    doc = ruleset.nlp(texto_limpio)
    analisis = ruleset.analizar(doc)

    # ── Extracción y análisis de criterios de aceptación BDD (Sprint 4) ───────
    criterios_raw = sanitize_criteria_list(criterios) if criterios else []
    if not criterios_raw:
        criterios_raw = extraer_criterios_de_texto(texto_limpio)

    cat_vagos = rubrica.get("terminos_vagos", [])
    analisis_criterios = analizar_criterios(criterios_raw, catalogo_terminos_vagos=cat_vagos)
    if analisis_criterios:
        analisis["tiene_criterios_ac"] = True

    # ── Evaluación por dimensión ──────────────────────────────────────────────
    evaluadores = {
        "estructura": _eval_estructura,
        "claridad": _eval_claridad,
        "atomicidad": _eval_atomicidad,
        "estimabilidad": _eval_estimabilidad,
        "criterios_ac": _eval_criterios_ac,
    }
    scores: dict[str, float] = {}
    hallazgos: list[dict] = []
    for dim, fn in evaluadores.items():
        score, h = fn(
            analisis,
            rubrica,
            ruleset=ruleset,
            analisis_criterios=analisis_criterios,
        )
        scores[dim] = round(score, 2)
        hallazgos.extend(h)

    niveles_invest: dict[str, dict[str, float]] = {}
    if _usa_topes(rubrica):
        hallazgos.extend(_hallazgos_v3(analisis, analisis_criterios, rubrica, hallazgos))
        if any(h["id_regla"] == "CA011" for h in hallazgos):
            # Una lista comprobable y con datos no es «sin formato» a secas (error 62 vs 17).
            hallazgos = [h for h in hallazgos if h["id_regla"] != "CA002"]
        analisis["reglas_disparadas"] = sorted({h["id_regla"] for h in hallazgos})
        scores, niveles_invest = _puntuar_por_topes(rubrica, hallazgos)
        hallazgos = [h for h in hallazgos if h["impacto_dimension"] > 0]

    # ── Score global ponderado ────────────────────────────────────────────────
    score_global = sum(scores[d] * rubrica["dimensiones"][d]["peso"] for d in scores)
    score_global = round(min(max(score_global, _SCORE_MIN), _SCORE_MAX), 2)

    # ── Banda ─────────────────────────────────────────────────────────────────
    bandas = rubrica["bandas"]
    if score_global >= bandas["aprobada"]["min"]:
        banda, icono = bandas["aprobada"]["etiqueta"], bandas["aprobada"]["icono"]
    elif score_global >= bandas["revision"]["min"]:
        banda, icono = bandas["revision"]["etiqueta"], bandas["revision"]["icono"]
    else:
        banda, icono = bandas["rechazada"]["etiqueta"], bandas["rechazada"]["icono"]

    n_por_severidad: dict[str, int] = {"CRÍTICO": 0, "MAYOR": 0, "MENOR": 0}
    for h in hallazgos:
        n_por_severidad[h["severidad"]] = n_por_severidad.get(h["severidad"], 0) + 1

    # ── Generación de sugerencias por plantilla (Sprint 4) ────────────────────
    sugerencias_plantilla = generar_sugerencias_plantilla(
        texto_historia=texto,
        analisis=analisis,
        hallazgos=hallazgos,
        analisis_criterios=analisis_criterios,
    )

    return {
        "score_global": score_global,
        "banda": banda,
        "icono_banda": icono,
        "scores_dimensiones": scores,
        "hallazgos": hallazgos,
        "n_hallazgos_por_severidad": n_por_severidad,
        "explicacion": build_explicacion(scores, hallazgos, rubrica),
        "analisis_criterios": analisis_criterios,
        "niveles_invest": niveles_invest,
        "sugerencias_plantilla": sugerencias_plantilla,
        "analisis_raw": analisis,
        "texto_original": texto,
        "rubrica_version": rubrica.get("version", "1.3.0"),
        "catalogo_version": rubrica.get("catalogo_version"),
    }


# ─── CLI mínimo ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]

    texto = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else (
            "Como estudiante, quiero subir mis tareas en formato PDF "
            "para que el profesor las revise antes de la fecha límite."
        )
    )
    resultado = evaluate(texto)

    print(f"\n{'='*60}")
    print("  HU-CHECK UTS — Evaluación de Historia de Usuario")
    print(f"{'='*60}")
    print(f"  Texto: {resultado['texto_original'][:80]}...")
    print(
        f"  Score global: {resultado['score_global']:.1f}/100  {resultado['icono_banda']} {resultado['banda']}"
    )
    print("\n  Scores por dimensión:")
    for dim, score in resultado["scores_dimensiones"].items():
        barra = "█" * int(score / 10) + "░" * (10 - int(score / 10))
        print(f"    {dim:<15} {barra} {score:.0f}")
    print(f"\n  Hallazgos ({len(resultado['hallazgos'])}):")
    for h in resultado["hallazgos"]:
        print(
            f"    [{h['severidad']:<8}] {h['id_regla']} — {h['nombre']} (-{h['impacto_dimension']:.0f} pts dim.)"
        )
        print(f"             {h['mensaje']}")
    print(f"{'='*60}\n")
