"""Script para inicializar la base de datos y sembrar usuarios/datos demo para pruebas manuales."""

import sys

from app.core.demo import DOCENTES_DEMO as _DOCENTES
from app.core.demo import ESTUDIANTES_DEMO as _ESTUDIANTES
from app.core.security import get_password_hash
from app.db.session import SessionLocal, init_db
from app.models.project import Project
from app.models.story import StoryStatus, UserStory
from app.models.user import User, UserRole

# Clave común de las cuentas demo, SOLO para desarrollo local. En el navegador no se usa:
# el cambio rápido de usuario entra por /auth/demo-login (activo solo con DEMO_MODE).
CLAVE_DEMO = "postgres"

DOCENTES_DEMO = [
    {"email": c["email"], "name": c["nombre"], "password": CLAVE_DEMO} for c in _DOCENTES
]
ESTUDIANTES_DEMO = [
    {"email": c["email"], "name": c["nombre"], "password": CLAVE_DEMO} for c in _ESTUDIANTES
]


def seed():
    print("[1/3] Verificando e inicializando tablas...")
    init_db()
    db = SessionLocal()
    try:
        print(
            f"[2/3] Verificando y sembrando {len(DOCENTES_DEMO)} docentes y {len(ESTUDIANTES_DEMO)} estudiantes..."
        )

        docentes_creados = []
        for d_info in DOCENTES_DEMO:
            user = db.query(User).filter(User.email == d_info["email"]).first()
            if not user:
                user = User(
                    email=d_info["email"],
                    full_name=d_info["name"],
                    hashed_password=get_password_hash(d_info["password"]),
                    role=UserRole.DOCENTE,
                    is_active=True,
                )
                db.add(user)
                db.flush()
                print(f"  -> Docente creado: {user.email}")
            else:
                user.full_name = d_info["name"]
                user.hashed_password = get_password_hash(d_info["password"])
                user.role = UserRole.DOCENTE
            docentes_creados.append(user)

        estudiantes_creados = []
        for e_info in ESTUDIANTES_DEMO:
            user = db.query(User).filter(User.email == e_info["email"]).first()
            if not user:
                user = User(
                    email=e_info["email"],
                    full_name=e_info["name"],
                    hashed_password=get_password_hash(e_info["password"]),
                    role=UserRole.ESTUDIANTE,
                    is_active=True,
                )
                db.add(user)
                db.flush()
                print(f"  -> Estudiante creado: {user.email}")
            else:
                user.full_name = e_info["name"]
                user.hashed_password = get_password_hash(e_info["password"])
                user.role = UserRole.ESTUDIANTE
            estudiantes_creados.append(user)

        print("[3/3] Verificando proyectos demo de prueba...")
        docente_principal = docentes_creados[0]
        estudiante_principal = estudiantes_creados[0]

        proj = db.query(Project).filter(Project.name == "Proyecto Grado UTS - Demo").first()
        if not proj:
            proj = Project(
                name="Proyecto Grado UTS - Demo",
                description="Proyecto de prueba para evaluación de historias de usuario y panel docente",
                owner_id=docente_principal.id,
                docente_id=docente_principal.id,
                estudiante_id=estudiante_principal.id,
            )
            db.add(proj)
            db.flush()

            hu1 = UserStory(
                title="Autenticación de estudiantes con correo institucional",
                text="Como estudiante de las UTS quiero iniciar sesión con mi correo institucional para acceder al sistema de notas",
                project_id=proj.id,
                author_id=estudiante_principal.id,
                status=StoryStatus.SUBMITTED,
                version=1,
            )
            hu2 = UserStory(
                title="Exportar reporte de notas en formato Excel",
                text="Como docente quiero exportar las calificaciones de la asignatura en formato XLSX para respaldar las actas académicas",
                project_id=proj.id,
                author_id=docente_principal.id,
                status=StoryStatus.SUBMITTED,
                version=1,
            )
            db.add_all([hu1, hu2])
            print("  -> Proyecto y HU demo creados correctamente.")
        else:
            proj.docente_id = docente_principal.id
            proj.estudiante_id = estudiante_principal.id

        db.commit()
        print("\n=== Todos los usuarios demo (4 Docentes y 12 Estudiantes) listos ===")
    except Exception as e:
        db.rollback()
        print(f"Error sembrando datos: {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    seed()
