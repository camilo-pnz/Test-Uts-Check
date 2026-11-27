"""add_project_requirements: requerimientos del docente y enlace HU -> requerimiento (Sprint 8)

Revision ID: f4a5b6c7d8e9
Revises: e3f4a5b6c7d8
Create Date: 2026-11-27 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f4a5b6c7d8e9"
down_revision: str | None = "e3f4a5b6c7d8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if "project_requirements" not in insp.get_table_names():
        op.create_table(
            "project_requirements",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("code", sa.String(20), nullable=False),
            sa.Column("type", sa.String(20), nullable=False),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("priority", sa.String(10), nullable=False),
            sa.Column("order", sa.Integer(), nullable=False),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("project_id", "code", name="uq_project_requirements_project_code"),
        )
        op.create_index("ix_project_requirements_id", "project_requirements", ["id"])
        op.create_index(
            "ix_project_requirements_project_id", "project_requirements", ["project_id"]
        )
    story_cols = [c["name"] for c in insp.get_columns("user_stories")]
    # batch_alter_table: ALTER directo en PostgreSQL; en SQLite recrea la tabla con la FK.
    if "requirement_id" not in story_cols:
        with op.batch_alter_table("user_stories") as batch:
            batch.add_column(
                sa.Column(
                    "requirement_id",
                    sa.Integer(),
                    sa.ForeignKey(
                        "project_requirements.id",
                        name="fk_user_stories_requirement_id_project_requirements",
                    ),
                    nullable=True,
                ),
            )
            batch.create_index("ix_user_stories_requirement_id", ["requirement_id"])


def downgrade() -> None:
    with op.batch_alter_table("user_stories") as batch:
        batch.drop_index("ix_user_stories_requirement_id")
        batch.drop_column("requirement_id")
    op.drop_index("ix_project_requirements_project_id", table_name="project_requirements")
    op.drop_index("ix_project_requirements_id", table_name="project_requirements")
    op.drop_table("project_requirements")
