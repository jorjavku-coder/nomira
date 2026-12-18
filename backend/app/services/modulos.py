"""Módulos de Nomira por organización.

- «contratado»: lo decide quien opera la plataforma (panel de Soporte Nomira).
- «activo»: lo decide el administrador del despacho, solo entre los módulos contratados.
Sin registro en la tabla, se aplica el valor por defecto: así las cuentas que ya existían siguen
con Nómina y Prestaciones como hasta ahora. Desactivar un módulo oculta y protege sus rutas, pero
no borra ningún dato.
"""
from __future__ import annotations

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db

MODULOS = {
    "nomina": {"nombre": "Finiquitos, liquidaciones y nómina", "descripcion": "Revisión de recibos de nómina y pensión del ISSEMyM quincena por quincena, con su catálogo de claves y comparación contra el dictamen; finiquitos y liquidaciones LFT con ISR, neto y comparativo de escenarios. Cada concepto con su operación y su artículo: deja el Excel en cada caso laboral.",
               "por_defecto": True},
    "evidencia": {"nombre": "Pruebas del juicio (Evidencia)", "descripcion": "Prepare la prueba del juicio: documentos, hechos con su página, cronología y matriz de evidencia. Sepa qué hecho no tiene prueba antes de la audiencia.",
                  "por_defecto": False},
    "afore": {"nombre": "AFORE y pensiones", "descripcion": "Casos de pensión del IMSS, ISSSTE e ISSEMyM y retiros de AFORE y SAR con checklist, folios y seguimientos; el cliente sube sus papeles por su portal. Más casos al mes con el mismo equipo.",
              "por_defecto": False},
    "leads": {"nombre": "Prospectos y consultas", "descripcion": "Cada consulta que llega, con seguimiento y próximos pasos. Sepa qué publicidad sí le trae clientes y no deje a nadie sin respuesta.",
              "por_defecto": False, "nucleo": True},
    "agenda": {"nombre": "Asuntos, plazos y audiencias", "descripcion": "Plazos y audiencias con responsables, catálogo de plazos legales por materia (amparo, laboral, penal en horas, mercantil, fiscal y agrario), días hábiles por tribunal, avisos escalonados vigilancia de estrados (TRIJAEM en automático; juzgados de los estados por correo de avisos o «Enviar a Nomira»; PJF asistido) y calendario del PJEdomex. Que no se pase ningún término.",
               "por_defecto": False, "nucleo": True},
    "escrituracion": {"nombre": "Escrituración para notarías", "descripcion": "Para notarías: 16 actos con etapas y requisitos con vigencia, antilavado (LFPIORPI) con plazo de aviso, semáforo «listo para firmar» y avance visible para el cliente.",
                      "por_defecto": False},
    "contratos": {"nombre": "Contratos y firma electrónica", "descripcion": "Redacte contratos de honorarios, iguala, cuota litis o confidencialidad desde plantillas, fírmelos y mándelos a su cliente para que firme desde el celular. PDF final con constancia de firma.",
                  "por_defecto": False},
    # Retirado de la venta (nov 2026): no es trabajo jurídico. Quien ya lo tiene contratado lo conserva.
    "psicometria": {"nombre": "Pruebas psicométricas", "descripcion": "Para la bolsa de trabajo: personalidad, razonamiento, atención, conocimientos jurídicos y exámenes propios, con calificación automática.",
                    "por_defecto": False, "en_venta": False},
    "rh": {"nombre": "Recursos humanos y cumplimiento laboral", "descripcion": "Cumplimiento laboral del despacho y de sus empresas cliente: expedientes, vacaciones, faltas, avisos con acuse y portal del empleado. Convierta la asesoría laboral en un servicio mensual.",
           "por_defecto": False},
    "connect": {"nombre": "Portal del cliente (Connect)", "descripcion": "Su cliente ve en qué etapa va su asunto desde el celular y le escribe por un solo canal: menos llamadas de «¿cómo va lo mío?» y más confianza.",
                "por_defecto": False, "nucleo": True},
    "academia": {"nombre": "Academia: capacitación del equipo", "descripcion": "Capacite a pasantes y abogados con cursos breves, cuestionarios y constancias; sepa quién ya terminó.",
                 "por_defecto": False, "nucleo": True},
}


# Núcleo: incluido en todos los planes, sin costo y siempre contratado (el despacho aún puede desactivarlo).
NUCLEO = [k for k, v in MODULOS.items() if v.get("nucleo")]
# Especialidades: se cobran (incluidas en el plan o como adicionales).
ESPECIALIDADES = [k for k, v in MODULOS.items() if not v.get("nucleo") and v.get("en_venta", True)]


def en_venta(db: Session | None = None) -> dict[str, dict]:
    """Módulos que se ofrecen a despachos nuevos (prueba gratis, sitio, chat). Con `db`, manda el Administrador de
    módulos: solo los «activos» y marcados como disponibles para contratar."""
    if db is None:
        return {k: v for k, v in MODULOS.items() if v.get("en_venta", True)}
    from . import catalogo
    cfg = catalogo.config(db)
    return {k: {**v, "nombre": cfg[k]["nombre"], "descripcion": cfg[k]["descripcion"] or v["descripcion"]}
            for k, v in MODULOS.items() if cfg[k]["estado"] == "activo" and cfg[k]["disponible_contratacion"]}


def en_prueba(db: Session, organizacion_id: int) -> list[str]:
    """Especialidades que el despacho eligió al registrarse, mientras su prueba gratis está vigente. No se guardan
    como contratadas: al terminar la prueba dejan de estar disponibles solas (un plan pagado no las «regala»)."""
    org = db.get(m.Organizacion, organizacion_id)
    if not org or org.origen != "registro" or not org.modulos_prueba:
        return []
    from . import suscripciones as sus
    hoy = sus.hoy()
    vigente = db.scalar(select(m.PeriodoSuscripcion.id).where(
        m.PeriodoSuscripcion.organizacion_id == organizacion_id, m.PeriodoSuscripcion.plan == "prueba",
        m.PeriodoSuscripcion.inicio <= hoy, m.PeriodoSuscripcion.fin >= hoy).limit(1))
    return [x for x in org.modulos_prueba if x in MODULOS] if vigente else []


def estado(db: Session, organizacion_id: int) -> dict[str, dict]:
    filas = {f.modulo: f for f in db.scalars(select(m.OrganizacionModulo)
                                             .where(m.OrganizacionModulo.organizacion_id == organizacion_id))}
    prueba = set(en_prueba(db, organizacion_id))
    from . import catalogo
    estados = {f.clave: f.estado for f in db.scalars(select(m.PlModulo))}
    hoy = catalogo.hoy()
    res = {}
    for clave, info in MODULOS.items():
        f = filas.get(clave)
        nucleo = bool(info.get("nucleo"))
        contratado = True if nucleo else (f.contratado if f else info["por_defecto"])
        activo = (f.activo if f else (nucleo or info["por_defecto"])) and contratado
        est = estados.get(clave, "activo")
        if clave in prueba and not contratado and est == "activo":  # prueba gratis: disponible mientras dure
            contratado = activo = True
        # Administrador de módulos: el estado general y el acceso del despacho pueden apagarlo (sin borrar nada)
        bloqueo = None
        if est == "deshabilitado":
            bloqueo = "deshabilitado"
        elif est == "beta" and not (f and f.beta):
            bloqueo = "beta"
        elif f and f.vence and f.vence < hoy:
            bloqueo = "vencido"
        if bloqueo:
            activo = False
        res[clave] = {"clave": clave, "nombre": info["nombre"], "descripcion": info["descripcion"],
                      "contratado": contratado, "activo": activo, "nucleo": nucleo, "estado_modulo": est,
                      "beta": bool(f and f.beta), "vence": f.vence.isoformat() if f and f.vence else None, "bloqueo": bloqueo}
    return res


def activos(db: Session, organizacion_id: int) -> list[str]:
    return [k for k, v in estado(db, organizacion_id).items() if v["activo"]]


def fijar(db: Session, organizacion_id: int, modulo: str, *, contratado: bool | None = None,
          activo: bool | None = None) -> dict:
    """Cambia un módulo. No hace commit. Valida que la organización conserve al menos uno activo."""
    if modulo not in MODULOS:
        raise HTTPException(422, "Módulo desconocido.")
    actual = estado(db, organizacion_id)
    f = db.scalar(select(m.OrganizacionModulo).where(m.OrganizacionModulo.organizacion_id == organizacion_id,
                                                     m.OrganizacionModulo.modulo == modulo))
    if f is None:
        f = m.OrganizacionModulo(organizacion_id=organizacion_id, modulo=modulo,
                                 contratado=actual[modulo]["contratado"], activo=actual[modulo]["activo"])
        db.add(f)
    if contratado is not None and MODULOS[modulo].get("nucleo"):
        contratado = True  # el núcleo va en todos los planes: no se «descontrata»
    if contratado is not None:
        f.contratado = contratado
        if not contratado:
            f.activo = False
        elif activo is None and not actual[modulo]["contratado"]:
            f.activo = True  # al contratarlo queda disponible de inmediato
    if activo is not None:
        if activo and contratado is None and actual[modulo]["bloqueo"]:
            raise HTTPException(409, "Ese módulo no está disponible por ahora. Contacte a soporte de Nomira.")
        if activo and not f.contratado:
            raise HTTPException(409, "Ese módulo no está contratado para su organización. Contacte a soporte de Nomira.")
        f.activo = activo
    db.flush()
    nuevo = estado(db, organizacion_id)
    if not any(v["activo"] for v in nuevo.values()) and any(v["activo"] for v in actual.values()):
        raise HTTPException(409, "La organización debe conservar al menos un módulo activo.")
    return nuevo


def requiere_modulo(modulo: str):
    """Dependencia de FastAPI: rechaza la petición si el módulo no está activo para la organización."""
    from ..deps import usuario_actual

    def dep(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)) -> m.Usuario:
        if not estado(db, u.organizacion_id)[modulo]["activo"]:  # incluye el estado del Administrador de módulos
            raise HTTPException(403, f"El módulo «{MODULOS[modulo]['nombre']}» no está activo para su organización.")
        return u
    return dep
