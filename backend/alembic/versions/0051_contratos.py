"""Contratos con firma electrónica simple: plantillas propias, contratos, firmantes y bitácora.

Revision ID: 0051
Revises: 0050
"""
import sqlalchemy as sa
from alembic import op

revision = "0051"
down_revision = "0050"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def _org():
    return sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, index=True)


def _usuario(nombre):
    return sa.Column(nombre, sa.Integer, sa.ForeignKey("usuarios.id", ondelete="SET NULL"))


def upgrade() -> None:
    op.create_table(
        "ct_plantillas", sa.Column("id", sa.Integer, primary_key=True), _org(),
        sa.Column("nombre", sa.String(200), nullable=False), sa.Column("materia", sa.String(40)),
        sa.Column("cuerpo", sa.Text, nullable=False), _usuario("creado_por_id"), sa.Column("creado_en", TZ, nullable=False))
    op.create_table(
        "ct_contratos", sa.Column("id", sa.Integer, primary_key=True), _org(),
        sa.Column("cliente_id", sa.Integer, sa.ForeignKey("cr_clientes.id", ondelete="SET NULL"), index=True),
        sa.Column("titulo", sa.String(250), nullable=False), sa.Column("plantilla", sa.String(60)),
        sa.Column("cuerpo", sa.Text, nullable=False), sa.Column("valores", sa.JSON), sa.Column("texto_final", sa.Text),
        sa.Column("sha256", sa.String(64)), sa.Column("estado", sa.String(12), nullable=False, server_default="borrador"),
        sa.Column("mensaje", sa.Text), sa.Column("vence_en", TZ), sa.Column("pdf_original", sa.String(300)),
        sa.Column("pdf_final", sa.String(300)), sa.Column("pdf_final_sha256", sa.String(64)),
        sa.Column("enviado_en", TZ), sa.Column("firmado_en", TZ), _usuario("creado_por_id"),
        sa.Column("creado_en", TZ, nullable=False), sa.Column("actualizado_en", TZ, nullable=False))
    op.create_table(
        "ct_firmantes", sa.Column("id", sa.Integer, primary_key=True), _org(),
        sa.Column("contrato_id", sa.Integer, sa.ForeignKey("ct_contratos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("orden", sa.Integer, nullable=False, server_default="0"), sa.Column("rol", sa.String(12), nullable=False),
        sa.Column("caracter", sa.String(120)), sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("email", sa.String(254)), sa.Column("telefono", sa.String(20)), _usuario("usuario_id"),
        sa.Column("estado", sa.String(12), nullable=False, server_default="pendiente"),
        sa.Column("verificacion", sa.String(12), nullable=False, server_default="correo"),
        sa.Column("token_hash", sa.String(64), unique=True), sa.Column("token_pista", sa.String(8)),
        sa.Column("codigo_hash", sa.String(64)), sa.Column("codigo_expira_en", TZ),
        sa.Column("codigo_intentos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("codigos_enviados", sa.Integer, nullable=False, server_default="0"),
        sa.Column("sesion_hash", sa.String(64)),
        sa.Column("sesion_expira_en", TZ), sa.Column("verificado_en", TZ), sa.Column("abierto_en", TZ),
        sa.Column("firmado_en", TZ), sa.Column("nombre_escrito", sa.String(200)), sa.Column("firma_png", sa.String(300)),
        sa.Column("ip", sa.String(64)), sa.Column("agente", sa.String(300)), sa.Column("motivo_rechazo", sa.Text))
    op.create_table(
        "ct_eventos", sa.Column("id", sa.Integer, primary_key=True), _org(),
        sa.Column("contrato_id", sa.Integer, sa.ForeignKey("ct_contratos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("firmante_id", sa.Integer, sa.ForeignKey("ct_firmantes.id", ondelete="SET NULL")),
        sa.Column("tipo", sa.String(30), nullable=False), sa.Column("detalle", sa.String(500)), sa.Column("ip", sa.String(64)),
        sa.Column("creado_en", TZ, nullable=False))


def downgrade() -> None:
    for t in ("ct_eventos", "ct_firmantes", "ct_contratos", "ct_plantillas"):
        op.drop_table(t)
