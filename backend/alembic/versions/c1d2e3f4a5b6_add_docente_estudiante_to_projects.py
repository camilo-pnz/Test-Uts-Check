"""add_docente_estudiante_to_projects

Revision ID: c1d2e3f4a5b6
Revises: 88963c0263a8
Create Date: 2026-11-03 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c1d2e3f4a5b6"
down_revision: str | None = "88963c0263a8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_cols = [c["name"] for c in insp.get_columns("projects")]

    # batch_alter_table: en PostgreSQL emite el mismo ALTER; en SQLite (que no admite
    # ALTER de restricciones) recrea la tabla. Así `alembic upgrade head` sirve en ambos.
    with op.batch_alter_table("projects") as batch:
        if "docente_id" not in existing_cols:
            batch.add_column(
                sa.Column(
                    "docente_id",
                    sa.Integer(),
                    sa.ForeignKey("users.id", name="fk_projects_docente_id_users"),
                    nullable=True,
                ),
            )
        if "estudiante_id" not in existing_cols:
            batch.add_column(
                sa.Column(
                    "estudiante_id",
                    sa.Integer(),
                    sa.ForeignKey("users.id", name="fk_projects_estudiante_id_users"),
                    nullable=True,
                ),
            )


def downgrade() -> None:
    with op.batch_alter_table("projects") as batch:
        batch.drop_column("estudiante_id")
        batch.drop_column("docente_id")
