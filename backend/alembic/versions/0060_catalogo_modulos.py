"""Administrador de módulos: catálogo central (pl_modulos) y acceso beta / con vencimiento por despacho.

Solo agrega una tabla y dos columnas; no toca datos existentes. Reversible.

Revision ID: 0060
Revises: 0059
"""
import sqlalchemy as sa
from alembic import op

revision = "0060"
down_revision = "0059"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pl_modulos",
        sa.Column("clave", sa.String(40), primary_key=True),
        sa.Column("estado", sa.String(15), nullable=False, server_default="activo"),
        sa.Column("orden", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("datos", sa.JSON(), nullable=True),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actualizado_por", sa.String(254), nullable=True),
    )
    op.add_column("organizacion_modulos", sa.Column("beta", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("organizacion_modulos", sa.Column("vence", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("organizacion_modulos", "vence")
    op.drop_column("organizacion_modulos", "beta")
    op.drop_table("pl_modulos")
