"""Correo de avisos del despacho y llaves de la extensión «Enviar a Nomira».

Revision ID: 0057
Revises: 0056
"""
import sqlalchemy as sa
from alembic import op

revision = "0057"
down_revision = "0056"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ag_buzones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("clave", sa.String(32), nullable=False, unique=True),
        sa.Column("activo", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("recibidos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("rechazados", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ultimo_en", sa.DateTime(timezone=True)),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "ag_tokens_extension",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("usuario_id", sa.Integer, sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("nombre", sa.String(80), nullable=False),
        sa.Column("usos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ultimo_uso_en", sa.DateTime(timezone=True)),
        sa.Column("revocado_en", sa.DateTime(timezone=True)),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("ag_tokens_extension")
    op.drop_table("ag_buzones")
