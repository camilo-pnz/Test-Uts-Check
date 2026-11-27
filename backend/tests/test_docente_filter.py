"""
Pruebas de filtrado automático de proyectos y control de acceso por docente.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash
from app.db.session import SessionLocal
from app.main import app
from app.models.project import Project, ProjectStatus
from app.models.user import User, UserRole

client = TestClient(app)


@pytest.fixture(scope="module")
def db() -> Session:
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="module")
def teachers_and_projects(db: Session):
    # Crear Docente 1
    t1 = db.query(User).filter(User.email == "docente.filtro.1@uts.edu.co").first()
    if not t1:
        t1 = User(
            email="docente.filtro.1@uts.edu.co",
            hashed_password=get_password_hash("postgres"),
            full_name="Docente Filtro 1",
            role=UserRole.DOCENTE,
            is_active=True,
        )
        db.add(t1)
        db.commit()
        db.refresh(t1)

    # Crear Docente 2
    t2 = db.query(User).filter(User.email == "docente.filtro.2@uts.edu.co").first()
    if not t2:
        t2 = User(
            email="docente.filtro.2@uts.edu.co",
            hashed_password=get_password_hash("postgres"),
            full_name="Docente Filtro 2",
            role=UserRole.DOCENTE,
            is_active=True,
        )
        db.add(t2)
        db.commit()
        db.refresh(t2)

    # Proyecto asignado a Docente 1
    p_t1 = Project(
        name="Proyecto Solo Docente 1",
        description="Asignado a docente 1",
        owner_id=t1.id,
        docente_id=t1.id,
        status=ProjectStatus.ACTIVE,
    )
    # Proyecto asignado a Docente 2
    p_t2 = Project(
        name="Proyecto Solo Docente 2",
        description="Asignado a docente 2",
        owner_id=t2.id,
        docente_id=t2.id,
        status=ProjectStatus.ACTIVE,
    )
    # Proyecto sin docente asignado
    p_unassigned = Project(
        name="Proyecto Sin Docente",
        description="Nadie asignado",
        owner_id=t1.id,
        docente_id=None,
        status=ProjectStatus.ACTIVE,
    )
    db.add_all([p_t1, p_t2, p_unassigned])
    db.commit()
    db.refresh(p_t1)
    db.refresh(p_t2)
    db.refresh(p_unassigned)

    yield {
        "teacher1": t1,
        "teacher2": t2,
        "project_t1": p_t1,
        "project_t2": p_t2,
        "project_unassigned": p_unassigned,
    }

    # Cleanup
    db.delete(p_t1)
    db.delete(p_t2)
    db.delete(p_unassigned)
    db.commit()


def test_docente_project_list_filtering(teachers_and_projects):
    t1 = teachers_and_projects["teacher1"]
    teachers_and_projects["teacher2"]
    token_t1 = create_access_token(t1.id)

    res = client.get(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token_t1}"},
    )
    assert res.status_code == 200
    projects = res.json()
    project_ids = [p["id"] for p in projects]

    # Debe contener su propio proyecto y el no asignado
    assert teachers_and_projects["project_t1"].id in project_ids
    assert teachers_and_projects["project_unassigned"].id in project_ids

    # NO debe contener el proyecto del docente 2
    assert teachers_and_projects["project_t2"].id not in project_ids


def test_docente_forbidden_access_to_other_docente_project(teachers_and_projects):
    t1 = teachers_and_projects["teacher1"]
    token_t1 = create_access_token(t1.id)
    p_t2_id = teachers_and_projects["project_t2"].id

    # Sin acceso se responde 404, igual que si no existiera (F10: no revelar ids)
    res_detail = client.get(
        f"/api/v1/projects/{p_t2_id}",
        headers={"Authorization": f"Bearer {token_t1}"},
    )
    assert res_detail.status_code == 404

    res_analytics = client.get(
        f"/api/v1/analytics/projects/{p_t2_id}",
        headers={"Authorization": f"Bearer {token_t1}"},
    )
    assert res_analytics.status_code == 404

    res_export = client.get(
        f"/api/v1/exports/projects/{p_t2_id}/csv",
        headers={"Authorization": f"Bearer {token_t1}"},
    )
    assert res_export.status_code == 404
