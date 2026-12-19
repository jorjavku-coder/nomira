"""Notificaciones en el celular (Web Push) y recordatorio diario de revisión del SISE. Solo agrega; reversible.

Revision ID: 0063
Revises: 0062
"""
import sqlalchemy as sa
from alembic import op

revision = "0063"
down_revision = "0062"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "push_suscripciones",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("organizacion_id", sa.Integer(), sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("endpoint", sa.String(600), nullable=False, unique=True),
        sa.Column("p256dh", sa.String(200), nullable=False),
        sa.Column("auth", sa.String(100), nullable=False),
        sa.Column("dispositivo", sa.String(120), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ultimo_envio", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "pl_secretos",
        sa.Column("clave", sa.String(40), primary_key=True),
        sa.Column("valor", sa.Text(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("ag_preferencias", sa.Column("push_detalle", sa.String(10), nullable=False, server_default="reservado"))
    op.add_column("ag_preferencias", sa.Column("recordatorio_sise", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("ag_preferencias", sa.Column("ultimo_recordatorio_sise", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("ag_preferencias", "ultimo_recordatorio_sise")
    op.drop_column("ag_preferencias", "recordatorio_sise")
    op.drop_column("ag_preferencias", "push_detalle")
    op.drop_table("pl_secretos")
    op.drop_table("push_suscripciones")
