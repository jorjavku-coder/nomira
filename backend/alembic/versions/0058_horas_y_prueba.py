"""Registro de horas (tm_registros) y días de prueba gratis configurables (cm_config.dias_prueba).

Revision ID: 0058
Revises: 0057
"""
import sqlalchemy as sa
from alembic import op

revision = "0058"
down_revision = "0057"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cm_config", sa.Column("dias_prueba", sa.Integer, nullable=False, server_default="2"))
    op.create_table(
        "tm_registros",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("usuario_id", sa.Integer, sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("asunto_id", sa.Integer, sa.ForeignKey("ag_asuntos.id", ondelete="SET NULL"), index=True),
        sa.Column("cliente_id", sa.Integer, sa.ForeignKey("cr_clientes.id", ondelete="SET NULL"), index=True),
        sa.Column("descripcion", sa.String(300), nullable=False),
        sa.Column("inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fin", sa.DateTime(timezone=True)),
        sa.Column("minutos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("tarifa_hora", sa.Numeric(14, 2)),
        sa.Column("facturable", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("cargo_id", sa.Integer, sa.ForeignKey("cr_cargos.id", ondelete="SET NULL"), index=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("tm_registros")
    op.drop_column("cm_config", "dias_prueba")
