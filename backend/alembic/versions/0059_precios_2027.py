"""Ajuste de precios (dic 2026): suben los planes para independientes y despachos chicos y medianos; Premium igual.

Solo cambia precio_mensual de cada paquete si sigue con el precio anterior (si alguien lo editó a mano desde el panel,
no se pisa). Todo queda en cm_cambios_precio. Las cotizaciones enviadas y los precios de fundador ya asignados
(cm_asignaciones.precio_garantizado_hasta) no cambian.

Revision ID: 0059
Revises: 0058
"""
import sqlalchemy as sa
from alembic import op

revision = "0059"
down_revision = "0058"
branch_labels = None
depends_on = None

# clave: (antes, después)
CAMBIOS = {"independiente": ("249", "279"), "independiente_pensiones": ("349", "379"), "independiente_laboral": ("349", "379"),
           "independiente_completo": ("499", "549"), "despacho": ("990", "1090"), "medio": ("2190", "2390")}


def _mover(de: int, a: int) -> None:
    con = op.get_bind()
    for clave, precios in CAMBIOS.items():
        fila = con.execute(sa.text("SELECT id, precio_mensual FROM cm_paquetes WHERE clave=:c"), {"c": clave}).first()
        if not fila or f"{float(fila.precio_mensual):.2f}" != f"{float(precios[de]):.2f}":
            continue
        con.execute(sa.text("UPDATE cm_paquetes SET precio_mensual=:p WHERE id=:i"), {"p": precios[a], "i": fila.id})
        con.execute(sa.text("INSERT INTO cm_cambios_precio (entidad, entidad_id, campo, antes, despues, admin_id, creado_en) "
                            "VALUES ('paquete', :i, 'precio_mensual', :x, :y, NULL, now())"),
                    {"i": fila.id, "x": f"{float(precios[de]):.2f}", "y": f"{float(precios[a]):.2f}"})


def upgrade() -> None:
    _mover(0, 1)


def downgrade() -> None:
    _mover(1, 0)
