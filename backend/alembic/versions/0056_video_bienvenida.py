"""Video de bienvenida para los despachos que se registran (enlace configurado en el panel comercial).

Revision ID: 0056
Revises: 0055
"""
import sqlalchemy as sa
from alembic import op

revision = "0056"
down_revision = "0055"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cm_config", sa.Column("video_bienvenida_url", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("cm_config", "video_bienvenida_url")
