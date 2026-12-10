"""Precios de lanzamiento (dic 2026): planes Independiente, núcleo incluido y especialidades con costo.

- cm_paquetes: + modulos_fijos (especialidades que trae el plan) y segmento (independiente | despacho).
- cm_asignaciones: + precio_garantizado_hasta (precio de fundador).
- «Individual» pasa a «Independiente» y «Básico» a «Despacho»: se renombran y cambian de precio, no se borran, para no
  romper cotizaciones ni asignaciones que apuntan a ellos. Se crean los paquetes que falten.
- Los módulos del núcleo (agenda, leads, connect, academia) dejan de tener precio (quedan inactivos en cm_precios).
- Todo cambio queda en cm_cambios_precio. Las cotizaciones ya enviadas conservan su versión congelada.
Si el catálogo está vacío no se toca: lo crea asegurar_catalogo() con los valores nuevos.

Revision ID: 0053
Revises: 0052
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0053"
down_revision = "0052"
branch_labels = None
depends_on = None

# clave, nombre, precio, especialidades incluidas, usuarios, GB, orden, segmento, fijas, otros nombres o claves con que puede existir
PAQUETES = [
    ("independiente", "Independiente", "249", 1, 1, 5, 1, "independiente", None, ("individual",)),
    ("independiente_pensiones", "Independiente Pensiones", "349", 2, 1, 5, 2, "independiente", ["afore", "nomina"], ()),
    ("independiente_laboral", "Independiente Laboral", "349", 2, 1, 5, 3, "independiente", ["nomina", "evidencia"], ()),
    ("independiente_completo", "Independiente Completo", "499", 5, 1, 10, 4, "independiente",
     ["nomina", "afore", "evidencia", "contratos", "rh"], ()),
    ("despacho", "Despacho", "990", 2, 5, 15, 5, "despacho", None, ("basico", "básico")),
    ("medio", "Medio", "2190", 3, 12, 30, 6, "despacho", None, ()),
    ("premium", "Premium", "3690", 5, 20, 50, 7, "despacho", None, ()),
]
PRECIOS = {"modulo:nomina": "199", "modulo:afore": "199", "modulo:evidencia": "199", "modulo:contratos": "149",
           "modulo:rh": "249", "modulo:escrituracion": "490", "usuario": "99"}
NUEVOS_PRECIOS = {"especialidad_despacho": ("Especialidad adicional en planes de despacho (excepto escrituración)", "299"),
                  "modulo:contratos": ("Contratos y firma electrónica", "149")}
NUCLEO = ("modulo:agenda", "modulo:leads", "modulo:connect", "modulo:academia")


def _hist(con, entidad, eid, campo, antes, despues):
    if str(antes) != str(despues):
        con.execute(sa.text("INSERT INTO cm_cambios_precio (entidad, entidad_id, campo, antes, despues, admin_id, creado_en) "
                            "VALUES (:e, :i, :c, :a, :d, NULL, now())"),
                    {"e": entidad, "i": eid, "c": campo, "a": None if antes is None else str(antes)[:200], "d": str(despues)[:200]})


def _dinero(v):
    return f"{float(v):.2f}"


def upgrade() -> None:
    op.add_column("cm_paquetes", sa.Column("modulos_fijos", sa.JSON))
    op.add_column("cm_paquetes", sa.Column("segmento", sa.String(15), nullable=False, server_default="despacho"))
    op.add_column("cm_asignaciones", sa.Column("precio_garantizado_hasta", sa.Date))
    con = op.get_bind()

    filas = con.execute(sa.text("SELECT id, clave, nombre, precio_mensual FROM cm_paquetes")).all()
    if filas:
        usados = set()
        for clave, nombre, precio, incl, usuarios, gb, orden, segmento, fijas, otros in PAQUETES:
            buscados = {clave, *otros}
            fila = next((f for f in filas if f.id not in usados and (f.clave in buscados or (f.nombre or "").strip().lower() in buscados
                                                                     or (f.nombre or "").strip().lower() == nombre.lower())), None)
            datos = {"n": nombre, "p": precio, "m": incl, "u": usuarios, "g": gb, "o": orden, "s": segmento,
                     "f": json.dumps(fijas) if fijas else None}
            if fila:
                usados.add(fila.id)
                _hist(con, "paquete", fila.id, "precio_mensual", _dinero(fila.precio_mensual), _dinero(precio))
                _hist(con, "paquete", fila.id, "nombre", fila.nombre, nombre)
                con.execute(sa.text("UPDATE cm_paquetes SET nombre=:n, precio_mensual=:p, modulos_incluidos=:m, usuarios=:u, "
                                    "almacenamiento_gb=:g, orden=:o, segmento=:s, modulos_fijos=CAST(:f AS JSON) WHERE id=:i"),
                            datos | {"i": fila.id})
                libre = not con.execute(sa.text("SELECT 1 FROM cm_paquetes WHERE clave=:c AND id<>:i"), {"c": clave, "i": fila.id}).first()
                if fila.clave != clave and libre:
                    con.execute(sa.text("UPDATE cm_paquetes SET clave=:c WHERE id=:i"), {"c": clave, "i": fila.id})
            else:
                nuevo = con.execute(sa.text(
                    "INSERT INTO cm_paquetes (clave, nombre, precio_mensual, modulos_incluidos, usuarios, almacenamiento_gb, ciclo, "
                    "estado, orden, segmento, modulos_fijos, creado_en) VALUES (:c, :n, :p, :m, :u, :g, 'mensual', 'activo', :o, :s, "
                    "CAST(:f AS JSON), now()) RETURNING id"), datos | {"c": clave}).scalar()
                _hist(con, "paquete", nuevo, "precio_mensual", None, _dinero(precio))

    precios = {f.clave: f for f in con.execute(sa.text("SELECT id, clave, precio_mensual, activo FROM cm_precios")).all()}
    if precios:
        for clave, nuevo in PRECIOS.items():
            f = precios.get(clave)
            if f:
                _hist(con, "precio", f.id, "precio_mensual", _dinero(f.precio_mensual), _dinero(nuevo))
                con.execute(sa.text("UPDATE cm_precios SET precio_mensual=:p WHERE id=:i"), {"p": nuevo, "i": f.id})
        for clave, (nombre, precio) in NUEVOS_PRECIOS.items():
            if clave not in precios:
                i = con.execute(sa.text("INSERT INTO cm_precios (clave, nombre, precio_mensual, activo) VALUES (:c, :n, :p, true) RETURNING id"),
                                {"c": clave, "n": nombre, "p": precio}).scalar()
                _hist(con, "precio", i, "precio_mensual", None, _dinero(precio))
        for clave in NUCLEO:  # el núcleo va incluido en todos los planes: ya no se vende como adicional
            f = precios.get(clave)
            if f and f.activo:
                _hist(con, "precio", f.id, "activo", "True", "False")
                con.execute(sa.text("UPDATE cm_precios SET activo=false WHERE id=:i"), {"i": f.id})


def downgrade() -> None:
    op.drop_column("cm_asignaciones", "precio_garantizado_hasta")
    op.drop_column("cm_paquetes", "segmento")
    op.drop_column("cm_paquetes", "modulos_fijos")
