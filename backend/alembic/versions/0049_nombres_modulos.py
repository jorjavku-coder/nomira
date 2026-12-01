"""Nombres de módulos más claros en el catálogo de precios (solo si conservan el nombre anterior).

Revision ID: 0049
Revises: 0048
"""
from alembic import op

revision = "0049"
down_revision = "0048"
branch_labels = None
depends_on = None

CAMBIOS = [
    ("modulo:nomina", "Nómina y prestaciones", "Finiquitos, liquidaciones y nómina"),
    ("modulo:evidencia", "Nomira Evidencia", "Pruebas del juicio (Evidencia)"),
    ("modulo:afore", "Nomira AFORE", "AFORE y pensiones"),
    ("modulo:leads", "Nomira Leads", "Prospectos y consultas"),
    ("modulo:agenda", "Nomira Agenda Jurídica", "Asuntos, plazos y audiencias"),
    ("modulo:escrituracion", "Nomira Escrituración", "Escrituración para notarías"),
    ("modulo:rh", "Recursos humanos", "Recursos humanos y cumplimiento laboral"),
    ("modulo:connect", "Nomira Connect", "Portal del cliente (Connect)"),
    ("modulo:academia", "Nomira Academia", "Academia: capacitación del equipo"),
]


def upgrade() -> None:
    for clave, viejo, nuevo in CAMBIOS:
        op.execute(f"UPDATE cm_precios SET nombre = '{nuevo}' WHERE clave = '{clave}' AND nombre = '{viejo}'")


def downgrade() -> None:
    for clave, viejo, nuevo in CAMBIOS:
        op.execute(f"UPDATE cm_precios SET nombre = '{viejo}' WHERE clave = '{clave}' AND nombre = '{nuevo}'")
