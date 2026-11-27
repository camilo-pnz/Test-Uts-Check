"""
tests/test_sprint6.py — Pruebas unitarias e integración para Sprint 6:
Panel Docente, Valoración Experta, Métricas & Exportación Documental.
"""

from __future__ import annotations

import io

import openpyxl
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash
from app.db.session import SessionLocal
from app.main import app
from app.models.evaluation import EvaluationResult
from app.models.project import Project, ProjectStatus
from app.models.story import StoryStatus, UserStory
from app.models.user import User, UserRole
from app.services.analytics import get_project_analytics

client = TestClient(app)


@pytest.fixture(scope="module")
def db() -> Session:
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="module")
def docente_user(db: Session) -> User:
    email = "docente.test.sprint6@correo.uts.edu.co"
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            hashed_password=get_password_hash("Pass123!"),
            full_name="Profesor Evaluador Sprint 6",
            role=UserRole.DOCENTE,
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@pytest.fixture(scope="module")
def estudiante_user(db: Session) -> User:
    email = "estudiante.test.sprint6@correo.uts.edu.co"
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            hashed_password=get_password_hash("Pass123!"),
            full_name="Estudiante Demo Sprint 6",
            role=UserRole.ESTUDIANTE,
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@pytest.fixture(scope="module")
def docente_token(docente_user: User) -> str:
    return create_access_token(docente_user.id)


@pytest.fixture(scope="module")
def estudiante_token(estudiante_user: User) -> str:
    return create_access_token(estudiante_user.id)


@pytest.fixture(scope="module")
def test_project(db: Session, estudiante_user: User, docente_user: User) -> Project:
    # Asignado al docente: un proyecto sin docente solo se puede valorar tras tomarlo (S9)
    project = Project(
        name="Proyecto Cohorte 2026-2 Sprint 6",
        description="Proyecto de prueba para métricas y valoración docente",
        owner_id=estudiante_user.id,
        docente_id=docente_user.id,
        status=ProjectStatus.ACTIVE,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@pytest.fixture(scope="module")
def test_stories(db: Session, test_project: Project, estudiante_user: User) -> list[UserStory]:
    stories_data = [
        (
            "HU01: Autenticación con correo UTS",
            "Como estudiante, quiero iniciar sesión con mi correo institucional para acceder al sistema.",
            85.0,
            "Aprobada",
            {
                "estructura": 100.0,
                "claridad": 90.0,
                "criterios_ac": 80.0,
                "atomicidad": 80.0,
                "estimabilidad": 80.0,
            },
            [
                {
                    "id_regla": "A002",
                    "nombre": "Conectores",
                    "severidad": "MENOR",
                    "mensaje": "Revisar conectores",
                    "sugerencia": "Simplificar",
                }
            ],
        ),
        (
            "HU02: Consulta rápida de notas",
            "Como alumno deseo ver fácil mis notas para saber todo.",
            55.0,
            "Rechazada",
            {
                "estructura": 60.0,
                "claridad": 40.0,
                "criterios_ac": 20.0,
                "atomicidad": 80.0,
                "estimabilidad": 60.0,
            },
            [
                {
                    "id_regla": "C001",
                    "nombre": "Términos vagos",
                    "severidad": "MAYOR",
                    "mensaje": "Palabra fácil",
                    "sugerencia": "Especificar métricas",
                },
                {
                    "id_regla": "CA001",
                    "nombre": "Sin criterios",
                    "severidad": "MAYOR",
                    "mensaje": "Faltan criterios",
                    "sugerencia": "Agregar Gherkin",
                },
            ],
        ),
        (
            "HU03: Descarga de certificados de matrícula",
            "Como estudiante de último semestre, quiero descargar el certificado de matrícula para presentar a la empresa.",
            78.0,
            "Requiere revision",
            {
                "estructura": 90.0,
                "claridad": 80.0,
                "criterios_ac": 60.0,
                "atomicidad": 80.0,
                "estimabilidad": 80.0,
            },
            [
                {
                    "id_regla": "CA002",
                    "nombre": "Criterio sin BDD",
                    "severidad": "MAYOR",
                    "mensaje": "Formato libre",
                    "sugerencia": "Usar Dado/Cuando/Entonces",
                }
            ],
        ),
    ]

    created = []
    for title, text, score, banda, dims, hallazgos in stories_data:
        s = UserStory(
            title=title,
            text=text,
            project_id=test_project.id,
            author_id=estudiante_user.id,
            status=StoryStatus.EVALUATED,
        )
        db.add(s)
        db.commit()
        db.refresh(s)

        ev = EvaluationResult(
            story_id=s.id,
            evaluator_id=None,
            score_global=score,
            banda=banda,
            scores_dimensiones=dims,
            hallazgos=hallazgos,
            rubrica_version="1.1.0",
        )
        db.add(ev)
        db.commit()
        created.append(s)

    return created


def test_api_health_v0_6_0() -> None:
    """Verifica que el endpoint /health reporte versión 0.6.0 y Sprint 6."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["version"] in ("0.6.0", "0.7.0", "0.8.0")
    assert data["sprint"] in (6, 7, 8)


def test_analytics_service_empty_project(db: Session, estudiante_user: User) -> None:
    """Un proyecto sin historias debe retornar métricas en cero sin excepciones."""
    empty_proj = Project(name="Proyecto Vacio", owner_id=estudiante_user.id)
    db.add(empty_proj)
    db.commit()
    db.refresh(empty_proj)

    data = get_project_analytics(empty_proj.id, db)
    assert data["total_historias"] == 0
    assert data["historias_evaluadas"] == 0
    assert data["score_promedio_auto"] == 0.0
    assert data["distribucion_bandas"]["Aprobada"]["count"] == 0


def test_analytics_service_calculated_metrics(
    db: Session, test_project: Project, test_stories: list[UserStory]
) -> None:
    """Verifica el cálculo de promedios, distribución de bandas y top hallazgos."""
    data = get_project_analytics(test_project.id, db)
    assert data["project_id"] == test_project.id
    assert data["total_historias"] == 3
    assert data["historias_evaluadas"] == 3
    assert data["cobertura_evaluacion_pct"] == 100.0

    # Promedio auto de 85, 55 y 78 -> 72.7
    assert 72.0 <= data["score_promedio_auto"] <= 73.0

    # Distribución de bandas
    dist = data["distribucion_bandas"]
    assert dist["Aprobada"]["count"] == 1
    assert dist["Rechazada"]["count"] == 1
    assert dist["Requiere revision"]["count"] == 1

    # Dimensiones
    proms = data["promedios_dimensiones"]
    assert "estructura" in proms
    assert "claridad" in proms
    assert "criterios_ac" in proms
    assert proms["criterios_ac"] < proms["estructura"]

    # Top hallazgos
    top = data["top_hallazgos_frecuentes"]
    assert len(top) >= 1
    rule_ids = [t["id_regla"] for t in top]
    assert any(r in rule_ids for r in ("C001", "CA001", "CA002", "A002"))


def test_expert_review_create_and_get(
    test_project: Project,
    test_stories: list[UserStory],
    docente_token: str,
) -> None:
    """El docente puede calificar una historia y emitir su valoración experta."""
    target_story = test_stories[0]
    payload = {
        "score_experto": 90.0,
        "banda_experto": "Aprobada",
        "comentarios": "Excelente historia de usuario. Cumple criterios INVEST a cabalidad.",
        "scores_dimensiones": {
            "estructura": 100.0,
            "claridad": 95.0,
            "criterios_ac": 85.0,
            "atomicidad": 85.0,
            "estimabilidad": 85.0,
        },
    }

    resp = client.post(
        f"/api/v1/stories/{target_story.id}/reviews",
        json=payload,
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["score_experto"] == 90.0
    assert data["banda_experto"] == "Aprobada"
    assert "Excelente" in data["comentarios"]
    assert data["evaluator_role"] == "DOCENTE"

    # Obtener lista de revisiones
    get_resp = client.get(
        f"/api/v1/stories/{target_story.id}/reviews",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert get_resp.status_code == 200
    revs = get_resp.json()
    assert len(revs) >= 1
    assert revs[0]["score_experto"] == 90.0

    # Verificar que /stories/{id} incluya latest_review
    story_resp = client.get(
        f"/api/v1/stories/{target_story.id}",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert story_resp.status_code == 200
    story_data = story_resp.json()
    assert story_data["latest_review"] is not None
    assert story_data["latest_review"]["score_experto"] == 90.0

    # Verificar que /projects/{id}/stories incluya latest_review en el listado
    list_resp = client.get(
        f"/api/v1/projects/{test_project.id}/stories",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert list_resp.status_code == 200
    stories_list = list_resp.json()
    target_in_list = next((s for s in stories_list if s["id"] == target_story.id), None)
    assert target_in_list is not None
    assert target_in_list["latest_review"] is not None
    assert target_in_list["latest_review"]["score_experto"] == 90.0


def test_concordance_metrics_in_analytics(
    db: Session,
    test_project: Project,
    docente_token: str,
) -> None:
    """Las métricas analíticas deben reflejar la concordancia entre auto y docente."""
    resp = client.get(
        f"/api/v1/analytics/projects/{test_project.id}",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["historias_con_revision_docente"] >= 1
    assert data["score_promedio_docente"] is not None

    conc = data["concordancia_evaluadores"]
    assert conc is not None
    assert conc["total_comparadas"] >= 1
    assert "concordancia_exacta_banda_pct" in conc
    assert "brecha_promedio_score" in conc


def test_export_csv_endpoint(
    test_project: Project,
    docente_token: str,
) -> None:
    """Verifica descarga de archivo CSV con BOM UTF-8 y encabezados correctos."""
    resp = client.get(
        f"/api/v1/exports/projects/{test_project.id}/csv",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp.status_code == 200
    assert "text/csv" in resp.headers["content-type"]
    assert "attachment" in resp.headers["content-disposition"]

    content = resp.content.decode("utf-8")
    # Verificar BOM
    assert content.startswith("\ufeff")
    # Verificar columnas
    assert "Texto de Historia de Usuario" in content
    assert "Score Automático" in content
    assert "Banda Docente" in content
    assert "HU01" in content


def test_export_xlsx_endpoint(
    test_project: Project,
    docente_token: str,
) -> None:
    """Verifica descarga de libro Excel válido con ambas hojas estilizadas."""
    resp = client.get(
        f"/api/v1/exports/projects/{test_project.id}/xlsx",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp.status_code == 200
    assert "application/vnd.openxmlformats" in resp.headers["content-type"]

    # Cargar los bytes con openpyxl para verificar estructura interna
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    sheet_names = wb.sheetnames
    assert "Backlog y Calidad" in sheet_names
    assert "Resumen Académico" in sheet_names

    ws_backlog = wb["Backlog y Calidad"]
    assert ws_backlog.cell(row=1, column=1).value == "ID"
    assert ws_backlog.max_row >= 4  # Cabecera + 3 historias


def test_export_json_endpoint(
    test_project: Project,
    docente_token: str,
) -> None:
    """Verifica descarga de estructura JSON completa del proyecto."""
    resp = client.get(
        f"/api/v1/exports/projects/{test_project.id}/json",
        headers={"Authorization": f"Bearer {docente_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["metadata"]["version"] in ("0.6.0", "0.7.0", "0.8.0")
    assert data["project"]["name"] == test_project.name
    assert "analytics" in data
    assert len(data["stories"]) == 3
