"""Reestructura por materias, etapa 1: materias que practica cada despacho.

Solo agrega una tabla; no toca datos existentes. Reversible.

Revision ID: 0054
Revises: 0053
"""
import sqlalchemy as sa
from alembic import op

revision = "0054"
down_revision = "0053"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organizacion_materias",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("materia", sa.String(30), nullable=False),
        sa.Column("activa", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("orden", sa.Integer, nullable=False, server_default="0"),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organizacion_id", "materia", name="uq_organizacion_materia"),
    )


def downgrade() -> None:
    op.drop_table("organizacion_materias")
