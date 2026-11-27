"""
tests/test_deletion_and_criteria.py — Pruebas unitarias e integración para:
1. Modificación de Criterios de Aceptación (Gherkin BDD) en historias existentes.
2. Eliminación de Historias de Usuario con borrado en cascada (criterios, evaluaciones).
3. Eliminación de Proyectos con borrado en cascada (historias hijas y relaciones).
4. Control de permisos para borrado.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash
from app.db.session import SessionLocal
from app.main import app
from app.models.story import AcceptanceCriteria, UserStory
from app.models.user import User, UserRole

client = TestClient(app)


@pytest.fixture(scope="module")
def db() -> Session:
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="module")
def setup_test_data(db: Session):
    estudiante = db.query(User).filter(User.email == "estudiante.delete@uts.edu.co").first()
    if not estudiante:
        estudiante = User(
            email="estudiante.delete@uts.edu.co",
            hashed_password=get_password_hash("testpass"),
            full_name="Estudiante Pruebas Delete",
            role=UserRole.ESTUDIANTE,
            is_active=True,
        )
        db.add(estudiante)
        db.commit()
        db.refresh(estudiante)

    otro_estudiante = db.query(User).filter(User.email == "otro.delete@uts.edu.co").first()
    if not otro_estudiante:
        otro_estudiante = User(
            email="otro.delete@uts.edu.co",
            hashed_password=get_password_hash("testpass"),
            full_name="Otro Estudiante",
            role=UserRole.ESTUDIANTE,
            is_active=True,
        )
        db.add(otro_estudiante)
        db.commit()
        db.refresh(otro_estudiante)

    token_estudiante = create_access_token(estudiante.id)
    token_otro = create_access_token(otro_estudiante.id)

    return {
        "estudiante": estudiante,
        "token_estudiante": token_estudiante,
        "otro_estudiante": otro_estudiante,
        "token_otro": token_otro,
    }


def test_modify_acceptance_criteria(db: Session, setup_test_data):
    """Verifica que se puedan actualizar, añadir o eliminar criterios de aceptación de una HU."""
    data = setup_test_data
    token = data["token_estudiante"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Crear proyecto
    res = client.post(
        "/api/v1/projects",
        json={
            "name": "Proyecto Modificar Criterios",
            "description": "Prueba de edición de criterios",
        },
        headers=headers,
    )
    assert res.status_code == 201
    proj_id = res.json()["id"]

    # 2. Crear historia inicial con 1 criterio
    res = client.post(
        f"/api/v1/projects/{proj_id}/stories",
        json={
            "title": "Historia con Criterios Iniciales",
            "text": "Como estudiante quiero ver mis notas finales para saber si aprobé la asignatura.",
            "acceptance_criteria": [
                {
                    "description": "Dado que ingreso a mis asignaturas, cuando hago clic en notas, entonces veo el promedio.",
                    "order": 1,
                }
            ],
        },
        headers=headers,
    )
    assert res.status_code == 201
    story_id = res.json()["id"]
    assert len(res.json().get("acceptance_criteria", [])) == 1

    # 3. Modificar historia agregando más criterios y modificando el existente
    res = client.put(
        f"/api/v1/stories/{story_id}",
        json={
            "title": "Historia con Criterios Actualizados",
            "text": "Como estudiante quiero consultar el boletín detallado de notas para verificar cada corte.",
            "acceptance_criteria": [
                {
                    "description": "Dado que estoy autenticado, cuando selecciono el semestre, veo notas de corte 1, 2 y 3.",
                    "order": 1,
                },
                {
                    "description": "Dado que el docente no ha subido notas, cuando consulto, veo la alerta pendiente.",
                    "order": 2,
                },
                {
                    "description": "Dado que tengo reclamos, cuando presiono apelar, se abre el formulario institucional.",
                    "order": 3,
                },
            ],
        },
        headers=headers,
    )
    assert res.status_code == 200
    updated_story = res.json()
    assert len(updated_story["acceptance_criteria"]) == 3
    assert updated_story["version"] == 2
    assert "boletín detallado" in updated_story["text"]

    # 4. Verificar re-evaluación con los nuevos criterios
    res_eval = client.post(f"/api/v1/stories/{story_id}/evaluate", headers=headers)
    assert res_eval.status_code == 200
    eval_data = res_eval.json()
    assert eval_data["score_global"] > 0


def test_delete_story_cascade(db: Session, setup_test_data):
    """Verifica que al eliminar una HU, se elimine de la base de datos y limpie sus criterios."""
    data = setup_test_data
    token = data["token_estudiante"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Crear proyecto y HU
    res = client.post(
        "/api/v1/projects",
        json={"name": "Proyecto Para Borrar HU", "description": "Prueba de borrado de historia"},
        headers=headers,
    )
    proj_id = res.json()["id"]

    res_story = client.post(
        f"/api/v1/projects/{proj_id}/stories",
        json={
            "title": "HU a ser eliminada",
            "text": "Como usuario quiero un botón para borrar cosas para mantener el orden.",
            "acceptance_criteria": [
                {
                    "description": "Dado que hago clic en borrar, cuando confirmo, la historia desaparece.",
                    "order": 1,
                }
            ],
        },
        headers=headers,
    )
    story_id = res_story.json()["id"]

    # 2. Borrar la historia
    res_del = client.delete(f"/api/v1/stories/{story_id}", headers=headers)
    assert res_del.status_code == 204

    # 3. Intentar obtener la historia eliminada
    res_get = client.get(f"/api/v1/stories/{story_id}", headers=headers)
    assert res_get.status_code == 404

    # 4. Verificar en base de datos directa
    story_in_db = db.get(UserStory, story_id)
    assert story_in_db is None
    criteria_in_db = (
        db.query(AcceptanceCriteria).filter(AcceptanceCriteria.story_id == story_id).all()
    )
    assert len(criteria_in_db) == 0


def test_delete_project_cascade(db: Session, setup_test_data):
    """Verifica que al eliminar un proyecto, se elimine el proyecto y todas sus historias hijas en cascada."""
    data = setup_test_data
    token = data["token_estudiante"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Crear proyecto
    res = client.post(
        "/api/v1/projects",
        json={
            "name": "Proyecto A Eliminar Completamente",
            "description": "Prueba de borrado en cascada",
        },
        headers=headers,
    )
    proj_id = res.json()["id"]

    # 2. Agregar 2 historias
    res_h1 = client.post(
        f"/api/v1/projects/{proj_id}/stories",
        json={
            "title": "HU Hija 1",
            "text": "Como usuario quiero característica A para lograr objetivo A.",
        },
        headers=headers,
    )
    h1_id = res_h1.json()["id"]

    res_h2 = client.post(
        f"/api/v1/projects/{proj_id}/stories",
        json={
            "title": "HU Hija 2",
            "text": "Como usuario quiero característica B para lograr objetivo B.",
        },
        headers=headers,
    )
    h2_id = res_h2.json()["id"]

    # 3. Borrar el proyecto
    res_del = client.delete(f"/api/v1/projects/{proj_id}", headers=headers)
    assert res_del.status_code == 204

    # 4. Verificar que el proyecto ya no existe
    res_get = client.get(f"/api/v1/projects/{proj_id}", headers=headers)
    assert res_get.status_code == 404

    # 5. Verificar que las historias hijas fueron borradas en cascada
    story1 = db.get(UserStory, h1_id)
    assert story1 is None
    story2 = db.get(UserStory, h2_id)
    assert story2 is None


def test_delete_unauthorized_forbidden(db: Session, setup_test_data):
    """Verifica que un usuario no pueda eliminar historias de otro proyecto sin autorización."""
    data = setup_test_data
    token_estudiante = data["token_estudiante"]
    token_otro = data["token_otro"]

    # Crear proyecto como estudiante 1
    res = client.post(
        "/api/v1/projects",
        json={"name": "Proyecto Privado 1", "description": "Propiedad de estudiante 1"},
        headers={"Authorization": f"Bearer {token_estudiante}"},
    )
    proj_id = res.json()["id"]

    res_story = client.post(
        f"/api/v1/projects/{proj_id}/stories",
        json={"title": "HU Privada", "text": "Como dueño quiero proteger mi contenido de otros."},
        headers={"Authorization": f"Bearer {token_estudiante}"},
    )
    story_id = res_story.json()["id"]

    # Intentar eliminar como estudiante 2
    res_del_story = client.delete(
        f"/api/v1/stories/{story_id}",
        headers={"Authorization": f"Bearer {token_otro}"},
    )
    # Debe rechazar con 403 o 404
    assert res_del_story.status_code in [403, 404]

    res_del_proj = client.delete(
        f"/api/v1/projects/{proj_id}",
        headers={"Authorization": f"Bearer {token_otro}"},
    )
    assert res_del_proj.status_code in [403, 404]
