"""
nlp/gherkin.py — Analizador y validador de criterios de aceptación BDD (Gherkin).
Soporta detección de cláusulas:
  - DADO / DADO QUE / DADA LA (Contexto / Precondición)
  - CUANDO (Acción / Evento)
  - ENTONCES (Resultado esperado / Verificación)
  - Y / E / PERO (Cláusulas complementarias)

Clasifica el criterio en:
  - COMPLETO: Estructura BDD íntegra con precondición, acción y resultado.
  - INCOMPLETO: Contiene palabras BDD pero carece de resultado 'Entonces' o acción 'Cuando'.
  - NO_GHERKIN: Texto informal o prosa libre sin estructura BDD.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

# Patrones de expresiones regulares para identificar cláusulas Gherkin en español e híbridas
_PATRON_DADO = re.compile(
    r"\b(?:dado\s+que|dada\s+la|dados\s+los|dado|dada|given(?:\s+que)?|supongamos\s+que)\b|"
    r"\b(?:condici[oó]n\s+inicial|precondici[oó]n|contexto\s+inicial|situaci[oó]n\s+previa)\s*:",
    re.IGNORECASE,
)
_PATRON_CUANDO = re.compile(
    r"\b(?:cuando|al\s+momento\s+de|al\s+presionar|when)\b|"
    r"\b(?:evento\s+disparador|disparador|acci[oó]n\s+ejecutada|acci[oó]n|evento)\s*:",
    re.IGNORECASE,
)
_PATRON_ENTONCES = re.compile(
    r"\b(?:entonces|then|ent[aã]o)\b|"
    r"\b(?:resultado\s+esperado|verificaci[oó]n|resultado\s+del\s+sistema|comportamiento\s+esperado|resultado)\s*:",
    re.IGNORECASE,
)
_PATRON_CONECTORES = re.compile(
    r"\b(?:y\s+que|y|e|pero|and|but)\b",
    re.IGNORECASE,
)

# Encabezados típicos que introducen listas de criterios dentro de un texto
_PATRON_ENCABEZADO_CRITERIOS = re.compile(
    r"(?:criterios?\s+de\s+aceptaci[oó]n|criterios?|acceptance\s+criteria)\s*[:\n]",
    re.IGNORECASE,
)

# Error 21: Palabras clave BDD en otro idioma (Spanglish / Portugués) o etiquetas inventadas
_PATRON_IDIOMA_MIXTO = re.compile(
    r"\b(?:given|when|then|ent[aã]o)\b",
    re.IGNORECASE,
)
_PATRON_ETIQUETAS_INVENTADAS = re.compile(
    r"(?:\bsupongamos\s+que\b|(?:condici[oó]n\s+inicial|evento\s+disparador|verificaci[oó]n|"
    r"precondici[oó]n|disparador|contexto\s+inicial|comportamiento\s+esperado|"
    r"situaci[oó]n\s+previa|acci[oó]n\s+ejecutada|resultado\s+esperado|"
    r"resultado\s+del\s+sistema|acci[oó]n|evento|resultado)\s*:)",
    re.IGNORECASE,
)

# Error 14 y 20: Acoplamiento a controles visuales de UI o acciones físicas fuera del software
_PATRON_ACOPLADO_UI = re.compile(
    r"(?:\bdropdown\b|\bmen[uú]\s+hamburguesa\b|\bicono\s+de\s+disquete\b|\bparpadea\b|"
    r"\bfuente\s+arial\b|\bradio\s+button\b|\btoast\s+animado\b|\bcheck\s+verde\b|"
    r"\bslider\b|\bfade-in\b|\bspinner\b|\btoggle\s+switch\b|\bsombra\s+paralela\b|"
    r"\bbot[oó]n\s+(?:verde|azul|rojo|caf[eé]|turquesa|animado|flotante)\b|"
    r"#[0-9a-fA-F]{6}\b|\b\d+px\b)",
    re.IGNORECASE,
)
_PATRON_ACCION_HUMANA_FISICA = re.compile(
    r"(?:\btoman\s+caf[eé]\b|\bse\s+re[uú]ne\s+el\s+viernes\b|\bvota\s+por\s+mayor[ií]a\b|"
    r"\brevisan\s+en\s+la\s+sala\b|\bsube\s+por\s+las\s+escaleras\b|\bdestornillador\b|"
    r"\bmadrugan\b|\bdesayunan\s+caldo\b|\bbultos\s+en\s+mula\b|\blavadora\s+industrial\b|"
    r"\btiende\s+al\s+sol\b|\bforma\s+de\s+cisne\b|\bdiscuten\s+las\s+opciones\b)",
    re.IGNORECASE,
)

# Términos vagos contextuales que NO deben penalizar un escenario cuando ya tiene métricas/números concretos
_VAGOS_CONTEXTUALES_CON_DATOS = {
    "suficiente",
    "suficientemente",
    "pocas",
    "pocos",
    "algunos",
    "algunas",
    "varios",
    "varias",
    "óptimo",
    "óptimamente",
    "mejor",
    "flexible",
    "adecuado",
    "adecuada",
    "adecuadamente",
    "apropiado",
    "apropiadamente",
    "bueno",
    "razonable",
    "razonablemente",
}

# Frases subjetivas compuestas adicionales (Error 18)
_PATRON_FRASE_SUBJETIVA_CA = re.compile(
    r"\b(?:r[aá]pida\s+y\s+segura|segura\s+y\s+r[aá]pida|s[uú]per\s+claro|"
    r"s[uú]per\s+r[aá]pida|ultra\s+r[aá]pida|dise[ñn]o\s+limpio|se\s+mueve\s+bonito|"
    r"bien\s+empacado|bien\s+seco|poca\s+agua)\b",
    re.IGNORECASE,
)


# Rúbrica v3 — error 57: resultado que no se puede observar ni comprobar.
_PATRON_NO_OBSERVABLE = re.compile(
    r"\b(?:queda[n]? (?:bien|tranquil[oa]s?|satisfech[oa]s?|conforme[s]?|content[oa]s?|feli[zc]\w*)|"
    r"tod[oa] (?:queda|sale|funciona|esta) bien|funcion\w+ bien|"
    r"se ve (?:bien|ordenad[oa]|profesional|bonit[oa])|sin (?:ningun )?problemas?|"
    r"como debe ser|como se espera|de la mejor manera)\b"
)
# Rúbrica v3 — error 17: criterios escritos como tareas de programación.
_PATRON_TAREA_TECNICA = re.compile(
    r"(?:^|\n)\s*(?:[-*•]|\d+[.)])?\s*(?:crear|programar|implementar|configurar|exponer|"
    r"integrar|disenar|desarrollar|agregar|hacer)\s+(?:el |la |un |una )?"
    r"(?:trigger|tabla|componente|endpoint|modal|indice|servicio|script|clase|api|vista|"
    r"migracion|job|campo|columna)\b"
    r"|\b(?:endpoint|trigger|json|http|status \d{3}|codigo \d{3}|migracion|commit|deploy|"
    r"desplegar|pull request|base de datos|tabla [a-z]+_[a-z_]+)\b"
)


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def extraer_criterios_de_texto(texto: str) -> list[str]:
    """
    Extrae criterios de aceptación si se encuentran incrustados en el texto
    de la historia (p. ej. tras 'Criterios de aceptación:' o mediante viñetas).
    """
    lineas = [ln.strip() for ln in texto.splitlines() if ln.strip()]
    criterios: list[str] = []

    # 1. Buscar si hay una sección explícita de criterios
    en_seccion_criterios = False
    for linea in lineas:
        if _PATRON_ENCABEZADO_CRITERIOS.search(linea):
            en_seccion_criterios = True
            partes = re.split(r"[:\n]", linea, maxsplit=1)
            if len(partes) > 1 and partes[1].strip():
                criterios.append(partes[1].strip())
            continue

        if en_seccion_criterios:
            limpia = re.sub(r"^[-*•\d\.\)\]\[\s]+", "", linea).strip()
            if limpia:
                criterios.append(limpia)
            continue

        # 2. Si no hay encabezado explícito, buscar líneas que comiencen por Dado/Cuando
        if _PATRON_DADO.match(linea) or (
            linea.lower().startswith(("- dado", "* dado", "1. dado", "1.dado"))
        ):
            limpia = re.sub(r"^[-*•\d\.\)\]\[\s]+", "", linea).strip()
            if limpia:
                criterios.append(limpia)

    return criterios


# Palabras que no aportan contenido verificable a una cláusula Gherkin: un escenario hecho
# solo con ellas («Dado que algo, cuando pasa algo, entonces ocurre algo») tiene la forma
# Dado/Cuando/Entonces pero no comprueba nada (S12 del reporte de pruebas adversarias).
_RELLENO_GHERKIN = frozenset(
    {
        "algo",
        "cosa",
        "cosas",
        "pasa",
        "pasar",
        "ocurre",
        "ocurrir",
        "sucede",
        "suceder",
        "hace",
        "hacer",
        "usuario",
        "sistema",
        "accion",
        "resultado",
        "esperado",
        "funciona",
        "funcionar",
        "bien",
        "correcto",
        "correctamente",
    }
)
_MIN_PALABRAS_CONTENIDO_CRITERIO = 3


def palabras_de_contenido_gherkin(texto: str) -> set[str]:
    """
    Contenido de una cláusula: palabras de >= 3 letras que no son stopwords ni relleno, y
    cualquier cifra («5:01», «408», «3»), porque un dato concreto siempre es verificable.
    """
    from spacy.lang.es.stop_words import STOP_WORDS

    normal = _strip_accents(texto.lower())
    palabras = re.findall(r"[a-zñ]{3,}", normal)
    cifras = re.findall(r"\d+(?:[:.,]\d+)*", normal)
    return {p for p in palabras if p not in STOP_WORDS and p not in _RELLENO_GHERKIN} | set(cifras)


def criterio_sin_contenido(clausulas: dict[str, Any]) -> bool:
    """
    True si un escenario Gherkin no tiene contenido verificable: entre todas sus cláusulas
    hay menos de 3 palabras con contenido, o alguna cláusula presente está vacía de contenido.
    """
    partes = [clausulas.get(k) for k in ("dado", "cuando", "entonces")]
    presentes = [palabras_de_contenido_gherkin(p) for p in partes if p is not None]
    if not presentes:
        return False
    todas = set().union(*presentes)
    return len(todas) < _MIN_PALABRAS_CONTENIDO_CRITERIO or any(not p for p in presentes)


def parse_criterio_bdd(
    texto: str,
    indice: int = 1,
    catalogo_terminos_vagos: list[dict] | None = None,
) -> dict[str, Any]:
    """
    Analiza a fondo un criterio de aceptación individual.

    Returns:
        dict con:
          - indice: int
          - texto: str
          - es_gherkin: bool
          - estado_bdd: 'COMPLETO' | 'INCOMPLETO' | 'NO_GHERKIN'
          - tiene_dado: bool
          - tiene_cuando: bool
          - tiene_entonces: bool
          - clausulas: dict(dado, cuando, entonces, y)
          - terminos_vagos: list[dict]
          - sugerencia_bdd: str | None
          - sintaxis_no_estandar: bool
          - mezcla_comportamientos: bool
          - acoplado_ui_o_humano: bool
          - sin_datos_concretos: bool
    """
    texto_limpio = texto.strip()
    cuerpo_sin_titulo = re.sub(
        r"^Escenario\s*\d*\s*:[^\n]*\n?", "", texto_limpio, flags=re.IGNORECASE
    ).strip()
    if not cuerpo_sin_titulo:
        cuerpo_sin_titulo = texto_limpio

    # Si comienza como lista numerada de tareas técnicas ("1. Crear...", "1. Habilitar...", "1. Integrar..."), es NO_GHERKIN
    es_lista_tareas_tecnicas = bool(
        re.match(
            r"^\s*1[\.\)]\s*(?:crear|programar|habilitar|integrar|guardar|exponer|conectar|diseñar|implementar|configurar|usar)\b",
            cuerpo_sin_titulo,
            re.IGNORECASE,
        )
    )

    # Buscar posiciones de las palabras clave principales en el cuerpo del escenario
    match_dado = None if es_lista_tareas_tecnicas else _PATRON_DADO.search(cuerpo_sin_titulo)
    match_cuando = None if es_lista_tareas_tecnicas else _PATRON_CUANDO.search(cuerpo_sin_titulo)
    match_entonces = (
        None if es_lista_tareas_tecnicas else _PATRON_ENTONCES.search(cuerpo_sin_titulo)
    )

    tiene_dado = match_dado is not None
    tiene_cuando = match_cuando is not None
    tiene_entonces = match_entonces is not None

    es_gherkin = tiene_dado or tiene_cuando or tiene_entonces

    clausulas: dict[str, Any] = {
        "dado": None,
        "cuando": None,
        "entonces": None,
        "y": [],
    }

    if es_gherkin:
        indices: list[tuple[str, int, int]] = []
        if match_dado:
            indices.append(("dado", match_dado.start(), match_dado.end()))
        if match_cuando:
            indices.append(("cuando", match_cuando.start(), match_cuando.end()))
        if match_entonces:
            indices.append(("entonces", match_entonces.start(), match_entonces.end()))

        indices.sort(key=lambda x: x[1])

        for i, (nombre, _start, end) in enumerate(indices):
            siguiente_start = indices[i + 1][1] if i + 1 < len(indices) else len(cuerpo_sin_titulo)
            contenido = cuerpo_sin_titulo[end:siguiente_start].strip(" ,;:\n\t")
            clausulas[nombre] = contenido

    # Determinar estado de completitud BDD
    if tiene_dado and tiene_cuando and tiene_entonces:
        estado_bdd = "COMPLETO"
    elif tiene_cuando and tiene_entonces and not tiene_dado:
        estado_bdd = "INCOMPLETO"
    elif es_gherkin:
        estado_bdd = "INCOMPLETO"
    else:
        estado_bdd = "NO_GHERKIN"

    # 1. Error 21: Sintaxis no estándar (Spanglish / Portugués / etiquetas inventadas)
    sintaxis_no_estandar = bool(
        _PATRON_IDIOMA_MIXTO.search(cuerpo_sin_titulo)
        or _PATRON_ETIQUETAS_INVENTADAS.search(cuerpo_sin_titulo)
    )

    # 2. Error 19: Mezcla de comportamientos (múltiples pasos 'Cuando', 'Cuando' después de 'Entonces', o falta 'Cuando')
    mezcla_comportamientos = False
    if es_gherkin:
        # Contar pasos Gherkin 'Cuando' explícitos (mayúscula 'Cuando', inicio de línea, o precedidos por 'Y cuando' / 'When')
        pasos_cuando_explicitos = re.findall(
            r"(?:^|\n\s*)[Cc]uando\b|\bCuando\b|\b[Ww]hen\b|\b[Yy]\s+cuando\b|\b[Aa]nd\s+when\b",
            cuerpo_sin_titulo,
        )
        if len(pasos_cuando_explicitos) >= 2:
            mezcla_comportamientos = True
        elif tiene_dado and tiene_entonces and not tiene_cuando:
            mezcla_comportamientos = True

    # 3. Error 14 (controles visuales UI) y Error 20 (acciones físicas humanas fuera del software)
    acoplado_ui = bool(_PATRON_ACOPLADO_UI.search(cuerpo_sin_titulo))
    accion_humana_fisica = bool(_PATRON_ACCION_HUMANA_FISICA.search(cuerpo_sin_titulo))
    acoplado_ui_o_humano = acoplado_ui or accion_humana_fisica

    # 4. Error 22: Verificación de datos concretos en el escenario
    tiene_numeros = bool(re.search(r"\b\d+(?:[.,]\d+)?\b", cuerpo_sin_titulo)) and not bool(
        re.search(r"\bqueda\s+todo\s+cuadrado\s+y\s+listo\b", cuerpo_sin_titulo, re.IGNORECASE)
    )
    tiene_comillas = bool(re.search(r'["«»“”\'][^"«»“”\']{2,}["«»“”\']', cuerpo_sin_titulo))
    tiene_formato_estandar = bool(
        re.search(
            r"\b(?:PDF|XML|CSV|QR|OTP|PSE|JSON|RIPS|HL7|ADRES|DIAN|SISB[EÉ]N|OFAC|UIAF|SARLAFT|ICA| INVIMA)\b",
            cuerpo_sin_titulo,
        )
    )
    sin_datos_concretos = es_gherkin and not (
        tiene_numeros or tiene_comillas or tiene_formato_estandar
    )

    # 5. Detección de términos vagos en el criterio (Error 18 / CA004)
    terminos_encontrados: list[dict] = []
    if catalogo_terminos_vagos:
        texto_lower = texto_limpio.lower()
        texto_sin_tildes = _strip_accents(texto_lower)

        for item in catalogo_terminos_vagos:
            t = item["termino"].lower()
            # Si el escenario ya tiene datos numéricos concretos, ignorar términos de cantidad/adecuación contextuales
            if tiene_numeros and t in _VAGOS_CONTEXTUALES_CON_DATOS:
                continue
            t_sin_tildes = _strip_accents(t)
            patron = rf"\b{re.escape(t)}\b"
            patron_sin = rf"\b{re.escape(t_sin_tildes)}\b"
            if re.search(patron, texto_lower) or re.search(patron_sin, texto_sin_tildes):
                terminos_encontrados.append(
                    {
                        "termino": item["termino"],
                        "categoria": item.get("categoria", "calidad"),
                        "sugerencia": item.get("sugerencia", "cuantificar con métrica medible"),
                    }
                )

    if not terminos_encontrados and _PATRON_FRASE_SUBJETIVA_CA.search(texto_limpio):
        m_sub = _PATRON_FRASE_SUBJETIVA_CA.search(texto_limpio)
        if m_sub:
            terminos_encontrados.append(
                {
                    "termino": m_sub.group(0).lower(),
                    "categoria": "subjetividad",
                    "sugerencia": "especificar resultado verificable con métricas o estados del sistema",
                }
            )

    # Generación de sugerencia BDD para reescritura
    sugerencia_bdd = _generar_sugerencia_criterio(
        texto_limpio, estado_bdd, tiene_dado, tiene_cuando, tiene_entonces, clausulas
    )

    # 6. Señales de la rúbrica v3: resultado no observable (error 57), lista de tareas
    #    técnicas (error 17) y datos concretos fuera de Gherkin (error 62).
    cuerpo_norm = _strip_accents(cuerpo_sin_titulo.lower())
    no_observable = bool(_PATRON_NO_OBSERVABLE.search(cuerpo_norm))
    tareas_tecnicas = es_lista_tareas_tecnicas or bool(_PATRON_TAREA_TECNICA.search(cuerpo_norm))

    return {
        "no_observable": no_observable,
        "tareas_tecnicas": tareas_tecnicas,
        "tiene_datos_concretos": tiene_numeros or tiene_comillas,
        "indice": indice,
        "texto": texto_limpio,
        "es_gherkin": es_gherkin,
        "estado_bdd": estado_bdd,
        "tiene_dado": tiene_dado,
        "tiene_cuando": tiene_cuando,
        "tiene_entonces": tiene_entonces,
        "clausulas": clausulas,
        "terminos_vagos": terminos_encontrados,
        "sugerencia_bdd": sugerencia_bdd,
        "sintaxis_no_estandar": sintaxis_no_estandar,
        "mezcla_comportamientos": mezcla_comportamientos,
        "acoplado_ui": acoplado_ui,
        "accion_humana_fisica": accion_humana_fisica,
        "acoplado_ui_o_humano": acoplado_ui_o_humano,
        "sin_datos_concretos": sin_datos_concretos,
        # Señal S12: forma Gherkin sin contenido (la emiten las rúbricas que definen CA016/CA017)
        "sin_contenido": es_gherkin and criterio_sin_contenido(clausulas),
    }


def _generar_sugerencia_criterio(
    texto_original: str,
    estado_bdd: str,
    tiene_dado: bool,
    tiene_cuando: bool,
    tiene_entonces: bool,
    clausulas: dict[str, Any],
) -> str:
    """Construye una versión sugerida en formato Gherkin válido."""
    if estado_bdd == "COMPLETO":
        return texto_original

    if estado_bdd == "NO_GHERKIN":
        limpio = texto_original.strip().rstrip(".")
        limpio_accion = re.sub(
            r"^(?:el\s+sistema\s+debe|debe\s+permitir|se\s+debe|permitir\s+que)\s*",
            "",
            limpio,
            flags=re.IGNORECASE,
        )
        return (
            f"Dado que el usuario accede a la funcionalidad,\n"
            f"Cuando ejecuta la acción de {limpio_accion.lower()},\n"
            f"Entonces el sistema procesa la solicitud exitosamente y muestra un mensaje de confirmación."
        )

    dado_text = clausulas.get("dado") or "el usuario está autenticado en el sistema"
    cuando_text = clausulas.get("cuando") or "ejecuta la acción requerida"
    entonces_text = (
        clausulas.get("entonces") or "el sistema responde con éxito y actualiza los datos"
    )

    if not tiene_dado:
        return (
            f"Dado que {dado_text},\n"
            f"Cuando {clausulas.get('cuando') or cuando_text},\n"
            f"Entonces {clausulas.get('entonces') or entonces_text}."
        )
    elif not tiene_entonces:
        return (
            f"Dado que {clausulas.get('dado') or dado_text},\n"
            f"Cuando {clausulas.get('cuando') or cuando_text},\n"
            f"Entonces el sistema confirma la operación y actualiza la vista."
        )
    elif not tiene_cuando:
        return (
            f"Dado que {clausulas.get('dado') or dado_text},\n"
            f"Cuando el usuario confirma la acción en pantalla,\n"
            f"Entonces {clausulas.get('entonces') or entonces_text}."
        )

    return texto_original


def analizar_criterios(
    criterios: list[str],
    catalogo_terminos_vagos: list[dict] | None = None,
) -> list[dict[str, Any]]:
    """
    Analiza una lista de criterios y devuelve el reporte estructurado de cada uno.
    Si un elemento de la lista contiene múltiples bloques 'Escenario X:', los separa
    para evaluar cada escenario individualmente.
    """
    criterios_expandidos: list[str] = []
    for c in criterios:
        c_str = c.strip()
        if not c_str:
            continue
        partes = [
            p.strip()
            for p in re.split(r"(?=\bEscenario\s*\d*\s*:)", c_str, flags=re.IGNORECASE)
            if p.strip()
        ]
        if len(partes) > 1:
            criterios_expandidos.extend(partes)
        else:
            criterios_expandidos.append(c_str)

    return [
        parse_criterio_bdd(c, indice=i + 1, catalogo_terminos_vagos=catalogo_terminos_vagos)
        for i, c in enumerate(criterios_expandidos)
        if c.strip()
    ]
