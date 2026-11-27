"""
Pruebas Unitarias e Integración para el Sprint 5:
Similitud Semántica, Detección de Duplicados & Matriz de Backlog.
HU-CHECK UTS.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token, get_password_hash
from app.db.session import SessionLocal, init_db
from app.main import app
from app.models.user import User, UserRole
from app.nlp.similarity import (
    classify_similarity,
    compute_project_similarity_matrix,
    compute_similarity,
    find_duplicates_for_story,
)

client = TestClient(app)


# ─── 1. Pruebas de Similitud Semántica (Unitarias) ───────────────────────────


def test_similitud_textos_identicos():
    texto = "Como estudiante de las UTS, quiero consultar mis notas para conocer mi promedio."
    res = compute_similarity(texto, texto)
    assert res["score"] == 1.0
    assert res["porcentaje"] == 100.0
    assert res["clasificacion"] == "DUPLICADO_EXACTO"
    assert res["es_duplicado"] is True


def test_similitud_parafrasis_alta_redundancia():
    hu_a = "Como estudiante de las UTS, quiero consultar mis notas semestrales para verificar mi promedio acumulado."
    hu_b = "Como alumno de la UTS deseo ver las calificaciones del semestre para conocer mi promedio y estado académico."
    res = compute_similarity(hu_a, hu_b)
    assert res["score"] >= 0.70
    assert res["es_duplicado"] is True
    assert res["clasificacion"] in ("DUPLICADO_EXACTO", "ALTA_REDUNDANCIA")
    assert res["nivel"] in ("Crítico", "Alto")


def test_similitud_historias_independientes():
    hu_a = "Como estudiante, quiero descargar mi carné digital para ingresar al campus de las UTS."
    hu_b = "Como docente, quiero registrar las actas de calificaciones para enviarlas a decanatura."
    res = compute_similarity(hu_a, hu_b)
    assert res["score"] < 0.65
    assert res["clasificacion"] in ("INDEPENDIENTE", "SIMILITUD_MODERADA")


def test_similitud_textos_vacios():
    res = compute_similarity("", "Como estudiante quiero...")
    assert res["score"] == 0.0
    assert res["clasificacion"] == "INDEPENDIENTE"


# ─── 2. Pruebas de Clasificación por Umbrales ────────────────────────────────


@pytest.mark.parametrize(
    "score,expected_class,expected_dup",
    [
        (0.95, "DUPLICADO_EXACTO", True),
        (0.88, "DUPLICADO_EXACTO", True),
        (0.80, "ALTA_REDUNDANCIA", True),
        (0.75, "ALTA_REDUNDANCIA", True),
        (0.65, "SIMILITUD_MODERADA", False),
        (0.55, "SIMILITUD_MODERADA", False),
        (0.40, "INDEPENDIENTE", False),
        (0.10, "INDEPENDIENTE", False),
    ],
)
def test_clasificacion_umbrales(score: float, expected_class: str, expected_dup: bool):
    diag = classify_similarity(score)
    assert diag["clasificacion"] == expected_class
    assert diag["es_duplicado"] is expected_dup
    assert "diagnostico" in diag
    assert "recomendacion" in diag


# ─── 3. Pruebas de Búsqueda de Duplicados en Candidatos ──────────────────────


def test_find_duplicates_filtra_id_y_ordena():
    target = "Como estudiante, quiero consultar mi historial de notas para ver mi promedio."
    candidates = [
        {
            "id": 1,
            "title": "Ver notas",
            "text": "Como estudiante deseo ver calificaciones para conocer promedio.",
            "version": 1,
        },
        {
            "id": 2,
            "title": "Carné digital",
            "text": "Como estudiante quiero solicitar carné para entrar a biblioteca.",
            "version": 1,
        },
        {
            "id": 99,
            "title": "Misma historia",
            "text": target,
            "version": 1,
        },
    ]

    # Excluyendo target_id = 99
    matches = find_duplicates_for_story(target, candidates, target_id=99, threshold=0.50)
    assert len(matches) >= 1
    # La historia 99 no debe aparecer
    assert all(m["story_id"] != 99 for m in matches)
    # Debe estar ordenada por score descendente
    scores = [m["score"] for m in matches]
    assert scores == sorted(scores, reverse=True)


# ─── 4. Pruebas de Matriz de Similitud del Proyecto ──────────────────────────


def test_matriz_similitud_proyecto():
    stories = [
        {
            "id": 1,
            "title": "Notas A",
            "text": "Como estudiante quiero consultar notas para ver mi promedio.",
        },
        {
            "id": 2,
            "title": "Notas B",
            "text": "Como alumno deseo ver calificaciones para conocer mi promedio.",
        },
        {
            "id": 3,
            "title": "Carné",
            "text": "Como estudiante quiero solicitar mi carné para entrar al campus.",
        },
    ]
    res = compute_project_similarity_matrix(stories, duplicate_threshold=0.70)
    assert res["total_stories"] == 3
    assert len(res["matrix"]) == 3
    # Diagonal principal debe ser 1.0
    for i in range(3):
        assert res["matrix"][i][i] == 1.0
    # Simetría
    assert res["matrix"][0][1] == res["matrix"][1][0]
    # Par duplicado detectado
    assert res["duplicate_pairs_count"] >= 1
    top_pair = res["duplicate_pairs"][0]
    assert top_pair["score"] >= 0.70
    assert "indice_redundancia" in res


def test_matriz_proyecto_vacio():
    res = compute_project_similarity_matrix([])
    assert res["total_stories"] == 0
    assert res["matrix"] == []
    assert res["duplicate_pairs"] == []


# ─── 5. Pruebas de Endpoints API (Sprint 5) ───────────────────────────────────


def test_api_health_v0_5_0():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["version"] in ("0.5.0", "0.6.0", "0.7.0", "0.8.0")
    assert data["sprint"] in (5, 6, 7, 8)


def test_api_semantic_similarity_endpoint():
    payload = {
        "texto_a": "Como estudiante quiero consultar notas para verificar mi promedio.",
        "texto_b": "Como alumno deseo ver las calificaciones para saber mi promedio.",
    }
    resp = client.post("/api/v1/semantic/similarity", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "score" in data
    assert "porcentaje" in data
    assert "clasificacion" in data
    assert data["score"] >= 0.70
    assert data["es_duplicado"] is True


def _cabecera_estudiante() -> dict[str, str]:
    """check-duplicates exige sesión (S4 del reporte de pruebas adversarias)."""
    init_db()
    db = SessionLocal()
    try:
        correo = f"sem.{uuid.uuid4().hex[:10]}@uts.edu.co"
        u = User(
            email=correo,
            hashed_password=get_password_hash("x"),
            full_name=correo,
            role=UserRole.ESTUDIANTE,
        )
        db.add(u)
        db.commit()
        return {"Authorization": f"Bearer {create_access_token(subject=str(u.id))}"}
    finally:
        db.close()


def test_api_semantic_check_duplicates_with_candidates():
    payload = {
        "texto_objetivo": "Como estudiante quiero consultar mis notas semestrales.",
        "candidates": [
            {
                "id": 10,
                "title": "Ver calificaciones",
                "text": "Como alumno deseo revisar notas del semestre.",
            },
            {
                "id": 11,
                "title": "Recibos",
                "text": "Como estudiante quiero descargar el recibo de matricula.",
            },
        ],
        "threshold": 0.50,
    }
    resp = client.post(
        "/api/v1/semantic/check-duplicates", json=payload, headers=_cabecera_estudiante()
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_evaluated"] == 2
    assert len(data["matches"]) >= 1
    assert data["matches"][0]["story_id"] == 10
