"""Calendario de cumplimiento y registro de asistencias (módulo de Recursos humanos). Solo agrega tablas; reversible.

Revision ID: 0064
Revises: 0063
"""
import sqlalchemy as sa
from alembic import op

revision = "0064"
down_revision = "0063"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cu_perfiles",
        sa.Column("empresa_id", sa.Integer(), sa.ForeignKey("rh_empresas.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("organizacion_id", sa.Integer(), sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("trabajadores", sa.Integer(), nullable=True),
        sa.Column("tipo_persona", sa.String(10), nullable=False, server_default="moral"),
        sa.Column("servicios_especializados", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("repse_fecha", sa.Date(), nullable=True),
        sa.Column("nom035_ultima", sa.Date(), nullable=True),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "cu_propias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organizacion_id", sa.Integer(), sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("empresa_id", sa.Integer(), sa.ForeignKey("rh_empresas.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("repeticion", sa.String(12), nullable=False, server_default="unica"),
        sa.Column("primera_fecha", sa.Date(), nullable=False),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "cu_tareas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organizacion_id", sa.Integer(), sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("empresa_id", sa.Integer(), sa.ForeignKey("rh_empresas.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("clave", sa.String(30), nullable=False),
        sa.Column("periodo", sa.String(20), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("vence", sa.Date(), nullable=False, index=True),
        sa.Column("estado", sa.String(12), nullable=False, server_default="pendiente"),
        sa.Column("responsable_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cumplida_en", sa.Date(), nullable=True),
        sa.Column("nota", sa.Text(), nullable=True),
        sa.Column("aviso_nivel", sa.Integer(), nullable=False, server_default="99"),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("empresa_id", "clave", "periodo", name="uq_cu_tarea"),
    )
    op.create_table(
        "cu_evidencias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organizacion_id", sa.Integer(), sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tarea_id", sa.Integer(), sa.ForeignKey("cu_tareas.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("archivo", sa.String(300), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("tamano", sa.Integer(), nullable=False),
        sa.Column("subido_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "rh_asistencias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organizacion_id", sa.Integer(), sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("empresa_id", sa.Integer(), sa.ForeignKey("rh_empresas.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("rh_empleados.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tipo", sa.String(8), nullable=False),
        sa.Column("momento", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("origen", sa.String(10), nullable=False, server_default="portal"),
        sa.Column("registrado_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True),
        sa.Column("motivo", sa.String(300), nullable=True),
        sa.Column("anulada", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("anulada_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True),
        sa.Column("anulada_motivo", sa.String(300), nullable=True),
        sa.Column("anulada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("rh_asistencias")
    op.drop_table("cu_evidencias")
    op.drop_table("cu_tareas")
    op.drop_table("cu_propias")
    op.drop_table("cu_perfiles")
