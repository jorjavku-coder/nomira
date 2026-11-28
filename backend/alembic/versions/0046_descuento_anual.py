"""Descuento automático por pago anual (25 % al publicarse).

Revision ID: 0046
Revises: 0045
"""
import sqlalchemy as sa
from alembic import op

revision = "0046"
down_revision = "0045"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cm_config", sa.Column("descuento_anual_pct", sa.Numeric(5, 2), nullable=False, server_default="0"))
    op.execute("UPDATE cm_config SET descuento_anual_pct = 25")


def downgrade() -> None:
    op.drop_column("cm_config", "descuento_anual_pct")
