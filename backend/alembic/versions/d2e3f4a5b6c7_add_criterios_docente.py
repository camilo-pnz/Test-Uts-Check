"""add_criterios_docente: criterios generales de proyecto, criterios por docente y último editor

Revision ID: d2e3f4a5b6c7
Revises: c1d2e3f4a5b6
Create Date: 2026-11-10 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d2e3f4a5b6c7"
down_revision: str | None = "c1d2e3f4a5b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if "project_criteria" not in insp.get_table_names():
        op.create_table(
            "project_criteria",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("order", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        )
        op.create_index("ix_project_criteria_id", "project_criteria", ["id"])
    story_cols = [c["name"] for c in insp.get_columns("user_stories")]
    # batch_alter_table: en PostgreSQL emite el mismo ALTER; en SQLite (que no admite
    # ALTER de restricciones) recrea la tabla. Así `alembic upgrade head` sirve en ambos.
    if "last_editor_id" not in story_cols:
        with op.batch_alter_table("user_stories") as batch:
            batch.add_column(
                sa.Column(
                    "last_editor_id",
                    sa.Integer(),
                    sa.ForeignKey("users.id", name="fk_user_stories_last_editor_id_users"),
                    nullable=True,
                ),
            )
    ac_cols = [c["name"] for c in insp.get_columns("acceptance_criteria")]
    if "by_teacher" not in ac_cols:
        op.add_column(
            "acceptance_criteria",
            sa.Column("by_teacher", sa.Boolean(), nullable=False, server_default=sa.false()),
        )


def downgrade() -> None:
    with op.batch_alter_table("acceptance_criteria") as batch:
        batch.drop_column("by_teacher")
    with op.batch_alter_table("user_stories") as batch:
        batch.drop_column("last_editor_id")
    op.drop_table("project_criteria")
