"""Pruebas de la asignación automática y equilibrada de proyectos a docentes."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_password_hash
from app.db.session import SessionLocal, init_db
from app.main import app
from app.models.project import Project
from app.models.user import User, UserRole
from app.services.asignacion import siguiente_docente_id

client = TestClient(app)


def _user(db: Session, email: str, role: UserRole) -> User:
    u = db.query(User).filter(User.email == email).first()
    if not u:
        u = User(email=email, hashed_password=get_password_hash("x"), full_name=email, role=role)
        db.add(u)
        db.commit()
        db.refresh(u)
    return u


def test_proyectos_de_estudiante_rotan_entre_docentes() -> None:
    init_db()
    db = SessionLocal()
    previos_activos: list[int] = []
    try:
        # Aislar: desactivar docentes previos (se restauran al final) y crear tres propios
        for d in db.query(User).filter(User.role == UserRole.DOCENTE).all():
            if d.is_active:
                previos_activos.append(d.id)
            d.is_active = False
        db.commit()
        docs = [_user(db, f"rot.doc{i}@uts.edu.co", UserRole.DOCENTE) for i in range(3)]
        for d in docs:
            d.is_active = True
        est = _user(db, "rot.est@uts.edu.co", UserRole.ESTUDIANTE)
        db.commit()
        ids = [d.id for d in docs]
        # Nivelar: quien ya tenga proyectos queda al final del ciclo; medimos solo el patrón
        token = create_access_token(subject=str(est.id))
        asignados = []
        for i in range(6):
            r = client.post(
                "/api/v1/projects",
                json={"name": f"Proyecto rotación {i}", "docente_id": ids[2]},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert r.status_code == 201, r.text
            asignados.append(r.json()["docente_id"])
        # Cada docente recibe exactamente 2 y el docente enviado por el estudiante se ignora
        assert sorted(asignados) == sorted(ids * 2)
        # Ciclo: los 3 primeros son distintos y se repiten en el mismo orden
        assert asignados[:3] == asignados[3:]
        assert len(set(asignados[:3])) == 3
        assert siguiente_docente_id(db) in ids
    finally:
        db.query(Project).filter(Project.name.like("Proyecto rotación %")).delete(
            synchronize_session=False
        )
        db.query(User).filter(User.id.in_(previos_activos)).update(
            {User.is_active: True}, synchronize_session=False
        )
        db.commit()
        db.close()
