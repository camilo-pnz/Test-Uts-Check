"""
tests/test_sprint3.py — Reglas del Sprint 3: orden, negación, atomicidad,
dominio, catálogo versionado y puntuación explicable.
"""

from __future__ import annotations

import pytest

from app.nlp.evaluator import build_explicacion, evaluate

HU_OK = (
    "Como estudiante, quiero subir mis tareas en formato PDF "
    "para que el profesor las revise antes de la fecha límite."
)


def _ids(resultado: dict) -> list[str]:
    return [h["id_regla"] for h in resultado["hallazgos"]]


class TestNuevasReglas:
    def test_hu_ok_no_dispara_reglas_nuevas(self):
        ids = _ids(evaluate(HU_OK))
        for rid in ("E004", "C003", "A001", "EST002"):
            assert rid not in ids

    def test_E004_orden_incorrecto(self):
        hu = (
            "Para que el profesor las revise antes de la fecha límite, "
            "como estudiante quiero subir mis tareas en formato PDF."
        )
        assert "E004" in _ids(evaluate(hu))

    def test_C003_doble_negacion(self):
        hu = (
            "Como docente, quiero que el sistema no permita que nadie suba "
            "tareas sin autenticación para proteger las entregas."
        )
        assert "C003" in _ids(evaluate(hu))

    def test_A001_historia_compuesta(self):
        hu = (
            "Como estudiante, quiero subir mis tareas y descargar mis notas "
            "para organizar mi semestre."
        )
        resultado = evaluate(hu)
        assert "A001" in _ids(resultado)
        assert resultado["scores_dimensiones"]["atomicidad"] <= 40

    def test_A001_ignora_modales(self):
        hu = "Como estudiante, quiero poder subir mis tareas " "para que el profesor las revise."
        assert "A001" not in _ids(evaluate(hu))

    def test_EST002_sin_sustantivos(self):
        hu = "Como admin, quiero acceder para gestionar."
        assert "EST002" in _ids(evaluate(hu))


class TestCatalogoVersionado:
    def test_versiones_presentes(self):
        r = evaluate(HU_OK)
        assert r["rubrica_version"] in ("1.1.0", "1.2.0", "1.3.0", "2.0.0")
        assert r["catalogo_version"] in ("1.0.0", "1.1.0", "1.2.0")

    def test_C001_incluye_sugerencia_por_termino(self):
        hu = "Como docente, quiero una interfaz rápida para revisar entregas."
        h = next(h for h in evaluate(hu)["hallazgos"] if h["id_regla"] == "C001")
        assert "rápida" in h["valor_detectado"]
        assert "segundos" in h["sugerencia"]

    def test_categorias_nuevas_detectadas(self):
        hu = "Como docente, quiero ver varios reportes, etc, para evaluar a mis grupos."
        h = next(h for h in evaluate(hu)["hallazgos"] if h["id_regla"] == "C001")
        assert "varios" in h["valor_detectado"]


class TestPuntuacionExplicable:
    def test_explicacion_suma_score_global(self):
        r = evaluate(HU_OK)
        exp = r["explicacion"]
        assert exp["score_global"] == pytest.approx(r["score_global"], abs=0.05)
        assert exp["perdida_total"] == pytest.approx(100 - r["score_global"], abs=0.05)

    def test_explicacion_cubre_cinco_dimensiones(self):
        exp = evaluate(HU_OK)["explicacion"]
        assert len(exp["dimensiones"]) == 5
        assert sum(d["peso"] for d in exp["dimensiones"]) == pytest.approx(1.0)

    def test_hallazgos_tienen_impacto_y_aparecen_en_explicacion(self):
        r = evaluate("Como docente, quiero que sea rápido y fácil para usarlo.")
        assert all("impacto_dimension" in h for h in r["hallazgos"])
        reglas = {
            x["id_regla"] for d in r["explicacion"]["dimensiones"] for x in d["reglas_aplicadas"]
        }
        assert reglas == set(_ids(r))

    def test_build_explicacion_reproducible_desde_bd(self):
        r = evaluate(HU_OK)
        again = build_explicacion(r["scores_dimensiones"], r["hallazgos"])
        assert again["score_global"] == r["explicacion"]["score_global"]
