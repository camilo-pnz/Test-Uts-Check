"""
tests/test_evaluator.py — Tests unitarios del motor de evaluación de HUs.

Requiere:
  - Modelo spaCy: python -m spacy download es_core_news_md
  - pytest instalado en el entorno

Ejecutar:
  pytest tests/test_evaluator.py -v
"""

from __future__ import annotations

import pytest

from app.nlp.evaluator import evaluate

# ─── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def hu_completa() -> str:
    return (
        "Como estudiante, quiero subir mis tareas en formato PDF "
        "para que el profesor las revise antes de la fecha límite."
    )


@pytest.fixture(scope="module")
def hu_sin_rol() -> str:
    return "Quiero subir mis tareas en PDF para que el profesor las revise."


@pytest.fixture(scope="module")
def hu_sin_beneficio() -> str:
    return "Como estudiante, quiero subir mis tareas en formato PDF."


@pytest.fixture(scope="module")
def hu_sin_accion() -> str:
    return "Como estudiante, las tareas en PDF para que el profesor las revise."


@pytest.fixture(scope="module")
def hu_terminos_vagos() -> str:
    return (
        "Como docente, quiero que el sistema sea rápido y fácil "
        "para que los estudiantes puedan usarlo eficientemente."
    )


@pytest.fixture(scope="module")
def hu_no_atomica() -> str:
    return (
        "Como estudiante, quiero subir mis tareas y también ver mis calificaciones "
        "para estar al día con mi progreso."
    )


@pytest.fixture(scope="module")
def hu_muy_corta() -> str:
    return "Como admin, quiero acceder para gestionar."


# ─── Tests de estructura ──────────────────────────────────────────────────────


class TestEstructura:
    def test_hu_completa_sin_hallazgos_estructura(self, hu_completa):
        resultado = evaluate(hu_completa)
        ids_estructura = [
            h["id_regla"] for h in resultado["hallazgos"] if h["dimension"] == "estructura"
        ]
        assert "E001" not in ids_estructura, "HU completa no debe tener hallazgo E001 (sin ROL)"
        assert "E002" not in ids_estructura, "HU completa no debe tener hallazgo E002 (sin ACCIÓN)"
        assert (
            "E003" not in ids_estructura
        ), "HU completa no debe tener hallazgo E003 (sin BENEFICIO)"

    def test_hu_completa_score_estructura_alto(self, hu_completa):
        resultado = evaluate(hu_completa)
        assert (
            resultado["scores_dimensiones"]["estructura"] >= 90
        ), "Una HU completa debe tener score de estructura >= 90"

    def test_hu_sin_rol_genera_E001(self, hu_sin_rol):
        resultado = evaluate(hu_sin_rol)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "E001" in ids, "HU sin ROL debe generar hallazgo E001"

    def test_hu_sin_rol_score_estructura_bajo(self, hu_sin_rol):
        resultado = evaluate(hu_sin_rol)
        assert (
            resultado["scores_dimensiones"]["estructura"] == 0.0
        ), "Sin ROL el score de estructura debe ser 0 (CRÍTICO)"

    def test_hu_sin_beneficio_genera_E003(self, hu_sin_beneficio):
        resultado = evaluate(hu_sin_beneficio)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "E003" in ids, "HU sin BENEFICIO debe generar hallazgo E003"

    def test_hu_sin_beneficio_score_reducido(self, hu_sin_beneficio):
        resultado = evaluate(hu_sin_beneficio)
        # Descuento del 50% → score de estructura = 50
        assert (
            resultado["scores_dimensiones"]["estructura"] <= 60
        ), "Sin BENEFICIO el score de estructura debe estar por debajo de 60"


# ─── Tests de claridad ────────────────────────────────────────────────────────


class TestClaridad:
    def test_hu_sin_terminos_vagos(self, hu_completa):
        resultado = evaluate(hu_completa)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "C001" not in ids, "HU sin términos vagos no debe tener hallazgo C001"

    def test_hu_completa_score_claridad_alto(self, hu_completa):
        resultado = evaluate(hu_completa)
        assert resultado["scores_dimensiones"]["claridad"] >= 90

    def test_hu_con_terminos_vagos_genera_C001(self, hu_terminos_vagos):
        resultado = evaluate(hu_terminos_vagos)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "C001" in ids, "HU con términos vagos debe generar hallazgo C001"

    def test_hu_con_terminos_vagos_score_claridad_bajo(self, hu_terminos_vagos):
        resultado = evaluate(hu_terminos_vagos)
        assert (
            resultado["scores_dimensiones"]["claridad"] < 60
        ), "HU con múltiples términos vagos debe tener score de claridad < 60"

    def test_hallazgo_C001_lista_terminos(self, hu_terminos_vagos):
        resultado = evaluate(hu_terminos_vagos)
        hallazgo_c001 = next((h for h in resultado["hallazgos"] if h["id_regla"] == "C001"), None)
        assert hallazgo_c001 is not None
        assert hallazgo_c001["valor_detectado"] is not None
        # Debe incluir al menos uno de los términos vagos usados
        vagos_detectados = hallazgo_c001["valor_detectado"].lower()
        assert any(
            t in vagos_detectados for t in ["rápido", "fácil", "eficientemente"]
        ), "El hallazgo C001 debe reportar los términos vagos detectados"


# ─── Tests de atomicidad ─────────────────────────────────────────────────────


class TestAtomicidad:
    def test_hu_atomica_sin_hallazgo_atomicidad(self, hu_completa):
        resultado = evaluate(hu_completa)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "A001" not in ids
        assert "A002" not in ids

    def test_hu_no_atomica_genera_A002(self, hu_no_atomica):
        resultado = evaluate(hu_no_atomica)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "A002" in ids, "HU con conector de composición debe generar hallazgo A002"

    def test_hu_no_atomica_score_atomicidad_reducido(self, hu_no_atomica):
        resultado = evaluate(hu_no_atomica)
        assert resultado["scores_dimensiones"]["atomicidad"] < 80


# ─── Tests de estimabilidad ───────────────────────────────────────────────────


class TestEstimabilidad:
    def test_hu_larga_sin_EST001(self, hu_completa):
        resultado = evaluate(hu_completa)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "EST001" not in ids, "HU larga no debe tener hallazgo EST001"

    def test_hu_muy_corta_genera_EST001(self, hu_muy_corta):
        resultado = evaluate(hu_muy_corta)
        ids = [h["id_regla"] for h in resultado["hallazgos"]]
        assert "EST001" in ids, "HU con menos de 10 palabras debe generar hallazgo EST001"


# ─── Tests del score global ───────────────────────────────────────────────────


class TestScoreGlobal:
    def test_hu_completa_banda_aprobada_o_revision(self, hu_completa):
        resultado = evaluate(hu_completa)
        # Sin criterios de AC el máximo teórico es 90 (CA pesa 10%)
        assert resultado["score_global"] >= 60, "Una HU bien formada debe tener score >= 60"

    def test_hu_sin_rol_ni_accion_banda_rechazada(self):
        hu = "Para que el profesor pueda revisar y también calificar los trabajos."
        resultado = evaluate(hu)
        assert resultado["score_global"] < 60, "HU sin ROL ni ACCIÓN debe estar en banda rechazada"

    def test_score_global_en_rango(self, hu_completa):
        resultado = evaluate(hu_completa)
        assert 0.0 <= resultado["score_global"] <= 100.0

    def test_resultado_tiene_campos_requeridos(self, hu_completa):
        resultado = evaluate(hu_completa)
        campos = [
            "score_global",
            "banda",
            "icono_banda",
            "scores_dimensiones",
            "hallazgos",
            "n_hallazgos_por_severidad",
            "texto_original",
            "rubrica_version",
        ]
        for campo in campos:
            assert campo in resultado, f"Falta el campo '{campo}' en el resultado"

    def test_scores_dimensiones_en_rango(self, hu_completa):
        resultado = evaluate(hu_completa)
        for dim, score in resultado["scores_dimensiones"].items():
            assert 0.0 <= score <= 100.0, f"Score de '{dim}' fuera de rango: {score}"

    def test_texto_vacio_lanza_error(self):
        with pytest.raises(ValueError, match="vacío"):
            evaluate("")

    def test_texto_solo_espacios_lanza_error(self):
        with pytest.raises(ValueError, match="vacío"):
            evaluate("   ")

    def test_rubrica_version_presente(self, hu_completa):
        resultado = evaluate(hu_completa)
        assert resultado["rubrica_version"] in ("1.1.0", "1.2.0", "1.3.0", "2.0.0")
