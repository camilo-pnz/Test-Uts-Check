"""add_security_blocks: registro de entradas bloqueadas, apelaciones y resolución

Revision ID: e3f4a5b6c7d8
Revises: d2e3f4a5b6c7
Create Date: 2026-11-10 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e3f4a5b6c7d8"
down_revision: str | None = "d2e3f4a5b6c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if "security_blocks" in insp.get_table_names():
        return
    op.create_table(
        "security_blocks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("ip", sa.String(64), nullable=False),
        sa.Column("tipo", sa.String(32), nullable=False),
        sa.Column("campo", sa.String(64), nullable=False),
        sa.Column("fragmento", sa.Text(), nullable=False),
        sa.Column("ruta", sa.String(255), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="REGISTRADO"),
        sa.Column("apelacion_motivo", sa.Text(), nullable=True),
        sa.Column("resuelto_por_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resuelto_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_security_blocks_id", "security_blocks", ["id"])
    op.create_index("ix_security_blocks_user_id", "security_blocks", ["user_id"])
    op.create_index("ix_security_blocks_ip", "security_blocks", ["ip"])
    op.create_index("ix_security_blocks_created_at", "security_blocks", ["created_at"])


def downgrade() -> None:
    op.drop_table("security_blocks")
