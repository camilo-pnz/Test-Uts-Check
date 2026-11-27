"""
tests/test_sprint4.py — Pruebas unitarias y de integración para el Sprint 4:
  - Análisis de criterios de aceptación BDD (Gherkin).
  - Reglas CA001, CA002, CA003, CA004, CA005.
  - Motor de sugerencias por plantilla (Canónica, Atomicidad, BDD, Claridad).
  - Integración del endpoint /evaluate y /health (v0.4.0).
"""

from starlette.testclient import TestClient

from app.main import app
from app.nlp.evaluator import evaluate
from app.nlp.gherkin import (
    extraer_criterios_de_texto,
    parse_criterio_bdd,
)

# ─── 1. Pruebas del Analizador Gherkin / BDD ───────────────────────────────────


def test_parse_criterio_bdd_completo():
    criterio = (
        "Dado que el estudiante ha iniciado sesión, "
        "cuando sube un archivo en formato PDF, "
        "entonces el sistema guarda la tarea y genera el comprobante."
    )
    res = parse_criterio_bdd(criterio)
    assert res["es_gherkin"] is True
    assert res["estado_bdd"] == "COMPLETO"
    assert res["tiene_dado"] is True
    assert res["tiene_cuando"] is True
    assert res["tiene_entonces"] is True
    assert "el estudiante ha iniciado sesión" in res["clausulas"]["dado"]
    assert "sube un archivo" in res["clausulas"]["cuando"]
    assert "guarda la tarea" in res["clausulas"]["entonces"]


def test_parse_criterio_bdd_incompleto_sin_entonces():
    criterio = "Dado que el usuario navega a la sección de reportes, cuando presiona exportar"
    res = parse_criterio_bdd(criterio)
    assert res["es_gherkin"] is True
    assert res["estado_bdd"] == "INCOMPLETO"
    assert res["tiene_dado"] is True
    assert res["tiene_cuando"] is True
    assert res["tiene_entonces"] is False
    assert res["sugerencia_bdd"] is not None


def test_parse_criterio_bdd_incompleto_sin_dado():
    criterio = "Cuando presiona el botón pagar, entonces el sistema procesa la transacción."
    res = parse_criterio_bdd(criterio)
    assert res["es_gherkin"] is True
    assert res["estado_bdd"] == "INCOMPLETO"
    assert res["tiene_dado"] is False
    assert res["tiene_cuando"] is True
    assert res["tiene_entonces"] is True


def test_parse_criterio_no_gherkin():
    criterio = "El sistema debe validar que la cédula tenga 10 dígitos numéricos."
    res = parse_criterio_bdd(criterio)
    assert res["es_gherkin"] is False
    assert res["estado_bdd"] == "NO_GHERKIN"
    assert res["sugerencia_bdd"] is not None
    assert "Dado que" in res["sugerencia_bdd"]
    assert "Entonces" in res["sugerencia_bdd"]


def test_parse_criterio_terminos_vagos():
    catalogo = [
        {"termino": "rápidamente", "categoria": "rendimiento", "sugerencia": "en menos de 2 seg"},
        {"termino": "fácil", "categoria": "usabilidad", "sugerencia": "en 3 clics"},
    ]
    criterio = "Dado que el sistema es fácil de usar, cuando carga, entonces responde rápidamente."
    res = parse_criterio_bdd(criterio, catalogo_terminos_vagos=catalogo)
    assert len(res["terminos_vagos"]) >= 2
    terminos = {t["termino"] for t in res["terminos_vagos"]}
    assert "rápidamente" in terminos
    assert "fácil" in terminos


def test_extraer_criterios_de_texto():
    texto = (
        "Como docente, quiero calificar entregas para retroalimentar a los alumnos.\n"
        "Criterios de aceptación:\n"
        "- Dado que ingreso al curso, cuando selecciono un estudiante, entonces veo su entrega.\n"
        "- Dado que asigno nota numérica, cuando guardo, entonces se notifica al estudiante.\n"
    )
    criterios = extraer_criterios_de_texto(texto)
    assert len(criterios) == 2
    assert "Dado que ingreso al curso" in criterios[0]
    assert "Dado que asigno nota" in criterios[1]


# ─── 2. Pruebas de Evaluación de Criterios (Reglas CA001–CA005) ────────────────


def test_evaluacion_hu_sin_criterios_dispara_ca001():
    # Historia sin criterios de aceptación
    texto = "Como estudiante, quiero ver mis calificaciones para conocer mi promedio."
    res = evaluate(texto)
    hallazgos_ca = [h for h in res["hallazgos"] if h["id_regla"] == "CA001"]
    assert len(hallazgos_ca) == 1
    assert res["scores_dimensiones"]["criterios_ac"] == 0.0


def test_evaluacion_hu_con_criterios_gherkin_completos():
    texto = "Como estudiante, quiero subir tareas para que el profesor las califique."
    criterios = [
        "Dado que estoy autenticado, cuando subo mi tarea en PDF, entonces el sistema confirma la entrega.",
    ]
    res = evaluate(texto, criterios=criterios)
    hallazgos_ca = [h for h in res["hallazgos"] if h["dimension"] == "criterios_ac"]
    assert len(hallazgos_ca) == 0
    assert res["scores_dimensiones"]["criterios_ac"] == 100.0
    assert len(res["analisis_criterios"]) == 1
    assert res["analisis_criterios"][0]["estado_bdd"] == "COMPLETO"


def test_evaluacion_criterio_no_gherkin_dispara_ca002():
    texto = "Como estudiante, quiero consultar mi horario para planear mi semana."
    criterios = ["El sistema debe mostrar las materias inscritas en una tabla."]
    res = evaluate(texto, criterios=criterios)
    reglas = {h["id_regla"] for h in res["hallazgos"]}
    assert "CA002" in reglas
    assert res["scores_dimensiones"]["criterios_ac"] < 100.0


def test_evaluacion_criterio_incompleto_dispara_ca003():
    texto = "Como estudiante, quiero consultar mi horario para planear mi semana."
    criterios = ["Dado que inicio sesión, cuando entro al módulo de matrícula"]
    res = evaluate(texto, criterios=criterios)
    reglas = {h["id_regla"] for h in res["hallazgos"]}
    assert "CA003" in reglas


def test_evaluacion_criterio_sin_dado_dispara_ca005():
    texto = "Como estudiante, quiero consultar mi horario para planear mi semana."
    criterios = ["Cuando presiono exportar, entonces se descarga el PDF."]
    res = evaluate(texto, criterios=criterios)
    reglas = {h["id_regla"] for h in res["hallazgos"]}
    assert "CA005" in reglas


def test_evaluacion_criterio_con_terminos_vagos_dispara_ca004():
    texto = "Como estudiante, quiero consultar mi horario para planear mi semana."
    criterios = [
        "Dado que el usuario navega, cuando presiona buscar, entonces responde rápidamente.",
    ]
    res = evaluate(texto, criterios=criterios)
    reglas = {h["id_regla"] for h in res["hallazgos"]}
    assert "CA004" in reglas


# ─── 3. Pruebas del Motor de Sugerencias por Plantilla ────────────────────────


def test_sugerencias_plantilla_canonica_por_desorden():
    # E004: Orden no canónico (acción antes del rol)
    texto = "Quiero ver mis notas, como estudiante, para conocer mi rendimiento."
    res = evaluate(texto)
    tipos_sug = {s["tipo"] for s in res["sugerencias_plantilla"]}
    assert "CANONICA" in tipos_sug
    sug = next(s for s in res["sugerencias_plantilla"] if s["tipo"] == "CANONICA")
    assert "Como" in sug["texto_sugerido"]
    assert "quiero" in sug["texto_sugerido"]
    assert "para" in sug["texto_sugerido"]


def test_sugerencias_plantilla_atomicidad_por_a001():
    # A001: Historia compuesta con múltiples verbos principales
    texto = "Como estudiante, quiero registrar materias y descargar certificados para conocer mi estado."
    res = evaluate(texto)
    tipos_sug = {s["tipo"] for s in res["sugerencias_plantilla"]}
    assert "ATOMICIDAD" in tipos_sug
    sug = next(s for s in res["sugerencias_plantilla"] if s["tipo"] == "ATOMICIDAD")
    assert "HU 1:" in sug["texto_sugerido"]
    assert "HU 2:" in sug["texto_sugerido"]


def test_sugerencias_plantilla_conversion_bdd():
    texto = "Como estudiante, quiero ver mis notas para conocer mi promedio."
    criterios = ["El sistema debe listar las notas en una tabla."]
    res = evaluate(texto, criterios=criterios)
    tipos_sug = {s["tipo"] for s in res["sugerencias_plantilla"]}
    assert "BDD_CRITERIO" in tipos_sug
    sug = next(s for s in res["sugerencias_plantilla"] if s["tipo"] == "BDD_CRITERIO")
    assert "Dado que" in sug["texto_sugerido"]
    assert "Cuando" in sug["texto_sugerido"]
    assert "Entonces" in sug["texto_sugerido"]


# ─── 4. Pruebas de API Integration v0.4.0 ─────────────────────────────────────


def test_api_health_v0_4_0():
    client = TestClient(app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["version"] in ("0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.8.0")
    assert data["sprint"] in (4, 5, 6, 7, 8)


def test_api_evaluate_con_criterios_y_plantillas():
    client = TestClient(app)
    payload = {
        "texto": "Como estudiante, quiero subir tareas para que el profesor las califique.",
        "criterios": [
            "Dado que inicio sesion, cuando subo la tarea en PDF, entonces el sistema confirma el envio."
        ],
    }
    resp = client.post("/api/v1/evaluate", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["score_global"] == 100.0
    assert data["banda"] == "Aprobada"
    assert "analisis_criterios" in data
    assert len(data["analisis_criterios"]) == 1
    assert data["analisis_criterios"][0]["estado_bdd"] == "COMPLETO"
    assert "sugerencias_plantilla" in data
