"""Materias jurídicas: la capa que ordena Nomira por área de práctica (reestructura, etapa 1).

Cuatro niveles:
  1. Core: lo que todo despacho usa (clientes, asuntos, documentos, plazos, cobranza, portal, IA, permisos).
  2. Materias: este catálogo. El despacho elige las que practica (`organizacion_materias`). NO se cobran ni abren
     rutas: solo ordenan el menú, el inicio y los catálogos. Lo que se cobra sigue siendo el plan y las especialidades.
  3. Módulos: `modulos.MODULOS`. Relación muchos a muchos con las materias (`modulos` de cada materia): un módulo sirve
     a varias materias con un solo código y un solo registro por caso.
  4. Procedimientos: tipos de asunto con etapas; cada etapa puede apuntar a un plazo del catálogo legal de la Agenda.
     Son MODELOS DE REFERENCIA de leyes federales o nacionales; los códigos locales (civil, familiar) varían por estado.

Las claves de materia son las mismas que ya guarda `ag_asuntos.materia` (más «notarial»), así no se migra ningún dato.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from . import modulos
from .agenda import catalogo as plazos_legales

REVISADO = "2026-12-14"

# clave → nombre, descripción corta y especialidades (módulos con costo) que la sirven. «destacada» = principal.
# Enfoque (dic 2026): 5 materias PRINCIPALES, las de más asuntos en México (INEGI, CNIJE 2025 y ERLAJUL 2025):
# familiar 41%, civil 29% y mercantil 19% de lo que ingresa a los juzgados estatales; laboral, 481 mil conciliaciones;
# amparo, transversal a todas. Las demás siguen disponibles («Más materias»): no se borra ni se renombra ninguna.
PRINCIPALES = ("laboral", "familiar", "civil", "mercantil", "amparo")

MATERIAS: dict[str, dict] = {
    "laboral": {"nombre": "Laboral",
                "descripcion": "Despidos, finiquitos y liquidaciones, conciliación, juicio laboral y pensiones del IMSS.",
                "modulos": ["nomina", "evidencia", "contratos", "afore", "rh"]},
    "familiar": {"nombre": "Familiar",
                 "descripcion": "Divorcios, pensión alimenticia, guarda y custodia, convivencias y sucesiones.",
                 "modulos": ["evidencia", "contratos"]},
    "civil": {"nombre": "Civil",
              "descripcion": "Arrendamiento, cobro, responsabilidad civil, propiedad y contratos entre particulares.",
              "modulos": ["evidencia", "contratos"]},
    "mercantil": {"nombre": "Mercantil",
                  "descripcion": "Pagarés y juicios ejecutivos, juicios ordinarios mercantiles y contratos comerciales.",
                  "modulos": ["evidencia", "contratos"]},
    "amparo": {"nombre": "Amparo",
               "descripcion": "Amparo indirecto y directo, suspensión y recursos, en cualquier materia.",
               "modulos": ["evidencia"]},
    "seguridad_social": {"nombre": "Seguridad social",
                         "descripcion": "Pensiones del IMSS, ISSSTE e ISSEMYM, retiros de AFORE y revisión de recibos.",
                         "modulos": ["afore", "nomina"]},
    "penal": {"nombre": "Penal",
              "descripcion": "Sistema acusatorio: audiencias, términos constitucionales y apelaciones.",
              "modulos": ["evidencia"]},
    "administrativo": {"nombre": "Administrativo",
                       "descripcion": "Juicio de nulidad ante el TFJA y procedimientos ante autoridades.",
                       "modulos": ["evidencia"]},
    "fiscal": {"nombre": "Fiscal",
               "descripcion": "Recurso de revocación, juicio de nulidad fiscal y defensa ante el SAT.",
               "modulos": ["evidencia"]},
    "notarial": {"nombre": "Notarial",
                 "descripcion": "Escrituración: compraventas, testamentos, poderes y actos ante notario.",
                 "modulos": ["escrituracion", "contratos"]},
    "corporativo": {"nombre": "Corporativo y societario",
                    "descripcion": "Constitución de sociedades, asambleas, contratos y cumplimiento.",
                    "modulos": ["contratos"]},
    "agrario": {"nombre": "Agrario",
                "descripcion": "Juicios agrarios, ejidos y comunidades.", "modulos": ["evidencia"]},
    "propiedad_intelectual": {"nombre": "Propiedad intelectual",
                              "descripcion": "Marcas, derechos de autor y licencias.", "modulos": ["contratos"]},
    "electoral": {"nombre": "Electoral",
                  "descripcion": "Juicios y recursos en materia electoral.", "modulos": ["evidencia"]},
    "migratorio": {"nombre": "Migratorio",
                   "descripcion": "Trámites y procedimientos migratorios.", "modulos": []},
    "competencia": {"nombre": "Competencia económica y regulatorio",
                    "descripcion": "Procedimientos regulatorios y de competencia económica.", "modulos": ["evidencia", "contratos"]},
    "otra": {"nombre": "Otra", "descripcion": "Asuntos que no encajan en las anteriores.", "modulos": []},
}
for _k, _v in MATERIAS.items():
    _v["destacada"] = _k in PRINCIPALES

# Módulos del núcleo que toda materia usa (no se repiten en cada materia).
CORE = ["agenda", "leads", "connect", "academia"]

# Procedimientos de referencia (nivel 4). `plazo` = clave del catálogo legal de la Agenda (calcula fechas).
PROCEDIMIENTOS: list[dict] = [
    {"clave": "conciliacion_prejudicial", "materia": "laboral", "nombre": "Conciliación prejudicial laboral",
     "fundamento": "Arts. 684-A a 684-E de la Ley Federal del Trabajo",
     "etapas": [{"nombre": "Solicitud ante el Centro de Conciliación"}, {"nombre": "Audiencia de conciliación"},
                {"nombre": "Convenio o constancia de no conciliación"}]},
    {"clave": "juicio_ordinario_laboral", "materia": "laboral", "nombre": "Juicio ordinario laboral",
     "fundamento": "Arts. 870 a 873-K de la Ley Federal del Trabajo",
     "etapas": [{"nombre": "Demanda"}, {"nombre": "Admisión y emplazamiento"},
                {"nombre": "Contestación", "plazo": "lft_contestacion"}, {"nombre": "Réplica", "plazo": "lft_replica"},
                {"nombre": "Contrarréplica", "plazo": "lft_contrarreplica"}, {"nombre": "Audiencia preliminar"},
                {"nombre": "Audiencia de juicio"}, {"nombre": "Sentencia"},
                {"nombre": "Amparo directo", "plazo": "lft_amparo_directo"}]},
    {"clave": "tramite_pension", "materia": "seguridad_social", "nombre": "Trámite de pensión o retiro",
     "fundamento": "Depende del régimen (Ley del Seguro Social 1973 o 1997, Ley del ISSSTE, Ley del ISSEMYM)",
     "etapas": [{"nombre": "Diagnóstico del régimen y semanas"}, {"nombre": "Integración de documentos"},
                {"nombre": "Solicitud ante la institución"}, {"nombre": "Seguimiento y resolución"}]},
    {"clave": "juicio_ejecutivo_mercantil", "materia": "mercantil", "nombre": "Juicio ejecutivo mercantil",
     "fundamento": "Arts. 1391 a 1414 del Código de Comercio",
     "etapas": [{"nombre": "Demanda con título ejecutivo"}, {"nombre": "Requerimiento de pago, embargo y emplazamiento"},
                {"nombre": "Pago u oposición", "plazo": "ccom_ejecutivo"}, {"nombre": "Pruebas y alegatos"},
                {"nombre": "Sentencia"}, {"nombre": "Apelación", "plazo": "ccom_apelacion_sentencia"}]},
    {"clave": "juicio_ordinario_mercantil", "materia": "mercantil", "nombre": "Juicio ordinario mercantil",
     "fundamento": "Arts. 1377 a 1390 del Código de Comercio",
     "etapas": [{"nombre": "Demanda"}, {"nombre": "Emplazamiento"}, {"nombre": "Contestación", "plazo": "ccom_ordinario"},
                {"nombre": "Pruebas"}, {"nombre": "Alegatos"}, {"nombre": "Sentencia"},
                {"nombre": "Apelación", "plazo": "ccom_apelacion_sentencia"}]},
    {"clave": "juicio_federal_civil", "materia": "civil", "nombre": "Juicio ordinario civil federal",
     "fundamento": "Código Federal de Procedimientos Civiles (los juicios locales siguen el código de cada estado)",
     "etapas": [{"nombre": "Demanda"}, {"nombre": "Emplazamiento"}, {"nombre": "Contestación", "plazo": "cfpc_contestacion"},
                {"nombre": "Pruebas"}, {"nombre": "Alegatos"}, {"nombre": "Sentencia"},
                {"nombre": "Apelación", "plazo": "cfpc_apelacion_sentencia"}]},
    {"clave": "proceso_penal_acusatorio", "materia": "penal", "nombre": "Proceso penal acusatorio",
     "fundamento": "Art. 211 y siguientes del Código Nacional de Procedimientos Penales",
     "etapas": [{"nombre": "Detención y puesta a disposición", "plazo": "cnpp_retencion"},
                {"nombre": "Audiencia inicial y vinculación a proceso", "plazo": "cnpp_vinculacion"},
                {"nombre": "Investigación complementaria"}, {"nombre": "Etapa intermedia"}, {"nombre": "Juicio oral"},
                {"nombre": "Apelación", "plazo": "cnpp_apelacion_enjuiciamiento"}]},
    {"clave": "amparo_indirecto", "materia": "amparo", "nombre": "Amparo indirecto",
     "fundamento": "Arts. 107 a 124 de la Ley de Amparo",
     "etapas": [{"nombre": "Demanda", "plazo": "amparo_demanda"}, {"nombre": "Admisión y suspensión"},
                {"nombre": "Informe justificado"}, {"nombre": "Audiencia constitucional"}, {"nombre": "Sentencia"},
                {"nombre": "Recurso de revisión", "plazo": "amparo_revision"}]},
    {"clave": "juicio_nulidad", "materia": "administrativo", "nombre": "Juicio contencioso administrativo (TFJA)",
     "fundamento": "Ley Federal de Procedimiento Contencioso Administrativo",
     "etapas": [{"nombre": "Demanda", "plazo": "lfpca_demanda"}, {"nombre": "Contestación", "plazo": "lfpca_contestacion"},
                {"nombre": "Ampliación de demanda"}, {"nombre": "Alegatos"}, {"nombre": "Sentencia"}]},
    {"clave": "defensa_fiscal", "materia": "fiscal", "nombre": "Defensa fiscal",
     "fundamento": "Código Fiscal de la Federación y Ley Federal de Procedimiento Contencioso Administrativo",
     "etapas": [{"nombre": "Recurso de revocación", "plazo": "cff_revocacion"},
                {"nombre": "Juicio de nulidad", "plazo": "fiscal_nulidad"}, {"nombre": "Sentencia"}]},
    {"clave": "escrituracion", "materia": "notarial", "nombre": "Escrituración de un acto",
     "fundamento": "Ley del Notariado de cada entidad; requisitos por acto en el módulo de Escrituración",
     "etapas": [{"nombre": "Recepción de documentos"}, {"nombre": "Revisión y avalúo"}, {"nombre": "Proyecto de escritura"},
                {"nombre": "Firma"}, {"nombre": "Inscripción en el Registro Público"}]},
]
POR_CLAVE = {p["clave"]: p for p in PROCEDIMIENTOS}

# Qué materias sugerir a un despacho por lo que ya usa.
_POR_MODULO = {"nomina": "laboral", "afore": "seguridad_social", "escrituracion": "notarial", "rh": "laboral"}


def _etapa(e: dict) -> dict:
    p = plazos_legales.POR_CLAVE.get(e.get("plazo") or "")
    plazo = {"clave": p["clave"], "nombre": p["nombre"], "dias": p["dias"], "tipo_dias": p["tipo_dias"],
             "fundamento": p["fundamento"]} if p else None
    return {"nombre": e["nombre"], "plazo": plazo}


def procedimientos(materia: str) -> list[dict]:
    return [{"clave": p["clave"], "nombre": p["nombre"], "fundamento": p["fundamento"],
             "etapas": [_etapa(e) for e in p["etapas"]]} for p in PROCEDIMIENTOS if p["materia"] == materia]


def plazos(materia: str) -> list[dict]:
    return [{"clave": p["clave"], "nombre": p["nombre"], "dias": p["dias"], "tipo_dias": p["tipo_dias"],
             "fundamento": p["fundamento"]} for p in plazos_legales.PLAZOS if p["materia"] == materia]


def resumen(clave: str, activos: list[str] | None = None) -> dict:
    """Ficha pública de una materia. Con `activos` (módulos del despacho) marca cuáles tiene encendidos."""
    v = MATERIAS[clave]
    mods = [{"clave": k, "nombre": modulos.MODULOS[k]["nombre"], "descripcion": modulos.MODULOS[k]["descripcion"],
             **({"activo": k in activos} if activos is not None else {})}
            for k in v["modulos"] if k in modulos.MODULOS and modulos.MODULOS[k].get("en_venta", True)]
    return {"clave": clave, "nombre": v["nombre"], "descripcion": v["descripcion"], "destacada": v["destacada"],
            "modulos": mods, "procedimientos": procedimientos(clave), "plazos": plazos(clave)}


def catalogo() -> list[dict]:
    return [{"clave": k, "nombre": v["nombre"], "descripcion": v["descripcion"], "destacada": v["destacada"],
             "modulos": [x for x in v["modulos"] if x in modulos.MODULOS],
             "procedimientos": sum(p["materia"] == k for p in PROCEDIMIENTOS),
             "plazos": sum(p["materia"] == k for p in plazos_legales.PLAZOS)} for k, v in MATERIAS.items()]


def sugeridas(db: Session, organizacion_id: int) -> list[str]:
    """Por lo que el despacho ya usa: materias de sus asuntos y especialidades activas."""
    usadas = [r for (r,) in db.execute(select(m.AgAsunto.materia).where(m.AgAsunto.organizacion_id == organizacion_id)
                                         .group_by(m.AgAsunto.materia).order_by(func.count().desc())) if r in MATERIAS]
    activos = modulos.activos(db, organizacion_id)
    for mod, mat in _POR_MODULO.items():
        if mod in activos and mat not in usadas:
            usadas.append(mat)
    return [x for x in usadas if x != "otra"]


def elegidas(db: Session, organizacion_id: int) -> tuple[list[str], bool]:
    """(materias del despacho en su orden, si son sugeridas porque aún no elige)."""
    filas = db.scalars(select(m.OrganizacionMateria).where(m.OrganizacionMateria.organizacion_id == organizacion_id,
                                                           m.OrganizacionMateria.activa.is_(True))
                       .order_by(m.OrganizacionMateria.orden, m.OrganizacionMateria.id)).all()
    if filas:
        return [f.materia for f in filas if f.materia in MATERIAS], False
    hay_filas = db.scalar(select(func.count()).select_from(m.OrganizacionMateria)
                          .where(m.OrganizacionMateria.organizacion_id == organizacion_id))
    return ([], False) if hay_filas else (sugeridas(db, organizacion_id), True)


def guardar(db: Session, organizacion_id: int, claves: list[str]) -> list[str]:
    """Guarda la elección (orden incluido). Las quitadas quedan inactivas, no se borran."""
    claves = [c for c in dict.fromkeys(claves) if c in MATERIAS]
    existentes = {f.materia: f for f in db.scalars(select(m.OrganizacionMateria)
                                                   .where(m.OrganizacionMateria.organizacion_id == organizacion_id))}
    for f in existentes.values():
        f.activa = False
    for i, c in enumerate(claves):
        f = existentes.get(c)
        if f:
            f.activa, f.orden = True, i
        else:
            db.add(m.OrganizacionMateria(organizacion_id=organizacion_id, materia=c, activa=True, orden=i))
    db.flush()
    return claves
