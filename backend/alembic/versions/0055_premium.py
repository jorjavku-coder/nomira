"""Plan Premium: todas las especialidades (también Escrituración), 40 usuarios y 100 GB por $5,000.

Antes traía 5 especialidades, 20 usuarios y 50 GB: armar Despacho con extras salía más barato.
Solo cambia la fila «premium» de cm_paquetes y lo deja en cm_cambios_precio. El precio no cambia.
Las cotizaciones ya enviadas conservan su versión congelada. downgrade() regresa los valores anteriores.

Revision ID: 0055
Revises: 0054
"""
import sqlalchemy as sa
from alembic import op

revision = "0055"
down_revision = "0054"
branch_labels = None
depends_on = None

NUEVO = {"modulos_incluidos": 6, "usuarios": 40, "almacenamiento_gb": 100}
ANTES = {"modulos_incluidos": 5, "usuarios": 20, "almacenamiento_gb": 50}


def _poner(valores: dict, previos: dict) -> None:
    con = op.get_bind()
    fila = con.execute(sa.text("SELECT id, modulos_incluidos, usuarios, almacenamiento_gb FROM cm_paquetes WHERE clave='premium'")).first()
    if not fila:
        return
    for campo, v in valores.items():
        actual = getattr(fila, campo)
        if actual != previos[campo]:
            continue  # alguien lo editó a mano desde el panel: no se pisa
        con.execute(sa.text(f"UPDATE cm_paquetes SET {campo}=:v WHERE id=:i"), {"v": v, "i": fila.id})
        con.execute(sa.text("INSERT INTO cm_cambios_precio (entidad, entidad_id, campo, antes, despues, admin_id, creado_en) "
                            "VALUES ('paquete', :i, :c, :a, :d, NULL, now())"), {"i": fila.id, "c": campo, "a": str(actual), "d": str(v)})


def upgrade() -> None:
    _poner(NUEVO, ANTES)


def downgrade() -> None:
    _poner(ANTES, NUEVO)
