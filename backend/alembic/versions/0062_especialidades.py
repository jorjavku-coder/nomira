"""Especialidades configurables desde el panel (pl_especialidades) y especialidad principal del despacho.

También unifica la clave «pensiones» (usada en el catálogo de módulos y en los planes) con la materia
«seguridad_social», para que haya una sola lista de especialidades. Solo agrega; reversible.

Revision ID: 0062
Revises: 0061
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0062"
down_revision = "0061"
branch_labels = None
depends_on = None


def _cambiar(de: str, a: str) -> None:
    con = op.get_bind()

    def nueva(lista):
        return [a if x == de else x for x in (lista or [])]

    for clave, datos in con.execute(sa.text("SELECT clave, datos FROM pl_modulos")).all():
        datos = datos if isinstance(datos, dict) else json.loads(datos or "{}")
        if de in (datos.get("especialidades") or []):
            datos["especialidades"] = nueva(datos["especialidades"])
            con.execute(sa.text("UPDATE pl_modulos SET datos = CAST(:d AS JSON) WHERE clave = :c"), {"d": json.dumps(datos), "c": clave})
    for pid, esp in con.execute(sa.text("SELECT id, especialidades FROM cm_paquetes WHERE especialidades IS NOT NULL")).all():
        esp = esp if isinstance(esp, list) else json.loads(esp or "[]")
        if de in esp:
            con.execute(sa.text("UPDATE cm_paquetes SET especialidades = CAST(:d AS JSON) WHERE id = :i"),
                        {"d": json.dumps(nueva(esp)), "i": pid})


def upgrade() -> None:
    op.create_table(
        "pl_especialidades",
        sa.Column("clave", sa.String(30), primary_key=True),
        sa.Column("habilitada", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("orden", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("datos", sa.JSON(), nullable=True),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actualizado_por", sa.String(254), nullable=True),
    )
    op.add_column("organizaciones", sa.Column("especialidad_principal", sa.String(30), nullable=True))
    _cambiar("pensiones", "seguridad_social")


def downgrade() -> None:
    _cambiar("seguridad_social", "pensiones")
    op.drop_column("organizaciones", "especialidad_principal")
    op.drop_table("pl_especialidades")
