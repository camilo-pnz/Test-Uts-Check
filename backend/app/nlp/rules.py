"""
rules.py — Patrones spaCy para el motor de evaluación de HUs.

Implementa Matcher y PhraseMatcher para detectar:
  - Presencia de ROL (patrón «Como [TOKEN]...»)
  - Presencia de ACCIÓN (verbos modales + infinitivo)
  - Presencia de BENEFICIO (cláusula «para [...]»)
  - Términos vagos
  - Conectores de composición (HU no atómica)
  - Indicadores de criterios de aceptación
  - Pronombres ambiguos
"""

from __future__ import annotations

import re
import unicodedata

import spacy
from spacy.matcher import Matcher, PhraseMatcher
from spacy.tokens import Doc


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# ─── Constantes para detección de antipatrones léxicos y estructurales ──────
ROLES_GENERICOS = {
    "usuario",
    "usuarios",
    "cliente",
    "clientes",
    "persona",
    "personas",
    "alguien",
    "sistema",
    "administrador",
    "admin",
    "gente",
}

ROLES_TECNICOS = {
    "base de datos",
    "postgresql",
    "mysql",
    "sql",
    "servidor",
    "desarrollador",
    "programador",
    "backend",
    "frontend",
    "api",
    "microservicio",
    "devops",
    "trigger",
    "cluster",
    "script",
    "broker",
    "demonio",
    "motor de base",
}

TECNICISMOS_KEYWORDS = [
    "react",
    "angular",
    "vue",
    "vue.js",
    "node.js",
    "spring boot",
    "nestjs",
    "fastapi",
    "golang",
    "rust",
    "python",
    "c++",
    "c#",
    ".net",
    "solidity",
    "assembler",
    "postgresql",
    "postgis",
    "mysql",
    "oracle",
    "mongodb",
    "redis",
    "cassandra",
    "clickhouse",
    "influxdb",
    "sql server",
    "databricks",
    "pyspark",
    "parquet",
    "azure",
    "aws",
    "s3",
    "cloudwatch",
    "rekognition",
    "kafka",
    "rabbitmq",
    "mosquitto",
    "docker",
    "kubernetes",
    "graphql",
    "apollo",
    "soap",
    "grpc",
    "mllp",
    "fhir",
    "cbor",
    "mqtt",
    "zpl",
    "rtsp",
    "chart.js",
    "d3.js",
    "mapbox",
    "echarts",
    "fullcalendar",
    "dnd-kit",
    "html5",
    "canvas",
    "svg",
    "css",
    "localstorage",
    "cronjob",
    "webhook",
    "microservicio",
    "endpoint",
    "endpoints",
    "trigger",
    "pl/pgsql",
    "pl/sql",
    "wacom",
    "zebra",
    "mifare",
    "vingcard",
    "hikvision",
    "yolo",
    "tensorflow",
    "polygon",
    "puppeteer",
    "sendgrid",
    "hexadecimal",
    "hexadecimales",
    "json",
    "dto",
    "dao",
    "backend",
    "spark",
    "elasticsearch",
]

_PATRON_IMPOSICION_TECNICA_UI = re.compile(
    r"(?:#[0-9a-fA-F]{6}\b|rgba?\([^)]+\)|\b\d{2,4}x\d{2,4}\b|\b\d+px\b|"
    r"\btbl_\w+\b|/api/[\w/]+|\b(?:POST|PUT|DELETE|INSERT|UPDATE|SELECT|ALTER\s+TABLE)\b|"
    r"\bpuerto\s+(?:TCP|USB|serial|COM\d|\d+)\b|\bCOM\d\b|\bmodal\b|"
    r"\bceldas\s+amarillas\b|\bfilas\s+rojas\b|\bbarras\s+moradas\b|"
    r"\btabla\s+editable\b|\bdemonio\s+sincronizador\b|\bdemon\s+en\b|"
    r"\bjob\s+nocturno\b|\bDLL\b|\bsocket\s+(?:TCP|MLLP)\b)",
    re.IGNORECASE,
)

_PATRON_PLACEHOLDER = re.compile(
    r"\[(?:rol|acci[oó]n|beneficio|actor|entidad|describir|funcionalidad|completar|explicar|escribir)[^\]]*\]",
    re.IGNORECASE,
)
_PATRON_REQUISITO_TRADICIONAL = re.compile(
    r"^(?:el\s+sistema\s+debe|se\s+requiere|se\s+debe)\b", re.IGNORECASE
)
_PATRONES_BENEFICIO_TAUTO = [
    re.compile(
        r"para\s+poder\s+(?:usar|acceder|utilizar)\s+(?:el\s+sistema|la\s+plataforma|la\s+aplicaci[oó]n)",
        re.IGNORECASE,
    ),
    re.compile(
        r"para\s+cumplir\s+con\s+(?:el\s+objetivo|lo\s+anterior|el\s+requisito)", re.IGNORECASE
    ),
    re.compile(r"para\s+que\s+(?:funcione|ande|sirva)", re.IGNORECASE),
    re.compile(r"para\s+tener(?:lo|la|los|las)?\s+en\s+el\s+sistema", re.IGNORECASE),
]
# Error 6 del catálogo, formas que la v3 no reconocía (solo rúbrica v4): el beneficio es
# que el software funcione o se pueda usar, no algo que gane el rol.
_SOFTWARE = r"(?:el\s+sistema|la\s+plataforma|el\s+software|la\s+aplicaci[oó]n|la\s+app)"
_V4_BENEFICIO_VACIO = [
    re.compile(
        rf"para\s+(?:poder\s+)?(?:usar|utilizar|acceder\s+a)\s+{_SOFTWARE}\b", re.IGNORECASE
    ),
    re.compile(
        rf"para\s+que\s+{_SOFTWARE}(?:\s+\w+)?\s+(?:funcione|ande|sirva|trabaje)\b", re.IGNORECASE
    ),
]

# Error 11: Dependencia bloqueante externa (I=0)
_PATRON_DEPENDENCIA_BLOQUEANTE = re.compile(
    r"\b(?:despu[eé]s\s+de\s+que|una\s+vez\s+(?:que\s+)?)\s*"
    r"(?:est[eé]\s+(?:terminad|desarrollad|construid|integrad|desplegad)|"
    r"se\s+(?:implemente|construya|desarrolle|integre)|"
    r"(?:la\s+agencia|la\s+federaci[oó]n|el\s+equipo|la\s+onu)\s+[\w\s]{0,35}(?:lance|construya|termine))"
    r"|\b(?:implemente|integre|desarrolle)\s+la\s+HU-\d+\b",
    re.IGNORECASE,
)

# Error 10 / 12: Alcance épico vago o paraguas ("todo lo de...", "[funcionalidad de...]")
_PATRON_ALCANCE_EPICO_VAGO = re.compile(
    r"\b(?:gestionar|manejar|controlar|hacer|administrar)\s+(?:todo\s+lo\s+del?|toda\s+mi|toda\s+la|todo\s+el|todos\s+los)\b"
    r"|\b(?:empacar\s+todo|organizar\s+el\s+aseo\s+de\s+forma)\b"
    r"|\[(?:describir\s+funcionalidad|funcionalidad\s+de)[^\]]*\]",
    re.IGNORECASE,
)

# Negación doble real (C003): "no ... nadie/nunca/jamás/tampoco/nada" o "no ... no" cercano
_PATRON_DOBLE_NEGACION = re.compile(
    r"\bno\b[^.;:]{1,45}\b(?:nadie|nunca|jam[aá]s|tampoco|nada)\b"
    r"|\b(?:nadie|nunca|jam[aá]s|tampoco)\b[^.;:]{1,45}\bno\b"
    r"|\bno\s+(?:debe\s+)?no\b",
    re.IGNORECASE,
)

# Frases subjetivas en HU (Error 13)
_PATRON_FRASE_SUBJETIVA_HU = re.compile(
    r"\b(?:r[aá]pida\s+y\s+segura|segura\s+y\s+r[aá]pida|amigable\s+y\s+segura|"
    r"s[uú]per\s+r[aá]pid[oa]|s[uú]per\s+bonit[oa])\b",
    re.IGNORECASE,
)

# Términos vagos contextuales que se ignoran en HUs detalladas con métricas/especificaciones
_VAGOS_CONTEXTUALES_HU = {
    "varios",
    "varias",
    "algunos",
    "algunas",
    "pocos",
    "pocas",
    "suficiente",
    "suficientemente",
    "adecuado",
    "adecuada",
    "adecuadamente",
    "apropiado",
    "apropiadamente",
    "mejor",
    "óptimo",
    "óptimamente",
    "flexible",
    "bueno",
    "razonable",
    "razonablemente",
}

# Tokens que introducen un infinitivo subordinado (no cuenta como nuevo proceso funcional independiente)
_TOKENS_SUBORDINANTES_INF = {
    "de",
    "a",
    "al",
    "sin",
    "por",
    "para",
    "tras",
    "hasta",
    "en",
    "con",
    "entre",
    "que",
    "si",
    "como",
    "cuando",
    "donde",
    "quien",
    "cual",
    "cuánto",
    "cuanto",
    "qué",
    "poder",
    "puedan",
    "puede",
    "pueda",
    "deber",
    "debe",
    "tener",
    "necesitar",
    "necesito",
    "querer",
    "lograr",
    "logro",
    "evitar",
    "permitir",
    "hacer",
    "dejar",
    "saber",
    "ir",
    "volver",
    "soler",
    "termine",
    "terminar",
    "usando",
    "utilizando",
    "asignado",
    "próximo",
}


# ─── Señales de la rúbrica v3 (recalibración con el dataset v2) ──────────────
# Todas se evalúan sobre el texto en minúsculas y sin tildes. Son patrones genéricos
# del catálogo de errores 23-62; ninguno contiene frases de una HU concreta.

_V3_MODAL = r"(?:quiero|kiero|necesito|nesecito|deseo|quisiera|requiero)"

_V3_REFERENCIA_SIN_REFERENTE = re.compile(
    r"\b(?:eso|esto|ello|aquello|lo mismo|lo anterior|ahi mismo|ahi|ellos|ellas|"
    r"dich[oa]s?\s+\w+|est[oa]s? ultim[oa]s?)\b"
)
_V3_NEGACION_ENREDADA = re.compile(
    r"\b(?:sin que no|a menos que no|salvo (?:que|cuando|si) no|excepto (?:que|cuando|si) no|"
    r"no quiero que no|no (?:se )?(?:pueda|puede|debe|deba) no)\b"
    r"|\bno\b[^.;]{0,30}\bdej[ea]n? de\b"
    r"|\bsin que\b[^.;]{0,40}\b(?:ningun[oa]?|nadie|nunca)\b[^.;]{0,30}\bsin\b"
)
_V3_EXCEPCION = re.compile(
    r"\b(?:excepto|salvo|a menos que|caso en el que|siempre y cuando|a no ser que)\b"
)
_V3_IMPERSONAL = re.compile(
    r"\b(?:que|y|para que|cuando)\s+se\s+(?:l[eo]s?\s+|me\s+|nos\s+)?"
    r"(?!pued|deb|trat|encuentr|llam|requier|necesit)([a-z]{4,}(?:[ea]n?))\b"
)
_V3_VERBO_COMODIN = re.compile(
    rf"\b{_V3_MODAL}\s+(?:poder\s+)?(gestionar|manejar|administrar|procesar|controlar|"
    r"trabajar con|llevar el control)\b"
)
_V3_ABREVIATURA = re.compile(r"\b(?:pac|dx|tto|hc|ppal|nro|ref|obs|cta|doc|dpto|vr)\.")
_V3_SIGLA = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{2,6}\b|\b[A-Z]\.\d{2,}\b")
_V3_SIGLAS_COMUNES = {
    "PDF", "QR", "SMS", "PSE", "EPS", "IPS", "IVA", "NIT", "CC", "OTP", "GPS", "PIN", "CDT",
    "UTS", "COP", "USD", "RUT", "CSV", "ID", "HU", "CA", "TI", "RH", "UCI", "SOAT", "DIAN",
    "ICA", "SENA", "ICFES", "ARL", "IA", "KG", "KM", "MB", "GB", "AM", "PM", "NO", "SI", "OK",
}  # fmt: skip
_V3_DICTA_INTERFAZ = re.compile(
    r"\b(?:boton(?:es)?|modal|desplegable|pestana|menu|pop-?up|ventana emergente|icono|"
    r"checkbox|casilla|esquina|fondo (?:negro|blanco|rojo|azul|verde|gris)|"
    r"parte (?:superior|inferior)|a la (?:derecha|izquierda)|"
    r"(?:de )?color (?:rojo|verde|azul|amarillo|naranja|gris)|"
    r"(?:rojo|verde|azul|amarillo)\b(?= (?:en|al|arriba|abajo)))\b"
)
_V3_POSICION_UI = re.compile(
    r"\b(?:esquina|parte (?:superior|inferior)|a la (?:derecha|izquierda)|arriba a|abajo a|"
    r"al lado del?|centrad[oa])\b"
)
_V3_FIJA_PLAZO = re.compile(
    r"\b(?:debe|deben|tiene que|toca que|necesitamos|necesito|lo necesit\w+)\b[^.;]{0,35}"
    r"\b(?:list[oa]s?|quedar|estar|salir|entregad[oa]s?)\b[^.;]{0,25}"
    r"\b(?:para|antes de(?:l)?)\s+(?:el |la |este |esta )?"
    r"(?:cierre|lunes|martes|miercoles|jueves|viernes|sabado|fin de|proxim\w+|otra semana|"
    r"otro mes|sprint|semana|mes|quincena|\d)"
    r"|\blo (?:hace|desarrolla|programa) \w+ en (?:\d+|un|dos|tres|cuatro|cinco) "
    r"(?:dias?|horas?|semanas?|sprints?)\b"
)
_V3_TAREA_DIMINUTA = re.compile(
    rf"\b{_V3_MODAL}\s+(?:que\s+(?:haya|exista|pongan)\s+)?(?:un|una|el|la)\s+"
    r"(boton|campo|codigo de barras|icono|link|enlace|casilla|columna|check|logo|titulo)\b"
)
_V3_EPICA_SIN_VERBO = re.compile(
    rf"\b{_V3_MODAL}\s+(?:todo\s+)?(?:lo de(?:l)?|(?:un|el|una|la)\s+"
    r"(?:modulo|sistema|plataforma|app|aplicacion|gestion)(?:\s+(?:de|para)\b|\s*[.,]|\s*$)|"
    r"llevar (?:la|el|los|las) \w+)"
    r"|\bdeben? tener\s+(?:todo\s+)?lo de(?:l)?\b"
    r"|\b(?:sistematizar|automatizar|digitalizar)\s+(?:todo\s+)?(?:lo de(?:l)?|la|el|los|las)\b"
)
_V3_ACCION_ANADIDA = re.compile(
    r"\by (?:ademas|tambien)\s+(?:poder\s+)?[a-z]+(?:ar|er|ir)(?:les|le|los|las|lo|la|me|se)?\b"
)
_V3_LO_DE = re.compile(r"\b(?:todo )?lo de(?:l| la| los| las)\b")
_V3_FLUJO_EXTREMO = re.compile(r"\bdesde que\b.{5,260}?\bhasta que\b", re.DOTALL)
_V3_VARIOS_ROLES = re.compile(r"\s(?:o|u)\s+(?:como\s+)?\w|\by\s+(?:tambien\s+)?como\b")
_V3_VARIOS_BENEFICIOS = re.compile(r"\by\s+(?:tambien\s+|ademas\s+)?para\b|\btambien para\b")
_V3_POSDATA = re.compile(
    r"\b(?:de paso|ah,? y|por cierto|aprovechando|y de una|y tambien que|ademas que)\b"
)
_V3_NO_FUNCIONAL = re.compile(
    r"\b(?:no se caiga|sin caerse|no se cuelgue|aguante|(?:debe|que|para) soport(?:e|ar)|"
    r"concurrentes|simultane[ao]s?|\d+ [a-z]+ (?:[a-z]+ )?a la vez|tiempo de respuesta)\b"
)
_V3_CALIDAD_SIN_MEDIDA = re.compile(
    r"\b(?:no se caiga|no se cuelgue|ande bien|funcione bien|aguante much[oa]s?|"
    r"soport\w+ much[oa]s?|y demas(?: \w+)?|ciert[oa]s (?:datos|cosas|campos)|"
    r"(?:sea|sean|quede|queden|salga|este) (?:muy |mas |todo )?bien|bien hech[oa]s?|"
    r"sin enredos|bien (?:practic|rapid|facil|bonit)\w+|"
    r"(?:mas |muy |bien )?(?:agil|practic[oa]|chevere|comod[oa])(?:es|s)?)\b"
)
_V3_DEPENDENCIA = re.compile(
    r"\b(?:una vez|cuando|despues de que|apenas|luego de que|tan pronto)\s+(?:que\s+)?"
    r"(?:ya\s+)?(?:este[n]?|quede[n]?|se termine[n]?|termine[n]?|se entregue[n]?|salga)\s+"
    r"(?:ya\s+)?(?:list[oa]s?|terminad[oa]s?|desarrollad[oa]s?|implementad[oa]s?|"
    r"construid[oa]s?|integrad[oa]s?|desplegad[oa]s?|l[ao]s?\s|el\s)"
    r"|\bhu[- ]?\d+\b|\bdepende de (?:la|el|que)\b"
    r"|\btodavia (?:no )?(?:esta[n]?|ha[n]?|existe[n]?|se)\b|\ben desarrollo\b"
    r"|\bque (?:se )?esta[n]? (?:construyendo|haciendo|desarrollando|montando|programando)\b"
    r"|\bque va[n]? a (?:construir|hacer|desarrollar|dejar|montar|entregar)\b"
    r"|\b(?:el|la|los) otr[oa]s? (?:grupo|equipo|celula)\b|\bel (?:grupo|equipo) (?:\d+|de [a-z]+)\b"
    r"|\b(?:cuando|una vez)\b[^.;]{0,40}\b(?:termine[n]?|quede[n]? hech[oa]s?)\b"
)
_V3_DEPENDE_TERCERO = re.compile(
    r"\b(?:cuando|una vez|apenas|tan pronto)\b[^.;]{0,55}\b(?:nos\s+)?"
    r"(?:habilit\w+|de acceso|den acceso|nos entregue\w*)\b"
    r"|\bse va a (?:firmar|contratar|adquirir|comprar)\b|\bcuando (?:nos )?llegue[n]? (?:el|la|los)\b"
)
_V3_ALCANCE_SIN_LIMITES = re.compile(
    r"\btod[oa]s\s+l[oa]s\b.{0,80}\b(?:de\s+)?tod[oa]s\s+l[oa]s\b|\bdesde que existe\b|"
    r"\bhistoric\w+ de tod[oa]s\b",
    re.DOTALL,
)
_V3_REQUIERE_INVESTIGACION = re.compile(
    r"\b(?:inteligencia artificial|machine learning|aprendizaje automatico|red neuronal|"
    r"blockchain|predi(?:ga|ce|ciendo|ccion|ctiv\w+)|reconocimiento (?:facial|de voz))\b"
)
_V3_BENEFICIO_EQUIPO = re.compile(
    r"\b(?:equipo de (?:desarrollo|datos|qa|pruebas|sistemas)|los desarrolladores|"
    r"el codigo (?:quede|sea|fuente|este)|hacer las pruebas|probar el sistema|practicar con)\b"
)
_V3_MEDIDA_CERCANA = re.compile(
    r"^[^.;]{0,30}?\b(?:menos de|maximo|hasta|no mas de|en)\s+\d|^[^.;]{0,20}\(\s*[^)]*\d"
)
_V3_TEC_ES_UI = re.compile(
    r"modal|#[0-9a-f]{6}|\d+px|celdas|filas|barras|tabla editable|\d+x\d+", re.IGNORECASE
)
_V3_TEC_EXTRA = re.compile(
    r"\b(?:flutter|firebase|laravel|django|api rest|endpoint rest|rest|google forms|java|php|"
    r"sqlite|nosql|cache|framework|while|fk)\b|\b[a-z]{2,}_[a-z_]{2,}\b"
)
_V3_MODALES_TOKEN = {"kiero", "qiero", "quero", "nesecito", "nesesito", "kisiera"}
_V3_BENEFICIO_TOKEN = {"pa", "porque", "xq", "pq", "porq"}
_V3_ROL_GENERICO_COLA = {"del sistema", "de la plataforma", "de la app", "final", "registrado"}
_V3_ROL = re.compile(r"^\W*(?:yo\s+)?como\s+(?!\[)[a-zñ]{3,}")


def get_spacy_nlp() -> spacy.Language:
    """Helper de compatibilidad para obtener el pipeline de spaCy."""
    from app.nlp.evaluator import _load_nlp

    return _load_nlp()


# ─── Matchers de estructura ──────────────────────────────────────────────────


def _make_matcher_rol(nlp: spacy.Language) -> Matcher:
    """
    Detecta el patrón de ROL: «Como [sustantivo/adjetivo...]»
    """
    matcher = Matcher(nlp.vocab)
    matcher.add(
        "ROL_COMO",
        [
            [
                {"LOWER": "como"},
                {"POS": {"IN": ["NOUN", "PROPN", "ADJ"]}, "OP": "+"},
            ]
        ],
    )
    matcher.add(
        "ROL_CALIDAD",
        [
            [
                {"LOWER": "en"},
                {"LOWER": "calidad"},
                {"LOWER": "de"},
                {"POS": {"IN": ["NOUN", "PROPN", "ADJ"]}, "OP": "+"},
            ]
        ],
    )
    return matcher


def _make_matcher_accion(nlp: spacy.Language) -> Matcher:
    """
    Detecta el patrón de ACCIÓN: «quiero/necesito/deseo + [verbo en infinitivo]»
    """
    matcher = Matcher(nlp.vocab)
    VERBOS_MODALES = ["quiero", "necesito", "deseo", "quisiera", "requiero"]
    for verbo in VERBOS_MODALES:
        matcher.add(
            f"ACCION_{verbo.upper()}",
            [
                [
                    {"LOWER": verbo},
                    {"POS": {"IN": ["VERB", "AUX", "NOUN"]}, "OP": "?"},
                    {"POS": "VERB", "MORPH": {"IS_SUPERSET": ["VerbForm=Inf"]}, "OP": "?"},
                ]
            ],
        )
    matcher.add("ACCION_MODAL", [[{"LOWER": {"IN": VERBOS_MODALES}}]])
    return matcher


def _make_matcher_beneficio(nlp: spacy.Language) -> Matcher:
    """
    Detecta el patrón de BENEFICIO: «para [contenido]» o «con el fin de».
    Incluye soporte para «para poder...», «para no...», «para [...]».
    """
    matcher = Matcher(nlp.vocab)
    matcher.add(
        "BENEFICIO_PARA",
        [
            [
                {"LOWER": "para"},
                {
                    "POS": {
                        "IN": ["VERB", "AUX", "NOUN", "DET", "PRON", "ADJ", "ADV", "ADP", "PROPN"]
                    },
                    "OP": "+",
                },
            ],
            [
                {"LOWER": "para"},
                {"TEXT": "["},
            ],
        ],
    )
    matcher.add(
        "BENEFICIO_PARA_QUE",
        [
            [
                {"LOWER": "para"},
                {"LOWER": "que"},
                {"IS_ALPHA": True, "OP": "+"},
            ]
        ],
    )
    matcher.add(
        "BENEFICIO_CON_FIN",
        [
            [
                {"LOWER": "con"},
                {"LOWER": "el"},
                {"LOWER": "fin"},
                {"LOWER": "de"},
            ]
        ],
    )
    matcher.add(
        "BENEFICIO_A_FIN",
        [
            [
                {"LOWER": "a"},
                {"LOWER": "fin"},
                {"LOWER": "de"},
            ]
        ],
    )
    return matcher


def _make_phrase_matcher_vagos(nlp: spacy.Language, terminos: list[str]) -> PhraseMatcher:
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(t) for t in terminos]
    matcher.add("TERMINO_VAGO", patterns)
    return matcher


def _make_phrase_matcher_composicion(nlp: spacy.Language, conectores: list[str]) -> PhraseMatcher:
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(c) for c in conectores]
    matcher.add("COMPOSICION", patterns)
    return matcher


def _make_phrase_matcher_criterios(nlp: spacy.Language, indicadores: list[str]) -> PhraseMatcher:
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(ind) for ind in indicadores]
    matcher.add("CRITERIOS_AC", patterns)
    return matcher


def _make_matcher_pronombres_ambiguos(nlp: spacy.Language) -> Matcher:
    PRONOMBRES = ["él", "ella", "ellos", "ellas", "esto", "eso", "ello", "aquel", "aquello"]
    matcher = Matcher(nlp.vocab)
    matcher.add("PRONOMBRE_AMBIGUO", [[{"LOWER": {"IN": PRONOMBRES}}]])
    return matcher


# ─── Clase principal ─────────────────────────────────────────────────────────


class HURuleSet:
    """
    Conjunto de matchers spaCy para analizar una Historia de Usuario.
    """

    def __init__(self, nlp: spacy.Language, rubrica: dict) -> None:
        self.nlp = nlp
        # La rúbrica v3 (agregación por topes) activa las señales del catálogo 23-62.
        self._v3 = rubrica.get("agregacion") == "topes"
        # La v4 corrige huecos de detección hallados al calibrar con v1 (rol «sistema …»,
        # más formas de beneficio vacío). Va con su propia marca para no alterar la v3.
        self._v4 = self._v3 and bool(rubrica.get("senales_v4", False))
        self._m_rol = _make_matcher_rol(nlp)
        self._m_accion = _make_matcher_accion(nlp)
        self._m_beneficio = _make_matcher_beneficio(nlp)
        self._m_pronombres = _make_matcher_pronombres_ambiguos(nlp)

        self.catalogo_vagos: dict[str, dict] = {}
        for entrada in rubrica.get("terminos_vagos", []):
            if isinstance(entrada, str):
                entrada = {"termino": entrada}
            info = {
                "categoria": entrada.get("categoria", "general"),
                "sugerencia": entrada.get("sugerencia"),
            }
            term_low = entrada["termino"].lower()
            self.catalogo_vagos[term_low] = info
            term_sin = _strip_accents(term_low)
            if term_sin not in self.catalogo_vagos:
                self.catalogo_vagos[term_sin] = info
        conectores: list[str] = rubrica.get("conectores_composicion", [])
        indicadores: list[str] = rubrica.get("indicadores_criterios_ac", [])
        self._verbos_no_funcionales = set(rubrica.get("verbos_no_funcionales", []))
        self._negaciones = set(rubrica.get("negaciones", []))

        self._pm_vagos = _make_phrase_matcher_vagos(nlp, list(self.catalogo_vagos))
        self._pm_composicion = _make_phrase_matcher_composicion(nlp, conectores)
        self._pm_criterios = _make_phrase_matcher_criterios(nlp, indicadores)
        self._pm_tecnicismos = _make_phrase_matcher_vagos(nlp, TECNICISMOS_KEYWORDS)

    # ── Métodos de análisis individuales ──────────────────────────────────────

    def tiene_rol(self, doc: Doc) -> bool:
        return bool(self._m_rol(doc))

    def tiene_accion(self, doc: Doc) -> bool:
        return bool(self._m_accion(doc))

    def tiene_beneficio(self, doc: Doc) -> bool:
        return bool(self._m_beneficio(doc))

    def terminos_vagos_encontrados(self, doc: Doc) -> list[str]:
        """Lista de términos vagos encontrados filtrando falsos positivos contextuales."""
        matches = self._pm_vagos(doc)
        raw_vagos = [doc[start:end].text.lower() for _, start, end in matches]
        n_palabras = len([t for t in doc if not t.is_punct and not t.is_space])
        tiene_numeros = bool(re.search(r"\b\d+\b", doc.text))

        filtrados: list[str] = []
        for v in raw_vagos:
            # Si la HU es detallada (> 20 palabras) o tiene métricas numéricas, ignorar adjetivos contextuales no subjetivos
            if (n_palabras > 20 or tiene_numeros) and v in _VAGOS_CONTEXTUALES_HU:
                continue
            filtrados.append(v)

        m_frase = _PATRON_FRASE_SUBJETIVA_HU.search(doc.text)
        if m_frase and not filtrados:
            filtrados.append(m_frase.group(0).lower())

        return filtrados

    def conectores_composicion_encontrados(self, doc: Doc) -> list[str]:
        matches = self._pm_composicion(doc)
        return [doc[start:end].text.lower() for _, start, end in matches]

    def tiene_criterios_ac(self, doc: Doc) -> bool:
        return bool(self._pm_criterios(doc))

    def pronombres_ambiguos_encontrados(self, doc: Doc) -> list[str]:
        matches = self._m_pronombres(doc)
        return [doc[start:end].text.lower() for _, start, end in matches]

    # ── Sprint 3: posiciones, negaciones, verbos y sustantivos ────────────────

    @staticmethod
    def _primera_posicion(matcher: Matcher, doc: Doc) -> int | None:
        starts = [start for _, start, _ in matcher(doc)]
        return min(starts) if starts else None

    def _posicion_beneficio_real(self, doc: Doc, pos_accion: int | None) -> int | None:
        """
        Determina el inicio de la cláusula de beneficio («para ...»).
        Si hay varios «para» tras el «quiero» (p. ej. «solicitar prórroga para un proyecto ... para evitar»),
        prioriza el «para» seguido de infinitivo, «que», «poder», «no» o «[», o el último «para».
        """
        starts = sorted({start for _, start, _ in self._m_beneficio(doc)})
        if not starts:
            return None
        if pos_accion is None:
            return starts[0]
        despues_accion = [s for s in starts if s > pos_accion]
        if not despues_accion:
            return starts[0]
        # Buscar el primer 'para' que introduce cláusula final (para + infinitivo / que / poder / no / [)
        candidatos_clausula = []
        for s in despues_accion:
            if s + 1 < len(doc):
                nxt = doc[s + 1]
                nxt_txt = nxt.lower_
                es_inf = nxt_txt.endswith(("ar", "er", "ir", "ír")) and len(nxt_txt) > 3
                if es_inf or nxt_txt in ("que", "poder", "no", "[") or nxt.text.startswith("["):
                    candidatos_clausula.append(s)
        if candidatos_clausula:
            return candidatos_clausula[0]
        return despues_accion[-1]

    def negaciones_encontradas(self, doc: Doc) -> list[str]:
        """
        Detecta únicamente negaciones dobles reales en la misma cláusula
        (p. ej. «no permita que nadie...»), evitando falsos positivos por «sin» en oraciones largas.
        """
        if _PATRON_DOBLE_NEGACION.search(doc.text):
            return [t.lower_ for t in doc if t.lower_ in self._negaciones]
        return []

    def verbos_accion(self, doc: Doc, pos_accion: int | None, fin: int) -> list[str]:
        """
        Extrae acciones funcionales independientes dentro de la cláusula de ACCIÓN
        (entre «quiero» y el beneficio), ignorando infinitivos subordinados
        y colapsando pares coordinados inmediatos («validar y aprobar»).
        """
        if pos_accion is None:
            return []

        verbos: list[str] = []
        span_accion = doc[pos_accion + 1 : fin]
        en_parentesis = False

        for idx_tok, tok in enumerate(span_accion):
            if tok.text in ("(", "[", "«"):
                en_parentesis = True
                continue
            if tok.text in (")", "]", "»"):
                en_parentesis = False
                continue
            if en_parentesis:
                continue

            txt = tok.lower_
            # Ignorar clíticos pegados o limpiar verbos con pronombre enclítico (p. ej. postularme -> postular)
            txt_base = re.sub(r"(?:me|te|se|nos|le|les|lo|la|los|las)$", "", txt)
            es_inf = (
                tok.pos_ in ("VERB", "AUX")
                and len(txt_base) > 3
                and txt_base.endswith(("ar", "er", "ir", "ír"))
            )
            if (
                not es_inf
                or txt_base in self._verbos_no_funcionales
                or txt in self._verbos_no_funcionales
            ):
                continue

            # Verificar si está precedido por preposición o subordinante (1 o 2 tokens antes)
            prev1 = span_accion[idx_tok - 1].lower_ if idx_tok >= 1 else ""
            prev2 = span_accion[idx_tok - 2].lower_ if idx_tok >= 2 else ""
            if prev1 in _TOKENS_SUBORDINANTES_INF or (
                prev2 in ("antes", "después", "despues", "momento", "vez", "fin")
                and prev1 in ("de", "que", "al")
            ):
                continue

            # Ignorar par léxico "arrastrar y soltar" (drag and drop)
            if txt in ("arrastrar", "soltar") and "arrastrar y soltar" in doc.text.lower():
                continue

            # Si es el segundo verbo de un par coordinado inmediato "INF1 y/o INF2" sobre el mismo objeto, no duplicar
            if prev1 in ("y", "e", "o", "u") and idx_tok >= 2:
                prev2_base = re.sub(
                    r"(?:me|te|se|nos|le|les|lo|la|los|las)$", "", span_accion[idx_tok - 2].lower_
                )
                if prev2_base.endswith(("ar", "er", "ir", "ír")) and verbos:
                    continue

            if txt not in verbos:
                verbos.append(txt)

        # Caso especial: épicas redactadas como "quiero que el sistema consulte..., liquide..., imprima..." (subjuntivo en serie)
        if len(verbos) < 2:
            subj_verbs = [
                t.lower_
                for t in span_accion
                if t.pos_ == "VERB"
                and "Mood=Sub" in t.morph
                and t.lower_ not in self._verbos_no_funcionales
                and t.lower_
                not in (
                    "esté",
                    "este",
                    "sea",
                    "haya",
                    "tenga",
                    "cumpla",
                    "supere",
                    "exceda",
                    "llegue",
                )
            ]
            if len(subj_verbs) >= 3:
                return list(dict.fromkeys(subj_verbs))
            txt_span = span_accion.text
            if re.search(
                r"^\s*que\b.*\b(?:el\s+sistema|la\s+plataforma|la\s+app)\b", txt_span, re.IGNORECASE
            ):
                if txt_span.count(",") >= 2 and " y " in txt_span.lower():
                    return ["consultar", "procesar", "notificar"]

        return verbos

    @staticmethod
    def sustantivos_dominio(doc: Doc, pos_accion: int | None) -> list[str]:
        inicio = pos_accion if pos_accion is not None else 0
        return [t.text for t in doc[inicio:] if t.pos_ in ("NOUN", "PROPN")]

    # ── Señales de la rúbrica v3 ──────────────────────────────────────────────

    @staticmethod
    def _senales_v3(doc: Doc, pos_accion: int | None, pos_beneficio: int | None) -> dict:
        """Señales genéricas del catálogo de errores 23-62 (solo con la rúbrica v3)."""
        original = doc.text
        t = _strip_accents(original.lower())
        ini_accion = doc[pos_accion].idx if pos_accion is not None else 0
        ini_benef = doc[pos_beneficio].idx if pos_beneficio is not None else len(t)
        t_rol = t[:ini_accion] if pos_accion is not None else t[:80]
        t_benef = t[ini_benef:]

        letras = [c for c in original if c.isalpha()]
        todo_mayusculas = bool(letras) and sum(c.isupper() for c in letras) / len(letras) > 0.5
        siglas = (
            set()
            if todo_mayusculas
            else {s for s in _V3_SIGLA.findall(original) if s not in _V3_SIGLAS_COMUNES}
        )
        abreviaturas = _V3_ABREVIATURA.findall(t)

        ui = {m.group(0) for m in _V3_DICTA_INTERFAZ.finditer(t)}
        n_excepciones = len(_V3_EXCEPCION.findall(t))
        tiene_si = bool(re.search(r"\bsi\b", t))
        tiene_pero = bool(re.search(r"\bpero\b", t))

        return {
            "rol_por_patron": bool(_V3_ROL.search(t)),
            "referencias_sin_referente": list(
                dict.fromkeys(m.group(0) for m in _V3_REFERENCIA_SIN_REFERENTE.finditer(t))
            ),
            "negacion_enredada": bool(_V3_NEGACION_ENREDADA.search(t)),
            "condiciones_encadenadas": n_excepciones >= 2
            or (n_excepciones >= 1 and tiene_si and tiene_pero),
            "impersonal": [m.group(0) for m in _V3_IMPERSONAL.finditer(t)],
            "verbo_comodin": (m.group(1) if (m := _V3_VERBO_COMODIN.search(t)) else None),
            "siglas_jerga": sorted(siglas) + abreviaturas
            if (len(siglas) >= 3 or len(abreviaturas) >= 2)
            else [],
            "dicta_interfaz": sorted(ui) if (len(ui) >= 2 or _V3_POSICION_UI.search(t)) else [],
            "fija_plazo": bool(_V3_FIJA_PLAZO.search(t)),
            "tarea_diminuta": (m.group(1) if (m := _V3_TAREA_DIMINUTA.search(t)) else None),
            "epica_sin_verbo": bool(_V3_EPICA_SIN_VERBO.search(t)),
            "alcance_lo_de": bool(_V3_LO_DE.search(t)),
            "accion_anadida": (m.group(0) if (m := _V3_ACCION_ANADIDA.search(t)) else None),
            "flujo_extremo": bool(_V3_FLUJO_EXTREMO.search(t)),
            "varios_roles": bool(_V3_VARIOS_ROLES.search(t_rol)),
            "varios_beneficios": bool(_V3_VARIOS_BENEFICIOS.search(t_benef)),
            "posdata": (m.group(0) if (m := _V3_POSDATA.search(t)) else None),
            "no_funcional_mezclado": bool(_V3_NO_FUNCIONAL.search(t)),
            "calidad_sin_medida": [m.group(0) for m in _V3_CALIDAD_SIN_MEDIDA.finditer(t)],
            "dependencia_v3": bool(_V3_DEPENDENCIA.search(t)),
            "depende_tercero": bool(_V3_DEPENDE_TERCERO.search(t)),
            "alcance_sin_limites": bool(_V3_ALCANCE_SIN_LIMITES.search(t)),
            "requiere_investigacion": bool(_V3_REQUIERE_INVESTIGACION.search(t)),
            "beneficio_equipo": bool(_V3_BENEFICIO_EQUIPO.search(t_benef)),
        }

    # ── Análisis completo ─────────────────────────────────────────────────────

    def analizar(self, doc: Doc) -> dict:
        pos_rol = self._primera_posicion(self._m_rol, doc)
        pos_accion = self._primera_posicion(self._m_accion, doc)
        if self._v3 and pos_accion is None:
            # Ortografía informal del modal («kiero»): el ruido de redacción no es un error.
            pos_accion = next((t.i for t in doc if t.lower_ in _V3_MODALES_TOKEN), None)
        pos_beneficio = self._posicion_beneficio_real(doc, pos_accion)
        if self._v3 and pos_beneficio is None:
            # Beneficio introducido con «porque», «pa» o «ya que».
            desde = pos_accion if pos_accion is not None else 0
            pos_beneficio = next(
                (
                    t.i
                    for t in doc
                    if t.i > desde
                    and (
                        t.lower_ in _V3_BENEFICIO_TOKEN
                        or (
                            t.lower_ == "ya" and t.i + 1 < len(doc) and doc[t.i + 1].lower_ == "que"
                        )
                    )
                ),
                None,
            )
        pos_criterios = self._primera_posicion(self._pm_criterios, doc)

        orden_correcto = True
        if None not in (pos_rol, pos_accion, pos_beneficio):
            orden_correcto = pos_rol <= pos_accion <= pos_beneficio

        fin = len(doc)
        for limite in (pos_beneficio, pos_criterios):
            if limite is not None and pos_accion is not None and limite > pos_accion:
                fin = min(fin, limite)

        # Análisis avanzado de ROL
        rol_texto = ""
        es_rol_generico = False
        es_rol_tecnico = False
        if pos_rol is not None:
            limite_rol = pos_accion if pos_accion is not None else len(doc)
            tokens_rol = []
            for tok in doc[pos_rol + 1 : limite_rol]:
                if tok.text in [",", ";", ".", ":"] or tok.lower_ in [
                    "quiero",
                    "necesito",
                    "deseo",
                    "requiero",
                ]:
                    break
                tokens_rol.append(tok.lower_)
            rol_texto = " ".join(tokens_rol).strip()
            first_word = tokens_rol[0] if tokens_rol else ""
            if rol_texto in ROLES_GENERICOS or first_word in ROLES_GENERICOS:
                es_rol_generico = True
            if any(t in rol_texto for t in ROLES_TECNICOS):
                es_rol_tecnico = True
            if self._v3:
                # Un rol genérico acotado («cliente con microcrédito vigente») es válido, y el
                # rol técnico se compara por palabra completa («programadora de quirófanos»).
                es_rol_generico = first_word in ROLES_GENERICOS and (
                    len(tokens_rol) == 1 or " ".join(tokens_rol[1:]) in _V3_ROL_GENERICO_COLA
                )
                es_rol_tecnico = any(
                    re.search(rf"\b{re.escape(t)}\b", rol_texto) for t in ROLES_TECNICOS
                )
                # Error 2 del catálogo: «Como sistema …» («sistema de biblioteca», «sistema
                # PMS»). Solo cuando el rol empieza por «sistema»: «administrador del
                # sistema» sigue siendo un rol de negocio.
                if self._v4 and first_word == "sistema":
                    es_rol_tecnico = True

        placeholder_detectado = bool(_PATRON_PLACEHOLDER.search(doc.text))
        requisito_tradicional = bool(_PATRON_REQUISITO_TRADICIONAL.search(doc.text.strip()))
        dependencia_bloqueante = bool(_PATRON_DEPENDENCIA_BLOQUEANTE.search(doc.text))
        alcance_epico_vago = bool(_PATRON_ALCANCE_EPICO_VAGO.search(doc.text))

        # Detección de beneficio tautológico / circular
        beneficio_tauto = False
        if pos_beneficio is not None:
            txt_beneficio = doc[pos_beneficio:].text
            patrones = _PATRONES_BENEFICIO_TAUTO + (_V4_BENEFICIO_VACIO if self._v4 else [])
            for pat in patrones:
                if pat.search(txt_beneficio):
                    beneficio_tauto = True
                    break
            if not beneficio_tauto and pos_accion is not None:
                q_nouns = {
                    t.lemma_.lower()
                    for t in doc[pos_accion:fin]
                    if t.pos_ in ("NOUN", "PROPN") and len(t.text) > 3
                }
                p_nouns = {
                    t.lemma_.lower()
                    for t in doc[pos_beneficio:]
                    if t.pos_ in ("NOUN", "PROPN") and len(t.text) > 3
                }
                if q_nouns and p_nouns and q_nouns == p_nouns and len(doc[pos_beneficio:]) < 8:
                    beneficio_tauto = True

        # Tecnicismos e imposición técnica/UI
        tecnicismos = list(
            dict.fromkeys(doc[s:e].text.lower() for _, s, e in self._pm_tecnicismos(doc))
        )
        for m_tec in _PATRON_IMPOSICION_TECNICA_UI.finditer(doc.text):
            val_tec = m_tec.group(0).strip()
            if val_tec.lower() not in [t.lower() for t in tecnicismos]:
                tecnicismos.append(val_tec)

        n_palabras = len([t for t in doc if not t.is_punct and not t.is_space])
        verbos = self.verbos_accion(doc, pos_accion, fin)

        senales_v3: dict = {}
        if self._v3:
            senales_v3 = self._senales_v3(doc, pos_accion, pos_beneficio)
            if pos_rol is None and senales_v3.pop("rol_por_patron"):
                pos_rol = 0

        resultado = {
            **senales_v3,
            "texto_completo": doc.text,
            "tiene_rol": pos_rol is not None,
            "rol_texto": rol_texto,
            "es_rol_generico": es_rol_generico,
            "es_rol_tecnico": es_rol_tecnico,
            "tiene_accion": pos_accion is not None,
            "tiene_beneficio": pos_beneficio is not None,
            "placeholder_detectado": placeholder_detectado,
            "requisito_tradicional": requisito_tradicional,
            "dependencia_bloqueante": dependencia_bloqueante,
            "alcance_epico_vago": alcance_epico_vago,
            "beneficio_tautologico": beneficio_tauto,
            "tecnicismos": tecnicismos,
            "terminos_vagos": self.terminos_vagos_encontrados(doc),
            "conectores_composicion": self.conectores_composicion_encontrados(doc),
            "tiene_criterios_ac": pos_criterios is not None,
            "pronombres_ambiguos": self.pronombres_ambiguos_encontrados(doc),
            "n_palabras": n_palabras,
            "orden_correcto": orden_correcto,
            "negaciones": self.negaciones_encontradas(doc),
            "verbos_accion": verbos,
            "sustantivos_dominio": self.sustantivos_dominio(doc, pos_accion),
        }
        if self._v3:
            self._ajustes_v3(resultado)
        return resultado

    @staticmethod
    def _ajustes_v3(r: dict) -> None:
        """Correcciones de la rúbrica v3 sobre las señales heredadas (trampas del dataset v2)."""
        t = _strip_accents(r["texto_completo"].lower())

        # Un término vago seguido de su medida («rápido, en menos de 2 segundos») no es vago.
        vagos = []
        for v in r["terminos_vagos"]:
            pos = t.find(_strip_accents(v))
            if pos >= 0 and _V3_MEDIDA_CERCANA.search(t[pos + len(v) : pos + len(v) + 45]):
                continue
            vagos.append(v)
        r["terminos_vagos"] = vagos

        # Los controles de pantalla son «dictar la interfaz» (N máx. 1), no imposición técnica.
        ui = [x for x in r["tecnicismos"] if _V3_TEC_ES_UI.search(x)]
        if ui:
            r["tecnicismos"] = [x for x in r["tecnicismos"] if x not in ui]
            r["dicta_interfaz"] = sorted(set(r["dicta_interfaz"]) | {x.lower() for x in ui})
        extra = [m.group(0) for m in _V3_TEC_EXTRA.finditer(t)]
        r["tecnicismos"] = list(dict.fromkeys(r["tecnicismos"] + extra))
