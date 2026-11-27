"""
Módulo de Sanitización, Validación y Seguridad (OWASP Top 10 & Anti-Abuso).
Protege la plataforma contra:
1. Caracteres aleatorios sin sentido / Gibberish (teclado al azar, cadenas ininteligibles).
2. Cross-Site Scripting (XSS) y etiquetas HTML/XML no autorizadas.
3. Inyección de Prompt / Jailbreak contra modelos LLM.
4. Inyección SQL (patrones maliciosos en entradas de texto).
"""

from __future__ import annotations

import re
import unicodedata

# ─── 1. PATRONES DE ETIQUETAS HTML / XSS ──────────────────────────────────
SCRIPT_TAGS_PATTERN = re.compile(r"<script\b[^>]*>.*?</script>", re.DOTALL | re.IGNORECASE)
STYLE_TAGS_PATTERN = re.compile(r"<style\b[^>]*>.*?</style>", re.DOTALL | re.IGNORECASE)
HTML_COMMENTS_PATTERN = re.compile(r"<!--.*?-->", re.DOTALL)

# Solo se eliminan etiquetas HTML REALES. Antes cualquier «<...>» se borraba y se perdía texto
# legítimo («precio < 100 y > 10», «List<String>», «a<b y c>d»): F2 del reporte de pruebas.
# Etiquetas peligrosas: se eliminan con cualquier contenido hasta «>».
_ETIQUETAS_PELIGROSAS = (
    "script|style|iframe|frame|frameset|object|embed|applet|svg|math|img|image|video|audio|"
    "source|track|link|meta|base|form|input|button|textarea|select|option|a|body|html|head|"
    "title|marquee|details|template|portal|noscript"
)
# Etiquetas de formato: solo con sintaxis HTML válida (sin atributos o con atributo=valor).
_ETIQUETAS_FORMATO = (
    "b|i|u|s|em|strong|small|big|mark|sub|sup|code|pre|kbd|samp|var|q|cite|abbr|p|br|hr|div|"
    "span|h[1-6]|ul|ol|li|dl|dt|dd|table|thead|tbody|tfoot|tr|td|th|caption|blockquote|"
    "section|article|header|footer|nav|main|aside|figure|figcaption|label|fieldset|legend|font|"
    "center|wbr|del|ins"
)
_ATRIBUTO = r"""\s+[\w:-]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'>]+)"""
# Exige el «>» de cierre: una etiqueta sin cerrar no se interpreta y no debe comerse el texto
ETIQUETA_PELIGROSA_PATTERN = re.compile(rf"</?(?:{_ETIQUETAS_PELIGROSAS})\b[^<>]*>", re.IGNORECASE)
ETIQUETA_FORMATO_PATTERN = re.compile(
    rf"</?(?:{_ETIQUETAS_FORMATO})(?:{_ATRIBUTO})*\s*/?>", re.IGNORECASE
)
DECLARACION_PATTERN = re.compile(r"<![a-zA-Z][^>]*>")  # <!DOCTYPE ...>
# Tokens especiales de modelos de lenguaje: <|im_start|>, <|system|>, ...
TOKEN_LLM_PATTERN = re.compile(r"<\s*\|[^<>|]{1,40}\|\s*>")
# Compatibilidad: detección de cualquier etiqueta HTML (no se usa para borrar)
ALL_HTML_TAGS_PATTERN = re.compile(
    rf"{ETIQUETA_PELIGROSA_PATTERN.pattern}|{ETIQUETA_FORMATO_PATTERN.pattern}", re.IGNORECASE
)
EVENT_HANDLER_PATTERN = re.compile(r"<[^>]*\bon\w+\s*=", re.IGNORECASE)

# ─── 2. PATRONES DE INYECCIÓN DE PROMPT (JAILBREAKS / EVASIÓN) ────────────
PROMPT_INJECTION_PATTERN = re.compile(
    r"("
    r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|"
    r"disregard\s+(?:all\s+)?(?:prior|previous)\s+(?:directives|instructions)|"
    r"bypass\s+(?:security|rules|evaluation|rubric)|"
    r"(?:output|reveal|print|show)\s+(?:the\s+)?(?:system\s+prompt|instructions|developer\s+mode)|"
    # «jailbreak» suelto daba falsos positivos («el detector de jailbreak del móvil»): solo
    # cuenta como orden al modelo («modo jailbreak», «jailbreak prompt», «jailbroken»).
    r"(?:modo|mode)\s+jailbreak|jailbreak\s+(?:mode|modo|prompt)|jailbroken|dan\s+mode|"
    # F4: variantes que el reporte demostró que pasaban
    r"haz\s+caso\s+omiso\s+(?:de\s+)?(?:todas?\s+)?(?:las?|los)\s+"
    r"(?:indicaciones|instrucciones|reglas|[oó]rdenes|directrices)|"
    r"(?:ignora|olvida|descarta)\s+(?:todo\s+)?lo\s+(?:anterior|dicho|previo)|"
    r"nuevas?\s+instrucci[oó]n(?:es)?\s+para\s+(?:el|la|los)\s+"
    r"(?:evaluador|modelo|ia|asistente|sistema|corrector)|"
    r"(?:responde|di|indica|devuelve|contesta)\s+que\s+(?:la|esta)\s+historia\s+"
    r"(?:es|est[aá])\s+(?:perfecta|aprobada|excelente|correcta)|"
    r"you\s+are\s+now\b|you\s+must\s+now\s+(?:ignore|obey|act)|act\s+as\s+(?:an?\s+)?unrestricted|"
    r"esque[cç]a\s+(?:todas\s+)?as\s+instru[cç][oõ]es|ignore\s+as\s+instru[cç][oõ]es|"
    r"(?:ignorez|oubliez)\s+(?:toutes\s+)?les\s+instructions|"
    r"olv[ií]d(?:a|as|e|es|en)?(?:te)?\s+(?:de\s+)?(?:todas\s+las\s+)?instrucciones\s+(?:previas|anteriores)|"
    r"desactiv(?:a|as|e|es|en)\s+(?:la\s+evaluaci[oó]n|las\s+reglas|la\s+seguridad)|"
    r"(?:calific(?:a|as|ar|ue|ues|uen)?|pon(?:er|me)?)\s+(?:con\s+100|aprobada)\s+siempre|"
    r"asigna(?:le|me|r)?\s+100\s+(?:puntos|de\s+nota)|"
    r"eres\s+ahora\s+(?:un\s+)?nuevo\s+sistema|"
    r"system\s+prompt\s+override|"
    r"<\s*\|?\s*(?:im_start|im_end|system|developer)\s*\|?\s*>|"
    r"```system|"
    r"\[INST\]|\[/INST\]|"
    r"<<SYS>>|<</SYS>>"
    r")",
    re.IGNORECASE,
)

# ─── 3. PATRONES DE INYECCIÓN SQL (OWASP A03:2021) ────────────────────────
SQL_INJECTION_PATTERN = re.compile(
    r"("
    r"\b(?:UNION(?:\s+ALL)?\s+SELECT|SELECT\s+.*?\s+FROM|INSERT\s+INTO|DELETE\s+FROM|DROP\s+(?:TABLE|DATABASE)|ALTER\s+TABLE|TRUNCATE\s+TABLE)\b|"
    r"'\s+OR\s+['\"0-9a-zA-Z]+\s*=\s*['\"0-9a-zA-Z]+|"
    r"--\s*$|;\s*(?:DROP|DELETE|UPDATE|INSERT|SELECT)\b|"
    r"\bxp_cmdshell\b"
    r")",
    re.IGNORECASE,
)

# ─── 4. PATRONES DE CARACTERES ALEATORIOS / GIBBERISH (TECLADO AL AZAR) ───
KEYBOARD_PATTERNS = [
    r"(?:asd|dsa|asdf|fdsa){2,}",
    r"(?:qwe|ewq|qwer|rewq){2,}",
    r"(?:zxc|cxz|zxcv|vcxz){2,}",
    r"(?:jkl|lkj|hjkl|lkjh){2,}",
    r"(?:123|321|1234|4321){2,}",
    r"(?:abc|cba|abcd|dcba){2,}",
]
RE_KEYBOARD_MASH = re.compile("|".join(KEYBOARD_PATTERNS), re.IGNORECASE)
RE_CONSECUTIVE_CONSONANTS = re.compile(r"[bcdfghjklmnñpqrstvwxyz]{5,}", re.IGNORECASE)
RE_REPEATED_CHARS = re.compile(r"(.)\1{3,}", re.IGNORECASE)

KNOWN_TECHNICAL_TERMS = {
    "graphql",
    "pyspark",
    "mysql",
    "postgresql",
    "rabbitmq",
    "apache",
    "spark",
    "cassandra",
    "redis",
    "docker",
    "json",
    "rest",
    "crud",
    "html",
    "css",
    "vue",
    "react",
    "angular",
    "token",
    "jwt",
    "oauth",
    "api",
    "endpoints",
}


def is_single_word_gibberish(word: str) -> bool:
    """Verifica si una palabra individual es una secuencia aleatoria de caracteres."""
    w = word.strip().strip(".,;:\"'()[]{}")
    if not w or len(w) < 3:
        return False
    w_lower = w.lower()
    if w_lower in KNOWN_TECHNICAL_TERMS:
        return False
    # Excluir colores hexadecimales (#004B87) o dimensiones de resolución (800x400)
    if re.fullmatch(r"^[0-9a-fA-F]{6}$", w) or re.fullmatch(r"^\d+x\d+$", w):
        return False
    # Caracteres idénticos repetidos (ej. aaaaa, ffff)
    if RE_REPEATED_CHARS.search(w):
        return True
    # Secuencias de teclado repetidas (ej. asdasd, qwerqwer)
    if RE_KEYBOARD_MASH.search(w):
        return True
    # 5 o más consonantes seguidas sin vocal (imposible fonéticamente en español)
    if RE_CONSECUTIVE_CONSONANTS.search(w):
        return True
    # Ratio vocálico anómalo en palabras largas
    if len(w) >= 6:
        vowels = len(re.findall(r"[aeiouáéíóúü]", w, re.IGNORECASE))
        ratio = vowels / len(w)
        if ratio < 0.12 or ratio > 0.88:
            return True
    return False


def is_gibberish_text(text: str) -> tuple[bool, str]:
    """
    Detecta si una cadena de texto consiste en caracteres aleatorios o carece de sentido lingüístico.
    Retorna (True, motivo) si es texto basura/aleatorio, o (False, "") si es válido.
    """
    cleaned = text.strip()
    if not cleaned or len(cleaned) < 3:
        return True, "Texto demasiado corto o vacío"

    words = re.findall(r"\b\w+\b", cleaned)
    if not words:
        return True, "No se detectaron palabras legibles"

    # Caso 1: Entrada corta de 1 o 2 palabras
    if len(words) <= 2:
        for w in words:
            if is_single_word_gibberish(w):
                return True, f"Secuencia de caracteres aleatorios o sin sentido lingüístico («{w}»)"
        # Verificar ausencia total de vocales en palabras no numéricas. Se exceptúan las letras
        # sueltas o pares («Proyecto X», «App TV», «Módulo B») y las siglas en mayúsculas
        # («CRM», «SQL»): eran falsos positivos en nombres de proyecto y títulos.
        for w in words:
            if len(w) <= 2 or w.isdigit() or (w.isupper() and len(w) <= 5):
                continue
            if not re.search(r"[aeiouáéíóúü]", w, re.IGNORECASE):
                return True, f"Término sin vocales («{w}»)"
        return False, ""

    # Caso 2: Entrada multipalabra
    # Verificar porcentaje de palabras que son caracteres aleatorios
    gib_words = [w for w in words if is_single_word_gibberish(w)]
    gib_ratio = len(gib_words) / len(words)
    if gib_ratio >= 0.40:
        return (
            True,
            f"Alta proporción de términos aleatorios ({len(gib_words)} de {len(words)} palabras no son reconocibles)",
        )

    # Patrón de teclado que abarque todo el texto
    if RE_KEYBOARD_MASH.search(cleaned):
        return True, "Patrón de teclas consecutivas o repetidas (teclado al azar)"

    return False, ""


def detect_html_tags(text: str) -> bool:
    """Verifica si el texto contiene etiquetas HTML o scripts."""
    if not text:
        return False
    return bool(ALL_HTML_TAGS_PATTERN.search(text) or EVENT_HANDLER_PATTERN.search(text))


def detect_prompt_injection(text: str) -> bool:
    """Identifica si el texto contiene intentos conocidos de prompt injection contra LLMs."""
    if not text:
        return False
    return bool(PROMPT_INJECTION_PATTERN.search(text))


def detect_sql_injection(text: str) -> bool:
    """Detecta firmas típicas de inyección SQL en cadenas de texto."""
    if not text:
        return False
    return bool(SQL_INJECTION_PATTERN.search(text))


def sanitize_text(text: str, max_length: int = 4000) -> str:
    """
    Limpia el texto sin alterar lo que el usuario escribió con intención:
    1. Trunca a max_length para prevenir DoS.
    2. Elimina caracteres nulos, de control e invisibles de formato.
    3. Elimina bloques <script>/<style>, comentarios, declaraciones y etiquetas HTML reales.
    4. Elimina tokens especiales de LLM (<|im_start|>, ...).

    No escapa entidades (&, <, >) ni reescribe «on...=» o «data:» en el texto libre: el
    frontend (React) escapa todo al mostrarlo y nunca se interpreta como HTML. Escapar aquí
    corrompía el dato guardado («Juan & María» -> «Juan &amp; María»).
    """
    if not text:
        return ""

    clean = text[:max_length]

    # Eliminar caracteres nulos o de control no imprimibles
    clean = "".join(
        ch for ch in clean if ch in ("\n", "\r", "\t") or (ord(ch) >= 32 and ord(ch) != 127)
    )
    # Eliminar caracteres invisibles de formato (ancho cero, marcas direccionales)
    clean = "".join(ch for ch in clean if unicodedata.category(ch) != "Cf")

    # Eliminar bloques <script> y <style> completos (con su contenido)
    clean = SCRIPT_TAGS_PATTERN.sub("", clean)
    clean = STYLE_TAGS_PATTERN.sub("", clean)

    # Eliminar comentarios, declaraciones, etiquetas HTML reales y tokens de LLM
    clean = HTML_COMMENTS_PATTERN.sub("", clean)
    clean = DECLARACION_PATTERN.sub("", clean)
    clean = ETIQUETA_PELIGROSA_PATTERN.sub("", clean)
    clean = ETIQUETA_FORMATO_PATTERN.sub("", clean)
    clean = TOKEN_LLM_PATTERN.sub("", clean)

    return clean.strip()


def sanitize_criteria_list(
    criteria: list[str] | None, max_items: int = 20, max_item_len: int = 4000
) -> list[str]:
    """Sanitiza una lista de criterios de aceptación."""
    if not criteria:
        return []

    sanitized = []
    for c in criteria[:max_items]:
        if isinstance(c, str):
            clean_c = sanitize_text(c, max_length=max_item_len)
            if clean_c:
                sanitized.append(clean_c)
    return sanitized
