"""Nomira Empresas: tipo de cuenta (despacho | empresa), tope de trabajadores por plan y los tres planes de empresa.

Solo agrega columnas y filas. Los planes se crean únicamente si su clave no existe (nunca pisan ediciones del panel).
downgrade() quita las columnas y los planes de empresa que no se hayan usado en una asignación.

Revision ID: 0065
Revises: 0064
"""
import sqlalchemy as sa
from alembic import op

revision = "0065"
down_revision = "0064"
branch_labels = None
depends_on = None

PLANES = [
    ("empresa_basica", "Empresa Básica", 499, 10, 2, 5, 8, "Para negocios de hasta 10 trabajadores."),
    ("empresa", "Empresa", 990, 30, 3, 10, 9, "Para empresas de hasta 30 trabajadores."),
    ("empresa_plus", "Empresa Plus", 1990, 80, 5, 20, 10, "Para empresas de hasta 80 trabajadores."),
]


def upgrade() -> None:
    op.add_column("organizaciones", sa.Column("tipo", sa.String(10), nullable=False, server_default="despacho"))
    op.add_column("cm_paquetes", sa.Column("max_trabajadores", sa.Integer(), nullable=True))
    op.add_column("cm_asignaciones", sa.Column("max_trabajadores", sa.Integer(), nullable=True))
    con = op.get_bind()
    if not con.execute(sa.text("SELECT 1 FROM cm_paquetes LIMIT 1")).first():
        return  # base nueva: el catálogo completo (con estos planes) lo crea asegurar_catalogo()
    for clave, nombre, precio, trab, usuarios, gb, orden, desc in PLANES:
        if con.execute(sa.text("SELECT 1 FROM cm_paquetes WHERE clave=:c"), {"c": clave}).first():
            continue
        con.execute(sa.text(
            "INSERT INTO cm_paquetes (clave, nombre, descripcion, precio_mensual, modulos_incluidos, modulos_fijos, segmento, usuarios, "
            "almacenamiento_gb, ciclo, estado, orden, visible_publico, destacado, max_trabajadores, creado_en) "
            "VALUES (:c, :n, :d, :p, 3, CAST(:f AS JSON), 'empresa', :u, :g, 'mensual', 'activo', :o, true, :dest, :t, now())"),
            {"c": clave, "n": nombre, "d": desc, "p": precio, "f": '["rh", "contratos", "nomina"]', "u": usuarios, "g": gb, "o": orden,
             "dest": clave == "empresa", "t": trab})


def downgrade() -> None:
    con = op.get_bind()
    for clave, nombre, *_ in PLANES:
        usado = con.execute(sa.text("SELECT 1 FROM cm_asignaciones WHERE paquete=:n LIMIT 1"), {"n": nombre}).first()
        if not usado:
            con.execute(sa.text("DELETE FROM cm_paquetes WHERE clave=:c AND segmento='empresa'"), {"c": clave})
    op.drop_column("cm_asignaciones", "max_trabajadores")
    op.drop_column("cm_paquetes", "max_trabajadores")
    op.drop_column("organizaciones", "tipo")
