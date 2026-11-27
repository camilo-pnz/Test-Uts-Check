from __future__ import annotations

import logging
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger("hucheck.db")

connect_args = {}
engine_kwargs = {}

if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False
else:
    connect_args["connect_timeout"] = 10
    engine_kwargs.update(
        {
            "pool_pre_ping": True,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_recycle": 1800,
        }
    )

try:
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args=connect_args,
        **engine_kwargs,
    )
    if not settings.DATABASE_URL.startswith("sqlite"):
        with engine.connect() as _test_conn:
            pass
except Exception as exc:
    # En producción no se cae a SQLite: en contenedores efímeros (p. ej. Hugging Face) el disco
    # se borra al reiniciar y se perderían datos sin aviso. Mejor fallar al arrancar.
    if settings.ENVIRONMENT.strip().lower() == "production":
        raise RuntimeError(
            "No se pudo conectar a la base de datos de producción (DATABASE_URL)."
        ) from exc
    logger.warning(
        "Base de datos primaria no disponible (%s). Activando SQLite local (hucheck.db) para desarrollo sin Docker.",
        exc,
    )
    settings.DATABASE_URL = "sqlite:///./hucheck.db"
    engine = create_engine(
        "sqlite:///./hucheck.db",
        connect_args={"check_same_thread": False},
    )

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)

_db_initialized = False


def init_db() -> None:
    """Asegura la creación de tablas y columnas en la base de datos de manera diferida."""
    global _db_initialized
    if not _db_initialized:
        try:
            from sqlalchemy import inspect, text

            from app.db.base import Base

            Base.metadata.create_all(bind=engine)

            # Migración defensiva en caliente para proyectos
            inspector = inspect(engine)
            if "projects" in inspector.get_table_names():
                cols = [c["name"] for c in inspector.get_columns("projects")]
                with engine.begin() as conn:
                    if "docente_id" not in cols:
                        conn.execute(
                            text(
                                "ALTER TABLE projects ADD COLUMN docente_id INTEGER REFERENCES users(id)"
                            )
                        )
                    if "estudiante_id" not in cols:
                        conn.execute(
                            text(
                                "ALTER TABLE projects ADD COLUMN estudiante_id INTEGER REFERENCES users(id)"
                            )
                        )

            # Columnas añadidas después de crear la base (criterios docentes y requerimientos,
            # Sprint 8), para bases creadas antes de su migración
            añadidos = [
                ("user_stories", "last_editor_id", "INTEGER REFERENCES users(id)"),
                ("acceptance_criteria", "by_teacher", "BOOLEAN NOT NULL DEFAULT FALSE"),
                (
                    "user_stories",
                    "requirement_id",
                    "INTEGER REFERENCES project_requirements(id)",
                ),
            ]
            for tabla, col, ddl in añadidos:
                if tabla in inspector.get_table_names():
                    existentes = [c["name"] for c in inspector.get_columns(tabla)]
                    if col not in existentes:
                        with engine.begin() as conn:
                            conn.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {col} {ddl}"))

            _db_initialized = True
        except Exception as e:
            logger.warning("Error inicializando esquema: %s", e)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency de FastAPI que provee una sesión de BD por request.
    Hace rollback automático ante excepciones y siempre cierra la sesión.
    """
    init_db()
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
