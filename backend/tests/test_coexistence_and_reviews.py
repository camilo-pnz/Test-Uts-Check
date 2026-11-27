"""
tests/test_coexistence_and_reviews.py — Pruebas de integración para:
1. Convivencia entre evaluación automática (NLP) y valoración experta docente (sin solapamiento).
2. Disponibilidad de ambas calificaciones para estudiante y docente en detalle y listado.
3. Resistencia a re-evaluación del motor NLP (la re-evaluación no borra la nota docente).
4. Actualización de valoración docente sin alterar el histórico del motor automático.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash
from app.db.session import SessionLocal
from app.main import app
from app.models.evaluation import EvaluationResult
from app.models.expert_review import ExpertReview
from app.models.project import Project, ProjectStatus
from app.models.story import AcceptanceCriteria, UserStory
from app.models.user import User, UserRole

client = TestClient(app)


@pytest.fixture(scope="module")
def db() -> Session:
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="module")
def setup_coexistence_data(db: Session):
    # Crear docente evaluador
    docente = db.query(User).filter(User.email == "docente.coexistencia@uts.edu.co").first()
    if not docente:
        docente = User(
            email="docente.coexistencia@uts.edu.co",
            hashed_password=get_password_hash("postgres"),
            full_name="Prof. Coexistencia Evaluativa",
            role=UserRole.DOCENTE,
            is_active=True,
        )
        db.add(docente)
        db.commit()
        db.refresh(docente)

    # Crear estudiante autor
    estudiante = db.query(User).filter(User.email == "estudiante.coexistencia@uts.edu.co").first()
    if not estudiante:
        estudiante = User(
            email="estudiante.coexistencia@uts.edu.co",
            hashed_password=get_password_hash("postgres"),
            full_name="Estudiante Coexistencia",
            role=UserRole.ESTUDIANTE,
            is_active=True,
        )
        db.add(estudiante)
        db.commit()
        db.refresh(estudiante)

    # Crear proyecto asignado al docente y al estudiante
    project = Project(
        name="Proyecto Pruebas Coexistencia",
        description="Verificación de convivencia entre motor NLP y valoración docente",
        owner_id=estudiante.id,
        estudiante_id=estudiante.id,
        docente_id=docente.id,
        status=ProjectStatus.ACTIVE,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    docente_token = create_access_token(docente.id)
    estudiante_token = create_access_token(estudiante.id)

    yield {
        "docente": docente,
        "estudiante": estudiante,
        "project": project,
        "docente_token": docente_token,
        "estudiante_token": estudiante_token,
    }

    # Limpieza
    story_ids_subquery = db.query(UserStory.id).filter(UserStory.project_id == project.id).all()
    story_ids = [s[0] for s in story_ids_subquery]
    if story_ids:
        db.query(ExpertReview).filter(ExpertReview.story_id.in_(story_ids)).delete(
            synchronize_session=False
        )
        db.query(EvaluationResult).filter(EvaluationResult.story_id.in_(story_ids)).delete(
            synchronize_session=False
        )
        db.query(AcceptanceCriteria).filter(AcceptanceCriteria.story_id.in_(story_ids)).delete(
            synchronize_session=False
        )
        db.query(UserStory).filter(UserStory.id.in_(story_ids)).delete(synchronize_session=False)
    db.delete(project)
    db.commit()


def test_coexistence_auto_eval_and_expert_review(setup_coexistence_data):
    """
    Test 1: Creación de historia con evaluación automática por el motor NLP
    seguida de valoración docente experta. Ambas deben coexistir sin solaparse.
    """
    data = setup_coexistence_data
    estudiante_token = data["estudiante_token"]
    docente_token = data["docente_token"]
    project_id = data["project"].id

    # 1. Estudiante crea una HU con criterios BDD
    story_payload = {
        "title": "Registro con correo institucional UTS",
        "text": "Como estudiante de sistemas, quiero registrarme con mi correo institucional UTS para acceder a la plataforma académica de notas.",
        "acceptance_criteria": [
            {
                "description": "Dado que el estudiante ingresa su correo @correo.uts.edu.co, cuando pulsa registrar, entonces recibe un correo de confirmación.",
                "order": 1,
            }
        ],
    }
    resp_create = client.post(
        f"/api/v1/projects/{project_id}/stories",
        json=story_payload,
        headers={"Authorization": f"Bearer {estudiante_token}"},
    )
    assert resp_create.status_code == 201
    story = resp_create.json()
    story_id = story["id"]

    # Verificar que el motor automático generó su evaluación
    assert story["last_evaluation"] is not None
    auto_score_inicial = story["last_evaluation"]["score_global"]
    assert auto_score_inicial > 0
    # Inicialmente no tiene valoración docente
    assert story["latest_review"] is None

    # 2. Docente califica la historia con su criterio experto independiente
    review_payload = {
        "score_experto": 94.0,
        "banda_experto": "Aprobada",
        "comentarios": "Excelente redacción canónica y criterios BDD pertinentes con el dominio académico UTS.",
        "scores_dimensiones": {
            "estructura": 95.0,
            "claridad": 90.0,
            "criterios_ac": 95.0,
            "atomicidad": 95.0,
            "estimabilidad": 95.0,
        },
    }
    resp_review = client.post(
        f"/api/v1/stories/{story_id}/reviews",
        json=review_payload,
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp_review.status_code == 201
    review_data = resp_review.json()
    assert review_data["score_experto"] == 94.0
    assert review_data["banda_experto"] == "Aprobada"
    assert "Excelente" in review_data["comentarios"]

    # 3. Estudiante consulta el detalle de la historia
    resp_get_estudiante = client.get(
        f"/api/v1/stories/{story_id}",
        headers={"Authorization": f"Bearer {estudiante_token}"},
    )
    assert resp_get_estudiante.status_code == 200
    detail_estudiante = resp_get_estudiante.json()

    # Comprobar que AMBAS calificaciones están presentes y NO se sobreescribieron
    assert (
        detail_estudiante["last_evaluation"] is not None
    ), "El motor automático debe seguir presente"
    assert detail_estudiante["last_evaluation"]["score_global"] == auto_score_inicial
    assert (
        detail_estudiante["latest_review"] is not None
    ), "La valoración docente debe estar presente para el estudiante"
    assert detail_estudiante["latest_review"]["score_experto"] == 94.0
    assert detail_estudiante["latest_review"]["evaluator_name"] == "Prof. Coexistencia Evaluativa"
    assert detail_estudiante["latest_review"]["comentarios"] == review_payload["comentarios"]

    # 4. Docente consulta el detalle de la historia y ve exactamente lo mismo
    resp_get_docente = client.get(
        f"/api/v1/stories/{story_id}",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp_get_docente.status_code == 200
    detail_docente = resp_get_docente.json()
    assert detail_docente["last_evaluation"]["score_global"] == auto_score_inicial
    assert detail_docente["latest_review"]["score_experto"] == 94.0


def test_reevaluate_does_not_wipe_expert_review(setup_coexistence_data, db: Session):
    """
    Test 2: Si la historia es re-evaluada por el motor NLP (ej. reanálisis),
    la valoración emitida por el docente NO debe ser eliminada ni alterada.
    """
    data = setup_coexistence_data
    estudiante_token = data["estudiante_token"]
    data["docente_token"]
    project_id = data["project"].id

    # Obtener historias del proyecto
    resp_list = client.get(
        f"/api/v1/projects/{project_id}/stories",
        headers={"Authorization": f"Bearer {estudiante_token}"},
    )
    story_id = resp_list.json()[0]["id"]

    # Re-evaluar con el endpoint del motor NLP
    resp_reeval = client.post(
        f"/api/v1/stories/{story_id}/evaluate",
        headers={"Authorization": f"Bearer {estudiante_token}"},
    )
    assert resp_reeval.status_code == 200
    reeval_data = resp_reeval.json()
    assert reeval_data["score_global"] > 0

    # Consultar detalle tras re-evaluación
    resp_detail = client.get(
        f"/api/v1/stories/{story_id}",
        headers={"Authorization": f"Bearer {estudiante_token}"},
    )
    assert resp_detail.status_code == 200
    detail = resp_detail.json()

    # Verificar que latest_review sigue intacta con la nota del docente
    assert detail["latest_review"] is not None
    assert detail["latest_review"]["score_experto"] == 94.0
    assert detail["latest_review"]["banda_experto"] == "Aprobada"
    assert "Excelente" in detail["latest_review"]["comentarios"]


def test_project_stories_list_includes_both_evaluations(setup_coexistence_data):
    """
    Test 3: El endpoint de listado de historias (/projects/{id}/stories)
    debe incluir tanto last_evaluation como latest_review en cada elemento.
    """
    data = setup_coexistence_data
    project_id = data["project"].id
    docente_token = data["docente_token"]

    resp_list = client.get(
        f"/api/v1/projects/{project_id}/stories",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp_list.status_code == 200
    stories = resp_list.json()
    assert len(stories) >= 1

    target_story = stories[0]
    assert "last_evaluation" in target_story
    assert "latest_review" in target_story
    assert target_story["last_evaluation"] is not None
    assert target_story["latest_review"] is not None
    assert target_story["latest_review"]["score_experto"] == 94.0


def test_expert_review_update_preserves_history(setup_coexistence_data):
    """
    Test 4: El docente puede actualizar su calificación y observaciones sin romper
    la convivencia con la evaluación del motor ni el historial.
    """
    data = setup_coexistence_data
    project_id = data["project"].id
    docente_token = data["docente_token"]
    estudiante_token = data["estudiante_token"]

    resp_list = client.get(
        f"/api/v1/projects/{project_id}/stories",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    story_id = resp_list.json()[0]["id"]

    # Docente actualiza su revisión a 98.0 con nuevas observaciones
    updated_payload = {
        "score_experto": 98.0,
        "banda_experto": "Aprobada",
        "comentarios": "Ajuste tras sustentación oral en laboratorio UTS: Criterios impecables.",
        "scores_dimensiones": {
            "estructura": 100.0,
            "claridad": 95.0,
            "criterios_ac": 100.0,
            "atomicidad": 98.0,
            "estimabilidad": 97.0,
        },
    }
    resp_up = client.post(
        f"/api/v1/stories/{story_id}/reviews",
        json=updated_payload,
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp_up.status_code == 201

    # Verificar que el estudiante recibe la nota actualizada
    resp_detail = client.get(
        f"/api/v1/stories/{story_id}",
        headers={"Authorization": f"Bearer {estudiante_token}"},
    )
    assert resp_detail.status_code == 200
    detail = resp_detail.json()
    assert detail["latest_review"]["score_experto"] == 98.0
    assert "sustentación oral" in detail["latest_review"]["comentarios"]
    assert detail["last_evaluation"] is not None
