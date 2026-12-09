"""Dictamen de la institución en el expediente de nómina (opcional), para compararlo con los recibos.

Revision ID: 0052
Revises: 0051
"""
import sqlalchemy as sa
from alembic import op

revision = "0052"
down_revision = "0051"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("expedientes", sa.Column("dictamen_monto", sa.Numeric(14, 2)))
    op.add_column("expedientes", sa.Column("dictamen_institucion", sa.String(80)))
    op.add_column("expedientes", sa.Column("dictamen_fecha", sa.Date))
    op.add_column("expedientes", sa.Column("dictamen_folio", sa.String(80)))
    op.add_column("expedientes", sa.Column("dictamen_nota", sa.Text))


def downgrade() -> None:
    for c in ("dictamen_nota", "dictamen_folio", "dictamen_fecha", "dictamen_institucion", "dictamen_monto"):
        op.drop_column("expedientes", c)
