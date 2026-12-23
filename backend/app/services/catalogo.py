"""Catálogo central de módulos de Nomira (Administrador de módulos del panel).

Cada funcionalidad de Nomira tiene una clave permanente. Lo que está en este archivo son solo los valores
iniciales; lo que el superadministrador cambia se guarda en la tabla `pl_modulos` y gana siempre. Así se puede
cambiar el estado o la visibilidad de un módulo sin tocar código ni desplegar.

Tipos:
- «contratable»: se contrata por despacho (services/modulos.py y la tabla organizacion_modulos).
- «incluido»: va en todos los planes; el panel puede apagarlo en general o para un despacho.
- «publico»: herramienta del sitio o línea para clientes finales (sin cuenta de despacho).

Estados operativos (independientes de la visibilidad comercial):
- activo: disponible para quien lo tenga.
- beta: solo para los despachos marcados como beta.
- pausado: nadie nuevo lo puede activar por su cuenta; quien ya lo tiene lo conserva.
- deshabilitado: nadie lo usa, pero el código, la configuración y los datos se conservan.

Ningún estado borra información.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db

ESTADOS = ("activo", "beta", "pausado", "deshabilitado")
# Especialidades = materias (services/materias.py): una sola lista para módulos, planes, despachos y sitio.
# «pensiones» era la clave anterior de «seguridad_social» y se acepta como sinónimo.
from .materias import MATERIAS as _MATERIAS
ESPECIALIDADES = {k: v["nombre"] for k, v in _MATERIAS.items() if k != "otra"}
ALIAS_ESPECIALIDAD = {"pensiones": "seguridad_social"}


def normalizar_especialidades(lista) -> list[str]:
    return list(dict.fromkeys(ALIAS_ESPECIALIDAD.get(x, x) for x in (lista or [])))
CATEGORIAS = ("Casos y trámites", "Día a día", "Crecer el despacho", "Mi despacho", "Herramientas gratis", "Clientes finales")
# Interruptores de visibilidad (independientes del estado operativo)
VISIBILIDAD = {
    "visible_home": "Mostrar en el home",
    "visible_precios": "Mostrar en precios",
    "visible_materias": "Mostrar en materias",
    "visible_herramientas": "Mostrar en herramientas gratis",
    "visible_menu_publico": "Mostrar en el menú público",
    "destacado": "Destacar comercialmente",
}
# Campos editables del módulo además del estado y el orden
TEXTOS = ("nombre", "nombre_interno", "descripcion", "icono", "imagen", "categoria")
LISTAS = ("beneficios", "especialidades", "dependencias", "planes")

# Oferta comercial inicial (dic 2026): enfoque en pensiones y seguridad social.
# oferta: «principal» = activo y visible · «complemento» = se vende aparte · «oculto» = no se ofrece (sigue funcionando
# para quien ya lo tiene) · «b2c» = línea para clientes finales.
_P, _C, _O = "principal", "complemento", "oculto"
INVENTARIO: list[dict] = [
    # --- Contratables (por despacho) ---
    {"clave": "afore", "tipo": "contratable", "oferta": _P, "nombre": "Pensiones y AFORE", "categoria": "Casos y trámites",
     "icono": "afore", "especialidades": ["seguridad_social"], "rutas": ["/afore"]},
    {"clave": "agenda", "tipo": "contratable", "oferta": _P, "nombre": "Expedientes, agenda y vencimientos",
     "categoria": "Día a día", "icono": "agenda", "especialidades": list(ESPECIALIDADES), "rutas": ["/agenda"],
     "nota": "Un solo módulo cubre «Expedientes» y «Agenda y vencimientos» (asuntos con plazos y audiencias): no se duplica."},
    {"clave": "evidencia", "tipo": "contratable", "oferta": _P, "nombre": "Evidencias (pruebas del juicio)",
     "categoria": "Casos y trámites", "icono": "evidencia", "especialidades": ["seguridad_social", "laboral", "civil", "familiar", "mercantil", "amparo"],
     "rutas": ["/evidencia"]},
    {"clave": "connect", "tipo": "contratable", "oferta": _P, "nombre": "Nomira Connect (portal del cliente)",
     "categoria": "Día a día", "icono": "connect", "especialidades": list(ESPECIALIDADES), "rutas": ["/connect"]},
    {"clave": "contratos", "tipo": "contratable", "oferta": _C, "nombre": "Contratos y firma electrónica",
     "categoria": "Casos y trámites", "icono": "contratos", "especialidades": list(ESPECIALIDADES), "rutas": ["/contratos"]},
    {"clave": "leads", "tipo": "contratable", "oferta": _C, "nombre": "Prospectos y consultas", "categoria": "Crecer el despacho",
     "icono": "leads", "especialidades": list(ESPECIALIDADES), "rutas": ["/leads"]},
    {"clave": "nomina", "tipo": "contratable", "oferta": _P, "nombre": "Finiquitos, liquidaciones y nómina",
     "categoria": "Casos y trámites", "icono": "liquidaciones", "especialidades": ["seguridad_social", "laboral"], "rutas": ["/liquidaciones", "/app"]},
    {"clave": "rh", "tipo": "contratable", "oferta": _C, "nombre": "Recursos humanos y portal del empleado",
     "categoria": "Crecer el despacho", "icono": "rh", "especialidades": ["laboral"], "rutas": ["/rh", "/mi-rh"]},
    {"clave": "escrituracion", "tipo": "contratable", "oferta": _O, "nombre": "Escrituración y notarías",
     "categoria": "Casos y trámites", "icono": "escrituracion", "especialidades": ["notarial"], "rutas": ["/escrituracion"]},
    {"clave": "academia", "tipo": "contratable", "oferta": _O, "nombre": "Academia", "categoria": "Mi despacho",
     "icono": "academia", "especialidades": [], "rutas": ["/academia"]},
    {"clave": "psicometria", "tipo": "contratable", "oferta": _O, "nombre": "Pruebas psicométricas (bolsa de trabajo)",
     "categoria": "Crecer el despacho", "icono": "bolsa", "especialidades": [], "rutas": ["/bolsa"]},
    # --- Incluidos en todos los planes ---
    {"clave": "asistente", "tipo": "incluido", "oferta": _P, "nombre": "Asistente jurídico IA", "categoria": "Día a día",
     "icono": "asistente", "especialidades": list(ESPECIALIDADES), "rutas": ["/asistente"], "api": "/api/asistente"},
    {"clave": "clientes", "tipo": "incluido", "oferta": _P, "nombre": "Clientes y cobranza", "categoria": "Día a día",
     "icono": "clientes", "especialidades": list(ESPECIALIDADES), "rutas": ["/clientes"],
     "nota": "Base de otros módulos (Connect, AFORE, contratos): no se puede apagar sin romperlos; solo cambia su visibilidad.",
     "sin_apagar": True},
    {"clave": "tesis", "tipo": "incluido", "oferta": _P, "nombre": "Jurisprudencia (tesis del SJF)", "categoria": "Día a día",
     "icono": "tesis", "especialidades": list(ESPECIALIDADES), "rutas": ["/tesis"], "api": "/api/tesis"},
    {"clave": "novedades", "tipo": "incluido", "oferta": _P, "nombre": "Novedades legales (DOF)", "categoria": "Día a día",
     "icono": "novedades", "especialidades": list(ESPECIALIDADES), "rutas": ["/novedades", "/novedades-legales"], "api": "/api/novedades"},
    {"clave": "tiempo", "tipo": "incluido", "oferta": _C, "nombre": "Registro de horas", "categoria": "Mi despacho",
     "icono": "tiempo", "especialidades": list(ESPECIALIDADES), "rutas": ["/tiempo"], "api": "/api/tiempo"},
    {"clave": "reportes", "tipo": "incluido", "oferta": _C, "nombre": "Reportes del despacho", "categoria": "Mi despacho",
     "icono": "reportes", "especialidades": list(ESPECIALIDADES), "rutas": ["/reportes"], "api": "/api/reportes"},
    {"clave": "bolsa", "tipo": "incluido", "oferta": _O, "nombre": "Bolsa de trabajo", "categoria": "Crecer el despacho",
     "icono": "bolsa", "especialidades": [], "rutas": ["/bolsa", "/empleos"], "api": "/api/bolsa"},
    {"clave": "club", "tipo": "incluido", "oferta": _O, "nombre": "Club Nomira (beneficios)", "categoria": "Mi despacho",
     "icono": "club", "especialidades": [], "rutas": ["/club"], "api": "/api/club"},
    {"clave": "premios", "tipo": "incluido", "oferta": _O, "nombre": "Premios, referidos y red de casos (marketing)",
     "categoria": "Crecer el despacho", "icono": "premios", "especialidades": [], "rutas": ["/premios"], "api": "/api/premios"},
    # --- Públicos y clientes finales ---
    {"clave": "conector_claude", "tipo": "publico", "oferta": _P, "nombre": "Conector con Claude", "categoria": "Herramientas gratis",
     "icono": "asistente", "especialidades": list(ESPECIALIDADES), "rutas": ["/conector-claude"]},
    {"clave": "calculadoras", "tipo": "publico", "oferta": _C, "nombre": "Calculadoras jurídicas gratis",
     "categoria": "Herramientas gratis", "icono": "liquidaciones", "especialidades": ["seguridad_social", "laboral"],
     "rutas": ["/calculadora-pension-imss", "/calculadora-finiquito", "/calculadora-aguinaldo", "/calculadora-sueldo-neto", "/calculadora-jornada"],
     "herramienta": True},
    {"clave": "mi_pension", "tipo": "publico", "oferta": "b2c", "nombre": "Mi Pensión ISSEMyM (pensionados)",
     "categoria": "Clientes finales", "icono": "afore", "especialidades": ["seguridad_social"], "rutas": ["/mi-pension"]},
]
INV = {x["clave"]: x for x in INVENTARIO}


def _enfoque_pensiones(x: dict) -> dict:
    """Visibilidad de la oferta inicial con enfoque en pensiones (dic 2026). Se aplica desde el panel con vista previa."""
    principal, comp, b2c = x["oferta"] == "principal", x["oferta"] == "complemento", x["oferta"] == "b2c"
    return {"visible_home": principal or b2c, "visible_precios": principal or comp, "visible_materias": principal,
            "visible_herramientas": bool(x.get("herramienta")), "visible_menu_publico": b2c or bool(x.get("herramienta")),
            "destacado": x["clave"] == "afore"}


def _valores_iniciales(x: dict, orden: int) -> dict:
    from .modulos import MODULOS
    base = MODULOS.get(x["clave"], {})
    en_venta = base.get("en_venta", True) if x["tipo"] == "contratable" else True
    # Valores iniciales = lo que el sitio muestra hoy: todo lo que se vende es visible. El enfoque en pensiones se aplica
    # desde el panel (botón con vista previa), no al desplegar.
    return {
        "nombre": x["nombre"], "nombre_interno": base.get("nombre", x["nombre"]), "descripcion": base.get("descripcion", ""),
        "beneficios": [], "icono": x.get("icono", ""), "imagen": "", "categoria": x["categoria"],
        "especialidades": list(x.get("especialidades", [])), "dependencias": [], "planes": [],
        "estado": "activo", "orden": orden * 10, "oferta": x["oferta"],
        "visible_home": en_venta, "visible_precios": en_venta, "visible_materias": en_venta,
        "visible_herramientas": bool(x.get("herramienta")), "visible_menu_publico": x["tipo"] == "publico",
        "destacado": False,
        # Disponible para contratar: se respeta lo que hoy se vende (nada cambia al desplegar). El panel lo ajusta.
        "disponible_contratacion": en_venta,
    }


INICIAL = {x["clave"]: _valores_iniciales(x, i + 1) for i, x in enumerate(INVENTARIO)}


def config(db: Session) -> dict[str, dict]:
    """Configuración vigente de todo el catálogo: lo guardado en el panel sobre los valores iniciales."""
    filas = {f.clave: f for f in db.scalars(select(m.PlModulo))}
    res = {}
    for clave, ini in INICIAL.items():
        f = filas.get(clave)
        datos = {**ini, **(f.datos or {})} if f else dict(ini)
        if f:
            datos["estado"], datos["orden"] = f.estado, f.orden
        datos["especialidades"] = normalizar_especialidades(datos.get("especialidades"))
        x = INV[clave]
        res[clave] = {**datos, "clave": clave, "tipo": x["tipo"], "rutas": x.get("rutas", []), "nota": x.get("nota"),
                      "sin_apagar": bool(x.get("sin_apagar")), "personalizado": bool(f),
                      "actualizado_en": f.actualizado_en.isoformat() if f and f.actualizado_en else None,
                      "actualizado_por": f.actualizado_por if f else None}
    return res


def estado_de(db: Session, clave: str) -> str:
    f = db.get(m.PlModulo, clave)
    return f.estado if f else INICIAL[clave]["estado"]


def guardar(db: Session, clave: str, cambios: dict, quien: str) -> tuple[dict, dict]:
    """Valida y guarda cambios de un módulo. Devuelve (nueva config, {campo: [antes, después]}). No hace commit."""
    if clave not in INV:
        raise HTTPException(404, "Módulo desconocido.")
    actual = config(db)[clave]
    limpio: dict = {}
    for k, v in cambios.items():
        if v is None:
            continue
        if k == "estado":
            if v not in ESTADOS:
                raise HTTPException(422, "Estado inválido.")
            if v in ("deshabilitado", "pausado", "beta") and INV[clave].get("sin_apagar"):
                raise HTTPException(409, f"«{actual['nombre']}» lo usan otros módulos: no se puede apagar; puede ocultarlo comercialmente.")
        elif k == "orden":
            v = max(0, min(int(v), 9999))
        elif k in TEXTOS:
            v = str(v).strip()[:2000 if k == "descripcion" else 300]
            if k == "nombre" and not v:
                raise HTTPException(422, "El nombre comercial no puede quedar vacío.")
            if k == "categoria" and v not in CATEGORIAS:
                raise HTTPException(422, "Categoría inválida.")
        elif k in LISTAS:
            v = [str(x).strip()[:300] for x in (v or []) if str(x).strip()][:20]
            if k == "especialidades":
                v = normalizar_especialidades(v)
            if k == "especialidades" and set(v) - set(ESPECIALIDADES):
                raise HTTPException(422, "Especialidad desconocida.")
            if k == "dependencias":
                if set(v) - set(INV) or clave in v:
                    raise HTTPException(422, "Dependencia inválida.")
        elif k in VISIBILIDAD or k == "disponible_contratacion":
            v = bool(v)
        else:
            continue
        if actual.get(k) != v:
            limpio[k] = v
    if not limpio:
        return actual, {}
    f = db.get(m.PlModulo, clave)
    if f is None:
        f = m.PlModulo(clave=clave, estado=actual["estado"], orden=actual["orden"], datos={})
        db.add(f)
    datos = dict(f.datos or {})
    for k, v in limpio.items():
        if k == "estado":
            f.estado = v
        elif k == "orden":
            f.orden = v
        else:
            datos[k] = v
    f.datos = datos
    f.actualizado_en = datetime.now(timezone.utc)
    f.actualizado_por = quien[:254]
    db.flush()
    return config(db)[clave], {k: [actual.get(k), v] for k, v in limpio.items()}


def hoy() -> date:
    from . import suscripciones as sus
    return sus.hoy()


def acceso_funcion(db: Session, organizacion_id: int, clave: str) -> tuple[bool, str | None]:
    """¿Puede el despacho usar esta funcionalidad incluida? Devuelve (sí/no, motivo)."""
    est = estado_de(db, clave)
    f = db.scalar(select(m.OrganizacionModulo).where(m.OrganizacionModulo.organizacion_id == organizacion_id,
                                                     m.OrganizacionModulo.modulo == clave))
    if est == "deshabilitado":
        return False, "deshabilitado"
    if est == "beta" and not (f and f.beta):
        return False, "beta"
    if f and not f.activo:
        return False, "apagado para el despacho"
    if f and f.vence and f.vence < hoy():
        return False, "vencido"
    return True, None


def funciones_apagadas(db: Session, organizacion_id: int) -> list[str]:
    """Funcionalidades incluidas que el despacho no puede usar (el menú las oculta)."""
    return [x["clave"] for x in INVENTARIO if x["tipo"] == "incluido" and not acceso_funcion(db, organizacion_id, x["clave"])[0]]


def requiere_funcion(clave: str):
    """Dependencia de FastAPI para las funcionalidades incluidas en todos los planes."""
    from ..deps import usuario_actual

    def dep(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)) -> m.Usuario:
        ok, _ = acceso_funcion(db, u.organizacion_id, clave)
        if not ok:
            raise HTTPException(403, f"«{config(db)[clave]['nombre']}» no está disponible para su organización.")
        return u
    return dep


# ------------------------------------------------------------------ enfoque en pensiones (configuración inicial)
# Planes que se muestran en la página pública con el enfoque en pensiones; el resto queda oculto (no se borra ni deja
# de poder cotizarse). Nombres y módulos fijos según la propuesta comercial de dic 2026.
PLANES_PENSIONES = {
    "independiente_pensiones": {"nombre": "Independiente Pensiones", "especialidades": ["seguridad_social"], "destacado": False},
    "despacho": {"nombre": "Despacho Pensiones", "especialidades": ["seguridad_social"], "destacado": True, "modulos_fijos": ["afore"]},
}


def plan_enfoque_pensiones(db: Session) -> dict:
    """Vista previa: lo que cambiaría al aplicar el enfoque en pensiones (módulos y planes). No guarda nada."""
    cfg = config(db)
    mods = []
    for x in INVENTARIO:
        objetivo = {**_enfoque_pensiones(x)}
        if x["oferta"] == "oculto" and x["tipo"] == "contratable":
            objetivo["disponible_contratacion"] = False
        dif = {k: [cfg[x["clave"]].get(k), v] for k, v in objetivo.items() if cfg[x["clave"]].get(k) != v}
        if dif:
            mods.append({"clave": x["clave"], "nombre": cfg[x["clave"]]["nombre"], "cambios": dif})
    planes = []
    for p in db.scalars(select(m.CmPaquete).where(m.CmPaquete.estado != "archivado").order_by(m.CmPaquete.orden, m.CmPaquete.id)):
        if p.segmento == "empresa":  # Nomira Empresas es otro público: el enfoque en pensiones no lo toca
            continue
        obj = PLANES_PENSIONES.get(p.clave)
        objetivo = {"visible_publico": bool(obj)}
        if obj:
            objetivo.update({"nombre": obj["nombre"], "especialidades": obj["especialidades"], "destacado": obj["destacado"]})
            if "modulos_fijos" in obj and p.modulos_incluidos >= len(obj["modulos_fijos"]):
                objetivo["modulos_fijos"] = obj["modulos_fijos"]
        else:
            objetivo["destacado"] = False
        actual = {"visible_publico": bool(p.visible_publico), "nombre": p.nombre, "especialidades": p.especialidades or [],
                  "destacado": bool(p.destacado), "modulos_fijos": p.modulos_fijos or []}
        dif = {k: [actual[k], v] for k, v in objetivo.items() if actual[k] != v}
        if dif:
            planes.append({"id": p.id, "clave": p.clave, "nombre": p.nombre, "precio_mensual": f"{p.precio_mensual:.2f}",
                           "estado": p.estado, "cambios": dif})
    from . import materias as mt
    esp = []
    for k, v in mt.config(db).items():
        objetivo = {"visible_home": k == "seguridad_social"}
        if k == "seguridad_social":
            objetivo["habilitada"] = True
        dif = {c: [v.get(c), val] for c, val in objetivo.items() if v.get(c) != val}
        if dif:
            esp.append({"clave": k, "nombre": v["nombre"], "cambios": dif})
    return {"modulos": mods, "planes": planes, "especialidades": esp}


def aplicar_enfoque_pensiones(db: Session, quien: str) -> dict:
    """Aplica la vista previa. Solo cambia visibilidad (módulos, planes y especialidades del home), nombres, destacados y
    especialidades de los planes: nunca precios, estados,
    datos de despachos ni condiciones de suscripciones vigentes. No hace commit."""
    plan = plan_enfoque_pensiones(db)
    for x in plan["modulos"]:
        guardar(db, x["clave"], {k: v[1] for k, v in x["cambios"].items()}, quien)
    from . import materias as mt
    for x in plan["especialidades"]:
        mt.guardar_config(db, x["clave"], {k: v[1] for k, v in x["cambios"].items()}, quien)
    for x in plan["planes"]:
        p = db.get(m.CmPaquete, x["id"])
        for k, (_, v) in x["cambios"].items():
            setattr(p, k, (v or None) if k in ("especialidades", "modulos_fijos") else v)
    db.flush()
    return plan
