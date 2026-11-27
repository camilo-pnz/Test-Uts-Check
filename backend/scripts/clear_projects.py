"""Script para limpiar todos los registros de proyectos e historias en la base de datos manteniendo los usuarios demo intactos."""

import os
import sys

# Agregar backend al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal
from app.models.evaluation import EvaluationResult
from app.models.expert_review import ExpertReview
from app.models.project import Project
from app.models.story import AcceptanceCriteria, UserStory
from app.models.user import User


def clear_projects_data():
    db = SessionLocal()
    try:
        n_proj = db.query(Project).count()
        n_stories = db.query(UserStory).count()
        n_crit = db.query(AcceptanceCriteria).count()
        n_evals = db.query(EvaluationResult).count()
        n_reviews = db.query(ExpertReview).count()
        n_users = db.query(User).count()

        print("Estado antes de la limpieza:")
        print(f" - Proyectos: {n_proj}")
        print(f" - Historias: {n_stories}")
        print(f" - Criterios de Aceptación: {n_crit}")
        print(f" - Evaluaciones NLP: {n_evals}")
        print(f" - Revisiones Docentes: {n_reviews}")
        print(f" - Usuarios (se mantendrán): {n_users}")

        # Eliminar en orden de dependencias de foreign keys
        del_reviews = db.query(ExpertReview).delete(synchronize_session=False)
        del_evals = db.query(EvaluationResult).delete(synchronize_session=False)
        del_crit = db.query(AcceptanceCriteria).delete(synchronize_session=False)
        del_stories = db.query(UserStory).delete(synchronize_session=False)
        del_proj = db.query(Project).delete(synchronize_session=False)

        db.commit()

        print("\nLimpieza completada con éxito:")
        print(f" - {del_reviews} revisiones docentes eliminadas.")
        print(f" - {del_evals} evaluaciones NLP eliminadas.")
        print(f" - {del_crit} criterios eliminados.")
        print(f" - {del_stories} historias eliminadas.")
        print(f" - {del_proj} proyectos eliminados.")
        print(f" - {db.query(User).count()} usuarios conservados intactos.")

    except Exception as e:
        db.rollback()
        print(f"Error durante la limpieza: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    clear_projects_data()
