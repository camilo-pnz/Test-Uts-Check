"""Criterios generales por proyecto, criterios específicos por HU y último editor."""

from __future__ import annotations

import csv
import io

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash
from app.db.session import SessionLocal, init_db
from app.main import app
from app.models.user import User, UserRole

client = TestClient(app)

TEXTO = "Como estudiante quiero descargar mi certificado en PDF para presentarlo en mi trabajo"


def _user(db: Session, email: str, role: UserRole) -> User:
    u = db.query(User).filter(User.email == email).first()
    if not u:
        u = User(email=email, hashed_password=get_password_hash("x"), full_name=email, role=role)
        db.add(u)
        db.commit()
        db.refresh(u)
    return u


def _h(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=str(user.id))}"}


def test_criterios_docente_y_ultimo_editor() -> None:
    init_db()
    db = SessionLocal()
    try:
        docente = _user(db, "crit.doc@uts.edu.co", UserRole.DOCENTE)
        estudiante = _user(db, "crit.est@uts.edu.co", UserRole.ESTUDIANTE)
        # Proyecto del estudiante asignado explícitamente a este docente
        from app.models.project import Project

        proj = Project(
            name="Proyecto criterios",
            owner_id=estudiante.id,
            estudiante_id=estudiante.id,
            docente_id=docente.id,
        )
        db.add(proj)
        db.commit()
        db.refresh(proj)
        pid = proj.id

        # Criterios generales: el estudiante no puede, el docente sí
        r = client.put(
            f"/api/v1/projects/{pid}/criteria",
            json={"criteria": ["Debe ser accesible"]},
            headers=_h(estudiante),
        )
        assert r.status_code == 403
        r = client.put(
            f"/api/v1/projects/{pid}/criteria",
            json={"criteria": ["Debe ser accesible", "  ", "Debe cargar en menos de 3 s"]},
            headers=_h(docente),
        )
        assert r.status_code == 200, r.text
        assert [c["description"] for c in r.json()["general_criteria"]] == [
            "Debe ser accesible",
            "Debe cargar en menos de 3 s",
        ]

        # El estudiante crea una HU: es su autor y último editor
        r = client.post(
            f"/api/v1/projects/{pid}/stories",
            headers=_h(estudiante),
            json={
                "title": "Descargar certificado",
                "text": TEXTO,
                "acceptance_criteria": [
                    {
                        "description": "Dado que estoy matriculado, cuando pido el PDF, entonces se descarga"
                    }
                ],
            },
        )
        assert r.status_code == 201, r.text
        sid = r.json()["id"]
        assert r.json()["last_editor"]["role"] == "ESTUDIANTE"

        # Solo el docente asigna criterios específicos
        r = client.put(
            f"/api/v1/stories/{sid}/teacher-criteria",
            json={"criteria": ["Incluir sello institucional"]},
            headers=_h(estudiante),
        )
        assert r.status_code == 403
        r = client.put(
            f"/api/v1/stories/{sid}/teacher-criteria",
            json={"criteria": ["Incluir sello institucional"]},
            headers=_h(docente),
        )
        assert r.status_code == 200, r.text
        crit = r.json()["acceptance_criteria"]
        assert [c["by_teacher"] for c in crit] == [False, True]
        assert r.json()["last_editor"]["role"] == "DOCENTE"

        # El estudiante edita sus criterios: los del docente se conservan
        r = client.put(
            f"/api/v1/stories/{sid}",
            headers=_h(estudiante),
            json={
                "acceptance_criteria": [
                    {
                        "description": "Dado que existe el usuario, cuando descarga, entonces obtiene el PDF"
                    }
                ],
            },
        )
        assert r.status_code == 200, r.text
        crit = r.json()["acceptance_criteria"]
        assert sorted(c["by_teacher"] for c in crit) == [False, True]
        assert any(
            c["description"] == "Incluir sello institucional" and c["by_teacher"] for c in crit
        )
        assert r.json()["last_editor"]["role"] == "ESTUDIANTE"

        # La reevaluación no falla con criterios del docente presentes
        r = client.post(f"/api/v1/stories/{sid}/evaluate", headers=_h(estudiante))
        assert r.status_code == 200, r.text

        # Exportaciones: distinguen criterios del docente y roles
        r = client.get(f"/api/v1/exports/projects/{pid}/json", headers=_h(docente))
        assert r.status_code == 200, r.text
        data = r.json()
        assert [c["description"] for c in data["project"]["general_criteria"]] == [
            "Debe ser accesible",
            "Debe cargar en menos de 3 s",
        ]
        hu = data["stories"][0]
        assert hu["author_role"] == "Estudiante"
        assert sorted(c["by_teacher"] for c in hu["acceptance_criteria"]) == [False, True]

        r = client.get(f"/api/v1/exports/projects/{pid}/csv", headers=_h(docente))
        assert r.status_code == 200, r.text
        filas = list(csv.reader(io.StringIO(r.text.lstrip("﻿"))))
        cab, fila = filas[0], filas[1]
        # Por nombre de columna: el Sprint 8 agregó «Requerimiento» al final
        for nombre in ("Rol Autor", "Última Edición Por", "Criterios Docente (Cant)"):
            assert nombre in cab
        assert fila[cab.index("Rol Autor")].strip() == "Estudiante"
        assert fila[cab.index("Criterios Docente (Cant)")] == "1"

        r = client.get(f"/api/v1/exports/projects/{pid}/xlsx", headers=_h(docente))
        assert r.status_code == 200, r.text
    finally:
        db.close()
