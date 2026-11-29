"""Precios nuevos (28 nov 2026): 10 % abajo de la propuesta frente a la competencia (entrada $359, abajo de MiDespacho $399).

Actualiza solo los paquetes y módulos cuyo nombre o clave coinciden y deja constancia en el historial de precios.
Las cotizaciones ya enviadas conservan sus precios.

Revision ID: 0047
Revises: 0046
"""
import sqlalchemy as sa
from alembic import op

revision = "0047"
down_revision = "0046"
branch_labels = None
depends_on = None

PAQUETES = {"individual": "359", "básico": "1349", "basico": "1349", "medio": "2699", "premium": "4499"}
MODULOS = {"agenda": "439", "connect": "439", "nomina": "529", "evidencia": "529", "afore": "709", "escrituracion": "889",
           "leads": "349", "rh": "349", "academia": "349", "psicometria": "259"}


def _historial(con, entidad, eid, antes, despues):
    if str(antes) != str(despues):
        con.execute(sa.text("INSERT INTO cm_cambios_precio (entidad, entidad_id, campo, antes, despues, admin_id, creado_en) "
                            "VALUES (:e, :i, 'precio_mensual', :a, :d, NULL, now())"),
                    {"e": entidad, "i": eid, "a": f"{float(antes):.2f}", "d": f"{float(despues):.2f}"})


def upgrade() -> None:
    con = op.get_bind()
    for pid, nombre, precio in con.execute(sa.text("SELECT id, nombre, precio_mensual FROM cm_paquetes")).all():
        nuevo = PAQUETES.get((nombre or "").strip().lower())
        if nuevo:
            _historial(con, "paquete", pid, precio, nuevo)
            con.execute(sa.text("UPDATE cm_paquetes SET precio_mensual = :p WHERE id = :i"), {"p": nuevo, "i": pid})
    for pid, clave, precio in con.execute(sa.text("SELECT id, clave, precio_mensual FROM cm_precios")).all():
        nuevo = MODULOS.get((clave or "").removeprefix("modulo:")) if (clave or "").startswith("modulo:") else None
        if nuevo:
            _historial(con, "precio", pid, precio, nuevo)
            con.execute(sa.text("UPDATE cm_precios SET precio_mensual = :p WHERE id = :i"), {"p": nuevo, "i": pid})


def downgrade() -> None:
    pass  # los precios anteriores quedan en cm_cambios_precio
