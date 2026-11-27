"""
Motor Heurístico de Reescritura y Asistencia (Sprint 7 - Fallback Desacoplado).
Garantiza asistencia inmediata y 100% offline para estudiantes y docentes cuando
no hay conexión a un LLM externo (Ollama o API). Aplica patrones canónicos INVEST y BDD.
"""

from __future__ import annotations

import re
from typing import Any

# Diccionario de reemplazo de términos vagos por especificaciones técnicas comprobables
VAGUE_TERM_REPLACEMENTS = {
    "fácil": "de forma intuitiva y en un máximo de 3 pasos",
    "facil": "de forma intuitiva y en un máximo de 3 pasos",
    "rápido": "en un tiempo de respuesta menor a 2 segundos",
    "rapido": "en un tiempo de respuesta menor a 2 segundos",
    "adecuado": "conforme a las políticas académicas vigentes",
    "adecuada": "conforme a las políticas académicas vigentes",
    "lo mejor posible": "con validación completa de datos de entrada",
    "buen": "óptimo y sin interrupciones",
    "bueno": "óptimo y sin interrupciones",
    "simple": "sin pasos redundantes",
    "eficiente": "con un consumo mínimo de recursos de red",
}

# Patrones para extraer las cláusulas Canónicas
RE_ROL = re.compile(r"como\s+([^,]+?)(?:,\s*|\s+)(?:quiero|deseo|necesito)", re.IGNORECASE)
RE_ACCION = re.compile(
    r"(?:quiero|deseo|necesito)\s+([^,]+?)(?:,\s*|\s+)(?:para|a fin de|con el fin de)",
    re.IGNORECASE,
)
RE_BENEFICIO = re.compile(r"(?:para|a fin de|con el fin de)\s+(.+)", re.IGNORECASE)
RE_ORDEN_INVERTIDO = re.compile(
    r"^para\s+(.+?),\s*como\s+(.+?)\s+(?:quiero|deseo)\s+(.+)", re.IGNORECASE
)


def heuristic_improve_story(story_text: str, findings: list[dict] | None = None) -> dict[str, Any]:
    """
    Reescribe una historia de usuario aplicando las reglas canónicas de Connextra y el estándar INVEST.
    """
    text = story_text.strip()
    from app.core.sanitizer import is_gibberish_text

    is_gib, reason = is_gibberish_text(text)
    if is_gib:
        return {
            "historia_reescrita": "",
            "cambios_realizados": [
                f"⚠️ Entrada no válida: El texto ingresado contiene caracteres aleatorios o carece de sentido lingüístico ({reason})."
            ],
            "rol": "",
            "accion": "",
            "beneficio": "",
        }

    cambios_realizados: list[str] = []

    # 1. Comprobar orden invertido
    m_inv = RE_ORDEN_INVERTIDO.search(text)
    if m_inv:
        beneficio_inv = m_inv.group(1).strip()
        rol_inv = m_inv.group(2).strip()
        accion_inv = m_inv.group(3).strip()
        text = f"Como {rol_inv}, quiero {accion_inv} para {beneficio_inv}"
        cambios_realizados.append(
            "Se reordenó la estructura al orden canónico: Rol → Acción → Beneficio (Regla E004)."
        )

    # 2. Extraer o completar componentes
    m_rol = RE_ROL.search(text)
    rol = m_rol.group(1).strip() if m_rol else None

    m_acc = RE_ACCION.search(text)
    accion = m_acc.group(1).strip() if m_acc else None

    m_ben = RE_BENEFICIO.search(text)
    beneficio = m_ben.group(1).strip() if m_ben else None

    # Si falta rol
    if not rol:
        rol = "estudiante institucional de las UTS"
        cambios_realizados.append(
            "Se especificó un rol de usuario claro y representativo del sistema académico (Regla E001)."
        )

    # Si falta acción
    if not accion:
        m_acc_fb = re.search(r"(?:quiero|deseo|necesito)\s+(.+?)(?:[.;,]|$)", text, re.IGNORECASE)
        if m_acc_fb and len(m_acc_fb.group(1).strip()) > 2:
            accion = m_acc_fb.group(1).strip()
        else:
            accion = "gestionar la funcionalidad correspondiente en la plataforma"
            cambios_realizados.append(
                "Se estructuró la acción funcional concreta con verbo en infinitivo (Regla E002)."
            )

    # Si falta beneficio
    if not beneficio:
        beneficio = "garantizar el correcto avance y trazabilidad de los procesos académicos"
        cambios_realizados.append(
            "Se explicitó el beneficio de valor de negocio mediante la cláusula 'para...' (Regla E003)."
        )

    # 3. Limpiar términos vagos en la acción y beneficio
    for v_term, replacement in VAGUE_TERM_REPLACEMENTS.items():
        pattern = re.compile(rf"\b{re.escape(v_term)}\b", re.IGNORECASE)
        if pattern.search(accion):
            accion = pattern.sub(replacement, accion)
            cambios_realizados.append(
                f"Se reemplazó el término ambiguo '{v_term}' por una especificación medible (Regla C001)."
            )
        if pattern.search(beneficio):
            beneficio = pattern.sub(replacement, beneficio)
            cambios_realizados.append(
                f"Se sustituyó la palabra subjetiva '{v_term}' en el beneficio (Regla C001)."
            )

    # 4. Manejo de historias compuestas (Regla A001)
    if " y además " in accion or " y también " in accion:
        partes = re.split(r"\s+y\s+(?:además|también)\s+", accion, flags=re.IGNORECASE)
        accion = partes[0].strip()
        cambios_realizados.append(
            "Se separó una historia compuesta para cumplir el principio INVEST Atomicidad (Regla A001)."
        )

    # Construir texto mejorado
    # Asegurar mayúscula inicial en rol y puntuación final
    rol_clean = rol[0].lower() + rol[1:] if len(rol) > 1 else rol.lower()
    accion_clean = accion.strip().rstrip(".")
    beneficio_clean = beneficio.strip().rstrip(".")

    historia_mejorada = f"Como {rol_clean}, quiero {accion_clean} para {beneficio_clean}."

    if not cambios_realizados:
        cambios_realizados.append(
            "La historia ya poseía buena calidad; se refinó la puntuación y congruencia sintáctica."
        )

    return {
        "historia_reescrita": historia_mejorada,
        "cambios_realizados": cambios_realizados,
        "rol": rol_clean,
        "accion": accion_clean,
        "beneficio": beneficio_clean,
    }


def heuristic_generate_criteria(story_text: str, count: int = 3) -> list[str]:
    """
    Genera 2 o 3 criterios de aceptación en sintaxis BDD Gherkin formal (Dado/Cuando/Entonces)
    derivados del dominio de la historia de usuario.
    """
    from app.core.sanitizer import is_gibberish_text

    is_gib, reason = is_gibberish_text(story_text)
    if is_gib:
        return [
            f"⚠️ Texto no válido: no se pueden generar criterios para caracteres aleatorios ({reason})."
        ]

    m_rol = RE_ROL.search(story_text)
    m_acc = RE_ACCION.search(story_text)

    rol = m_rol.group(1).strip() if m_rol else "usuario"
    accion = m_acc.group(1).strip() if m_acc else "realizar la operación"

    criterios = [
        # Escenario 1: Camino feliz (Happy Path)
        (
            f"Dado que el {rol} ha iniciado sesión con sus credenciales institucionales y se encuentra en el módulo correspondiente, "
            f"cuando solicita {accion} con datos válidos, "
            f"entonces el sistema procesa la solicitud de inmediato y muestra un mensaje de confirmación exitosa."
        ),
        # Escenario 2: Validación y control de errores
        (
            f"Dado que el {rol} intenta {accion}, "
            f"cuando deja campos obligatorios vacíos o ingresa datos con formato no válido, "
            f"entonces el sistema resalta los campos incorrectos y bloquea el envío impidiendo inconsistencias."
        ),
    ]

    if count >= 3:
        # Escenario 3: Trazabilidad o persistencia
        criterios.append(
            f"Dado que la operación de {accion} fue completada con éxito, "
            f"cuando el usuario consulta el historial o recarga la vista, "
            f"entonces los cambios permanecen guardados en la base de datos y se refleja el nuevo estado."
        )

    return criterios[:count]


def heuristic_explain_rule(rule_id: str, context: str = "") -> dict[str, str]:
    """
    Genera explicaciones pedagógicas y consejos didácticos sobre una regla INVEST específica.
    """
    catalogo_explicaciones = {
        "E001": {
            "nombre": "Falta Rol Canónico",
            "explicacion": "Una historia sin rol impide saber para quién se construye el software y cuáles son sus permisos.",
            "solucion": "Inicia siempre con la cláusula 'Como [tipo de usuario o rol en el sistema]' (ej. 'Como estudiante de último semestre').",
        },
        "E002": {
            "nombre": "Falta Acción Concreta",
            "explicacion": "El equipo técnico necesita saber con claridad qué interacción funcional o pantalla requiere el usuario.",
            "solucion": "Usa la cláusula 'quiero [verbo en infinitivo + objeto]' (ej. 'quiero consultar mi promedio acumulado').",
        },
        "E003": {
            "nombre": "Falta Beneficio de Negocio",
            "explicacion": "Sin beneficio ('para...'), el requerimiento no demuestra su justificación de valor ni prioridad.",
            "solucion": "Agrega 'para [resultado de valor esperado]' (ej. 'para planificar las asignaturas del siguiente semestre').",
        },
        "E004": {
            "nombre": "Orden Invertido de Cláusulas",
            "explicacion": "Redactar el beneficio antes del rol dificulta la lectura ágil durante el refinamiento del backlog.",
            "solucion": "Adopta el orden canónico universal de Connextra: 1. Rol ('Como...'), 2. Acción ('quiero...'), 3. Beneficio ('para...').",
        },
        "C001": {
            "nombre": "Términos Vagos y Subjetivos",
            "explicacion": "Palabras como 'fácil', 'rápido', 'bueno' o 'adecuado' no son medibles ni comprobables por el equipo de QA.",
            "solucion": "Reemplázalas por métricas objetivas (ej. en vez de 'rápido', especifica 'en menos de 2 segundos').",
        },
        "CA001": {
            "nombre": "Sin Criterios de Aceptación",
            "explicacion": "Sin criterios, la historia no es Comprobable (Testable), violando la letra T de INVEST.",
            "solucion": "Define al menos 1 o 2 escenarios en formato BDD usando Dado [contexto], Cuando [acción], Entonces [resultado].",
        },
        "CA002": {
            "nombre": "Criterio sin Sintaxis BDD (Gherkin)",
            "explicacion": "Los criterios en prosa libre son ambiguos y no pueden convertirse automáticamente en pruebas de software.",
            "solucion": "Estructura el criterio con la tríada: Dado que [precondición], cuando [evento], entonces [resultado observable].",
        },
        "A001": {
            "nombre": "Historia Compuesta (Falta de Atomicidad)",
            "explicacion": "Agrupar múltiples funcionalidades ('y además...') en una sola historia dificulta su estimación y despliegue.",
            "solucion": "Divide la historia en dos historias de usuario independientes y pequeñas (Small & Independent).",
        },
    }

    rule_info = catalogo_explicaciones.get(
        rule_id.upper(),
        {
            "nombre": f"Regla {rule_id}",
            "explicacion": "Esta regla verifica el cumplimiento de las buenas prácticas ágiles del estándar INVEST en HU-CHECK UTS.",
            "solucion": "Revisa la redacción para asegurar que sea independiente, negociable, valiosa, estimable, pequeña y comprobable.",
        },
    )

    return rule_info
