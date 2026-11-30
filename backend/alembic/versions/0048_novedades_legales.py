"""Novedades legales (DOF y periódicos oficiales estatales) y retiro de «Pruebas psicométricas» de la venta.

- gc_publicaciones, gc_preferencias, gc_sincronizacion.
- Las pruebas psicométricas dejan de ofrecerse a despachos nuevos (precio inactivo). Quien ya las tiene contratadas
  las conserva: no se toca ningún módulo contratado ni ningún dato.

Revision ID: 0048
Revises: 0047
"""
import sqlalchemy as sa
from alembic import op

revision = "0048"
down_revision = "0047"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "gc_publicaciones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=True),
        sa.Column("fuente", sa.String(20), nullable=False),
        sa.Column("fecha", sa.Date, nullable=False),
        sa.Column("codigo", sa.String(60), nullable=False),
        sa.Column("edicion", sa.String(20)),
        sa.Column("seccion", sa.String(20)),
        sa.Column("titulo", sa.Text, nullable=False),
        sa.Column("organismo", sa.String(300)),
        sa.Column("url", sa.String(500)),
        sa.Column("materias", sa.JSON),
        sa.Column("relevante", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("fuente", "codigo", "organizacion_id", name="uq_gc_publicacion"),
    )
    op.create_index("ix_gc_publicaciones_organizacion_id", "gc_publicaciones", ["organizacion_id"])
    op.create_index("ix_gc_publicaciones_fuente", "gc_publicaciones", ["fuente"])
    op.create_index("ix_gc_publicaciones_fecha", "gc_publicaciones", ["fecha"])
    op.create_index("ix_gc_publicaciones_relevante", "gc_publicaciones", ["relevante"])
    # Las del DOF son comunes (organizacion_id vacío): en Postgres los NULL no chocan en la llave única, así que se
    # agrega un índice parcial para que una nota no se guarde dos veces.
    op.create_index("uq_gc_publicacion_comun", "gc_publicaciones", ["fuente", "codigo"], unique=True,
                    postgresql_where=sa.text("organizacion_id IS NULL"))
    op.create_table(
        "gc_preferencias",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organizacion_id", sa.Integer, sa.ForeignKey("organizaciones.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("materias", sa.JSON),
        sa.Column("estados", sa.JSON),
        sa.Column("correo_diario", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("ultimo_envio", sa.Date),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "gc_sincronizacion",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("fuente", sa.String(20), nullable=False, server_default="dof"),
        sa.Column("fecha", sa.Date, nullable=False, unique=True),
        sa.Column("notas", sa.Integer, nullable=False, server_default="0"),
        sa.Column("estado", sa.String(12), nullable=False, server_default="ok"),
        sa.Column("revisado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.execute("UPDATE cm_precios SET activo = false WHERE clave = 'modulo:psicometria'")


def downgrade() -> None:
    op.execute("UPDATE cm_precios SET activo = true WHERE clave = 'modulo:psicometria'")
    op.drop_table("gc_sincronizacion")
    op.drop_table("gc_preferencias")
    op.drop_index("uq_gc_publicacion_comun", table_name="gc_publicaciones")
    op.drop_table("gc_publicaciones")
