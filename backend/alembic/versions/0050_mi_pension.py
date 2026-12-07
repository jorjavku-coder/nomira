"""Mi pensión ISSEMYM: cuentas de pensionados, revisiones de talones, suscripción y solicitudes de abogado.

Revision ID: 0050
Revises: 0049
"""
import sqlalchemy as sa
from alembic import op

revision = "0050"
down_revision = "0049"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "pn_cuentas",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("nombre", sa.String(200)),
        sa.Column("privacidad_aceptada_en", TZ, nullable=False),
        sa.Column("codigo_hash", sa.String(64)),
        sa.Column("codigo_expira_en", TZ),
        sa.Column("codigo_intentos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("codigo_enviado_en", TZ),
        sa.Column("codigos_hoy", sa.Integer, nullable=False, server_default="0"),
        sa.Column("sesion_version", sa.Integer, nullable=False, server_default="1"),
        sa.Column("ultima_entrada_en", TZ),
        sa.Column("borrada_en", TZ),
        sa.Column("creado_en", TZ, nullable=False),
    )
    op.create_table(
        "pn_revisiones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("cuenta_id", sa.Integer, sa.ForeignKey("pn_cuentas.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tipo", sa.String(12), nullable=False, server_default="informe"),
        sa.Column("estado", sa.String(16), nullable=False, server_default="borrador"),
        sa.Column("total", sa.Numeric(10, 2)),
        sa.Column("stripe_sesion", sa.String(120), index=True),
        sa.Column("referencia_pago", sa.String(120)),
        sa.Column("pagada_en", TZ),
        sa.Column("archivos_borrados_en", TZ),
        sa.Column("creado_en", TZ, nullable=False, index=True),
    )
    op.create_table(
        "pn_talones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("revision_id", sa.Integer, sa.ForeignKey("pn_revisiones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("ruta", sa.String(500)),
        sa.Column("estado", sa.String(12), nullable=False, server_default="leido"),
        sa.Column("lectura", sa.JSON),
        sa.Column("creado_en", TZ, nullable=False),
    )
    op.create_table(
        "pn_suscripciones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("cuenta_id", sa.Integer, sa.ForeignKey("pn_cuentas.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("estado", sa.String(14), nullable=False, server_default="iniciada"),
        sa.Column("total_mensual", sa.Numeric(10, 2), nullable=False),
        sa.Column("stripe_sesion", sa.String(120), index=True),
        sa.Column("stripe_suscripcion", sa.String(120), index=True),
        sa.Column("cancelar_al_final", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("activada_en", TZ),
        sa.Column("cancelada_en", TZ),
        sa.Column("creado_en", TZ, nullable=False),
    )
    op.create_table(
        "pn_solicitudes_abogado",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("cuenta_id", sa.Integer, sa.ForeignKey("pn_cuentas.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("revision_id", sa.Integer, sa.ForeignKey("pn_revisiones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("telefono", sa.String(20)),
        sa.Column("mensaje", sa.Text),
        sa.Column("autorizo_compartir_en", TZ, nullable=False),
        sa.Column("estado", sa.String(12), nullable=False, server_default="nueva"),
        sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="SET NULL"), index=True),
        sa.Column("prospecto_id", sa.Integer, sa.ForeignKey("ld_prospectos.id", ondelete="SET NULL")),
        sa.Column("enviada_en", TZ),
        sa.Column("creado_en", TZ, nullable=False, index=True),
    )


def downgrade() -> None:
    for t in ("pn_solicitudes_abogado", "pn_suscripciones", "pn_talones", "pn_revisiones", "pn_cuentas"):
        op.drop_table(t)
