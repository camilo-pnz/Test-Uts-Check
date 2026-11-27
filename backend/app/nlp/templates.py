"""
nlp/templates.py — Motor de generación de sugerencias por plantilla para HU-CHECK UTS.
Genera reescrituras interactivas aplicables con 1 clic:
  1. CANONICA: Reordenamiento y completitud del formato Concur (Como / Quiero / Para).
  2. ATOMICIDAD: Descomposición de historias compuestas (regla A001) en HUs atómicas individuales.
  3. BDD_CRITERIOS: Conversión de prosa informal o criterios incompletos a Given/When/Then.
  4. PRECISION_METRICA: Reemplazo de términos vagos por métricas verificables.
"""

from __future__ import annotations

import re
from typing import Any


def extraer_partes_historia(texto: str) -> tuple[str, str, str]:
    """Extrae rol, acción y beneficio del texto de la historia mediante regex robusto."""
    rol = ""
    accion = ""
    beneficio = ""

    # Extraer rol: "como [rol], quiero ..."
    m_rol = re.search(
        r"\bcomo\s+([^,]+?)(?:,\s*|\s+)(?:quiero|deseo|necesito)\b", texto, re.IGNORECASE
    )
    if not m_rol:
        m_rol = re.search(r"\bcomo\s+([^,]+?)(?:,\s*|\s+)(?:para|puedo)\b", texto, re.IGNORECASE)
    if m_rol:
        rol = m_rol.group(1).strip()

    # Extraer accion: "quiero [accion] para [que] ..."
    m_accion = re.search(
        r"\b(?:quiero|deseo|necesito)\s+(.+?)\s+\b(?:para\s+que|para|con\s+el\s+fin\s+de|a\s+fin\s+de)\b",
        texto,
        re.IGNORECASE,
    )
    if m_accion:
        accion = m_accion.group(1).strip()
    else:
        m_accion_fin = re.search(r"\b(?:quiero|deseo|necesito)\s+(.+)$", texto, re.IGNORECASE)
        if m_accion_fin:
            accion = m_accion_fin.group(1).strip().rstrip(".")

    # Extraer beneficio: "para [que] [beneficio]"
    m_beneficio = re.search(
        r"\b(?:para\s+que|para|con\s+el\s+fin\s+de|a\s+fin\s+de)\s+(.+)$",
        texto,
        re.IGNORECASE,
    )
    if m_beneficio:
        beneficio = m_beneficio.group(1).strip().rstrip(".")

    return rol, accion, beneficio


def generar_sugerencias_plantilla(
    texto_historia: str,
    analisis: dict[str, Any],
    hallazgos: list[dict[str, Any]],
    analisis_criterios: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Genera un listado de sugerencias concretas basadas en plantillas,
    diseñadas para que el usuario pueda aplicarlas directamente en la interfaz.
    """
    sugerencias: list[dict[str, Any]] = []
    reglas_activas = {h["id_regla"] for h in hallazgos}

    rol, accion, beneficio = extraer_partes_historia(texto_historia)

    # ── 1. Plantilla Canónica: Completitud y Reordenamiento ───────────────────
    rol_efectivo = rol if rol else "estudiante / usuario"
    accion_efectiva = accion if accion else "realizar la acción principal en el sistema"
    beneficio_efectivo = beneficio if beneficio else "obtener el valor y resultado esperado"

    if "E004" in reglas_activas or (any(r in reglas_activas for r in ("E001", "E002", "E003"))):
        texto_canonico = (
            f"Como {rol_efectivo}, quiero {accion_efectiva} para que {beneficio_efectivo}."
        )
        sugerencias.append(
            {
                "id": "sug_canonico",
                "tipo": "CANONICA",
                "titulo": "Plantilla Canónica Concur Estándar",
                "descripcion": "Estructura la historia siguiendo el orden formal recomendado: [ROL] → [ACCIÓN] → [BENEFICIO].",
                "texto_original": texto_historia,
                "texto_sugerido": texto_canonico,
                "accion": "REEMPLAZAR_HISTORIA",
            }
        )

    # ── 2. Plantilla de Atomicidad: Descomposición de Historias Compuestas (A001 / A002) ──
    if "A001" in reglas_activas or "A002" in reglas_activas:
        # Intentar separar las acciones por conjunciones "y", "e", "además", o comas
        acciones_divididas = re.split(r"\s+(?:y|e|además|ademas)\s+|,\s*", accion)
        acciones_divididas = [a.strip() for a in acciones_divididas if len(a.strip()) > 3]

        if len(acciones_divididas) >= 2:
            historias_separadas: list[str] = []
            for i, act in enumerate(acciones_divididas, start=1):
                historias_separadas.append(
                    f"HU {i}: Como {rol_efectivo}, quiero {act} para {beneficio_efectivo}."
                )
            texto_dividido = "\n\n".join(historias_separadas)

            sugerencias.append(
                {
                    "id": "sug_atomicidad",
                    "tipo": "ATOMICIDAD",
                    "titulo": f"Dividir en {len(acciones_divididas)} Historias Atómicas Individuales",
                    "descripcion": "La historia contiene múltiples acciones principales. Según INVEST (Small e Independent), se recomienda descomponerla en historias separadas.",
                    "texto_original": texto_historia,
                    "texto_sugerido": texto_dividido,
                    "accion": "DIVIDIR_HISTORIA",
                }
            )

    # ── 3. Plantilla de Criterios BDD (CA001, CA002, CA003, CA005) ─────────────
    if "CA001" in reglas_activas:
        # Generar un criterio de aceptación BDD inicial adecuado a la historia
        criterio_demo = (
            f"Dado que {rol_efectivo} ha iniciado sesión en la plataforma,\n"
            f"Cuando solicita {accion_efectiva.lower()},\n"
            f"Entonces el sistema valida los datos y confirma la operación con éxito."
        )
        sugerencias.append(
            {
                "id": "sug_bdd_nuevo",
                "tipo": "BDD_CRITERIO",
                "titulo": "Agregar Criterio de Aceptación BDD Estándar",
                "descripcion": "Añade un criterio verificable en formato Dado/Cuando/Entonces para guiar las pruebas de software.",
                "texto_original": "",
                "texto_sugerido": criterio_demo,
                "accion": "AGREGAR_CRITERIO",
            }
        )

    if analisis_criterios:
        for c in analisis_criterios:
            if c.get("estado_bdd") in ("NO_GHERKIN", "INCOMPLETO") and c.get("sugerencia_bdd"):
                idx = c["indice"]
                sugerencias.append(
                    {
                        "id": f"sug_bdd_criterio_{idx}",
                        "tipo": "BDD_CRITERIO",
                        "titulo": f"Reescribir Criterio #{idx} en Formato BDD Gherkin",
                        "descripcion": (
                            f"Transforma el criterio #{idx} informal o incompleto en cláusulas Dado/Cuando/Entonces completamente comprobables."
                        ),
                        "texto_original": c["texto"],
                        "texto_sugerido": c["sugerencia_bdd"],
                        "accion": "REEMPLAZAR_CRITERIO",
                    }
                )

    # ── 4. Plantilla de Precisión: Reemplazo de Términos Vagos (C001) ──────────
    terminos_vagos = analisis.get("terminos_vagos_encontrados", [])
    if terminos_vagos:
        # Generar versión de la historia reemplazando términos vagos con su sugerencia
        texto_preciso = texto_historia
        reemplazos_hechos = []
        for t_info in terminos_vagos:
            termino = t_info["termino"]
            sugerencia_cat = t_info.get("sugerencia", "conforme a la especificación")
            # Reemplazar de forma insensible a mayúsculas
            patron = rf"\b{re.escape(termino)}\b"
            if re.search(patron, texto_preciso, re.IGNORECASE):
                texto_preciso = re.sub(
                    patron, f"[{sugerencia_cat}]", texto_preciso, count=1, flags=re.IGNORECASE
                )
                reemplazos_hechos.append(termino)

        if reemplazos_hechos and texto_preciso != texto_historia:
            sugerencias.append(
                {
                    "id": "sug_terminos_vagos",
                    "tipo": "PRECISION_METRICA",
                    "titulo": f"Cuantificar Términos Vagos ({', '.join(reemplazos_hechos[:3])})",
                    "descripcion": "Sustituye adjetivos ambiguos o subjetivos por métricas objetivas y verificables.",
                    "texto_original": texto_historia,
                    "texto_sugerido": texto_preciso,
                    "accion": "REEMPLAZAR_HISTORIA",
                }
            )

    return sugerencias
