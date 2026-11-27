"""
tests/test_evaluate_endpoint.py — Tests de integración del endpoint POST /api/v1/evaluate.

Requiere:
  - Modelo spaCy: python -m spacy download es_core_news_md
  - pytest + httpx instalados

Ejecutar:
  pytest tests/test_evaluate_endpoint.py -v
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

# ─── Cliente de pruebas ───────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


# ─── Datos de prueba ──────────────────────────────────────────────────────────

HU_CORRECTA = (
    "Como estudiante, quiero subir mis tareas en formato PDF "
    "para que el profesor las revise antes de la fecha límite."
)

HU_DEFECTUOSA = "Necesito que todo sea rápido y fácil para que funcione bien."

HU_INVALIDA_CORTA = "Hola"


# ─── Tests de contrato HTTP ───────────────────────────────────────────────────


class TestEvaluateEndpoint:
    def test_post_evaluate_status_200(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_CORRECTA})
        assert resp.status_code == 200, f"Respuesta inesperada: {resp.text}"

    def test_post_evaluate_devuelve_json(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_CORRECTA})
        assert resp.headers["content-type"].startswith("application/json")

    def test_post_evaluate_campos_respuesta(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_CORRECTA})
        data = resp.json()
        campos_requeridos = [
            "score_global",
            "banda",
            "icono_banda",
            "scores_dimensiones",
            "hallazgos",
            "n_hallazgos_por_severidad",
            "texto_original",
            "rubrica_version",
        ]
        for campo in campos_requeridos:
            assert campo in data, f"Campo '{campo}' ausente en la respuesta"

    def test_post_evaluate_score_global_en_rango(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_CORRECTA})
        data = resp.json()
        assert 0 <= data["score_global"] <= 100

    def test_post_evaluate_dimensiones_en_respuesta(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_CORRECTA})
        data = resp.json()
        dims = data["scores_dimensiones"]
        for dim in ["estructura", "claridad", "atomicidad", "estimabilidad", "criterios_ac"]:
            assert dim in dims, f"Dimensión '{dim}' ausente en scores_dimensiones"
            assert 0 <= dims[dim] <= 100

    def test_post_evaluate_hu_defectuosa_tiene_hallazgos(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_DEFECTUOSA})
        data = resp.json()
        assert len(data["hallazgos"]) > 0, "HU defectuosa debe tener al menos un hallazgo"

    def test_post_evaluate_hu_defectuosa_score_bajo(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_DEFECTUOSA})
        data = resp.json()
        assert data["score_global"] < 70, "HU con múltiples defectos debe tener score < 70"

    def test_post_evaluate_texto_muy_corto_422(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_INVALIDA_CORTA})
        assert (
            resp.status_code == 422
        ), "Texto demasiado corto debe retornar 422 Unprocessable Entity"

    def test_post_evaluate_sin_texto_422(self, client):
        resp = client.post("/api/v1/evaluate", json={})
        assert resp.status_code == 422

    def test_post_evaluate_texto_original_en_respuesta(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_CORRECTA})
        data = resp.json()
        assert data["texto_original"] == HU_CORRECTA

    def test_post_evaluate_con_metadatos(self, client):
        payload = {
            "texto": HU_CORRECTA,
            "metadatos": {"id_hu": "HU-001", "id_proyecto": "PROJ-42"},
        }
        resp = client.post("/api/v1/evaluate", json=payload)
        data = resp.json()
        assert data["metadatos"] == payload["metadatos"]

    def test_post_evaluate_hallazgos_tienen_severidad_valida(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_DEFECTUOSA})
        data = resp.json()
        severidades_validas = {"CRÍTICO", "MAYOR", "MENOR"}
        for hallazgo in data["hallazgos"]:
            assert (
                hallazgo["severidad"] in severidades_validas
            ), f"Severidad inválida: {hallazgo['severidad']}"

    def test_post_evaluate_hallazgos_tienen_sugerencia(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_DEFECTUOSA})
        data = resp.json()
        for hallazgo in data["hallazgos"]:
            assert hallazgo["sugerencia"], f"Hallazgo sin sugerencia: {hallazgo['id_regla']}"

    def test_post_evaluate_conteo_severidad_coherente(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_DEFECTUOSA})
        data = resp.json()
        n_sev = data["n_hallazgos_por_severidad"]
        total_contado = n_sev.get("CRÍTICO", 0) + n_sev.get("MAYOR", 0) + n_sev.get("MENOR", 0)
        total_real = len(data["hallazgos"])
        assert (
            total_contado == total_real
        ), f"Conteo de severidades ({total_contado}) no coincide con total de hallazgos ({total_real})"

    def test_post_evaluate_banda_coherente_con_score(self, client):
        resp = client.post("/api/v1/evaluate", json={"texto": HU_CORRECTA})
        data = resp.json()
        score = data["score_global"]
        banda = data["banda"]
        if score >= 80:
            assert banda == "Aprobada"
        elif score >= 60:
            assert banda == "Requiere revisión"
        else:
            assert banda == "Rechazada"
