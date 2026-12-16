"""Planes desde el panel: visibilidad pública, destacado, usos de IA y especialidades por plan; usos IA pactados en la asignación.

Solo agrega columnas (todas con valor que conserva el comportamiento actual). Reversible.

Revision ID: 0061
Revises: 0060
"""
import sqlalchemy as sa
from alembic import op

revision = "0061"
down_revision = "0060"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cm_paquetes", sa.Column("visible_publico", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("cm_paquetes", sa.Column("destacado", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("cm_paquetes", sa.Column("ia_usos", sa.Integer(), nullable=True))
    op.add_column("cm_paquetes", sa.Column("especialidades", sa.JSON(), nullable=True))
    op.add_column("cm_asignaciones", sa.Column("ia_usos", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("cm_asignaciones", "ia_usos")
    for c in ("especialidades", "ia_usos", "destacado", "visible_publico"):
        op.drop_column("cm_paquetes", c)
