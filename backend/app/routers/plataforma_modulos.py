"""Panel de Nomira: Administrador de módulos (catálogo central) y acceso a módulos por despacho.

Solo configuración y conteos agregados: nunca se lee el contenido de los expedientes de un despacho.
"""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..services import catalogo, materias as mt, modulos
from .plataforma import _cliente, _registrar, admin_plataforma, superadmin

router = APIRouter(prefix="/api/plataforma", tags=["Plataforma — Administrador de módulos"])

EVENTOS_CATALOGO = ("catalogo_modulo_cambiado",)
EVENTOS_CLIENTE = ("modulo_contratado", "modulo_retirado", "modulo_acceso_cambiado", "modulo_activado", "modulo_desactivado",
                   "modulo_activado_en_prueba", "modulo_contratado_en_linea", "especialidad_principal_cambiada")


def _conteos(db: Session) -> dict[str, dict]:
    total = db.scalar(select(func.count()).select_from(m.Organizacion)) or 0
    filas = db.execute(select(m.OrganizacionModulo.modulo, m.OrganizacionModulo.contratado, m.OrganizacionModulo.activo,
                              m.OrganizacionModulo.beta)).all()
    res: dict[str, dict] = {}
    for x in catalogo.INVENTARIO:
        c = x["clave"]
        propias = [f for f in filas if f.modulo == c]
        beta = sum(1 for f in propias if f.beta)
        if x["tipo"] == "contratable":
            info = modulos.MODULOS[c]
            if info.get("nucleo"):
                con = total
            else:
                con = sum(1 for f in propias if f.contratado) + (total - len(propias) if info["por_defecto"] else 0)
            res[c] = {"despachos": con, "beta": beta}
        elif x["tipo"] == "incluido":
            res[c] = {"despachos": total - sum(1 for f in propias if not f.activo), "beta": beta}
        else:
            res[c] = {"despachos": None, "beta": 0}
    return res


@router.get("/modulos")
def listar(a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    cfg = catalogo.config(db)
    cont = _conteos(db)
    lista = sorted(({**v, **cont[k]} for k, v in cfg.items()), key=lambda x: (x["orden"], x["nombre"]))
    return {"modulos": lista, "estados": list(catalogo.ESTADOS), "especialidades": catalogo.ESPECIALIDADES,
            "categorias": list(catalogo.CATEGORIAS), "visibilidad": catalogo.VISIBILIDAD,
            "puede_editar": a.rol == "superadministrador"}


class CambioModulo(BaseModel):
    nombre: str | None = Field(None, max_length=300)
    nombre_interno: str | None = Field(None, max_length=300)
    descripcion: str | None = Field(None, max_length=2000)
    icono: str | None = Field(None, max_length=60)
    imagen: str | None = Field(None, max_length=300)
    categoria: str | None = Field(None, max_length=60)
    beneficios: list[str] | None = None
    especialidades: list[str] | None = None
    dependencias: list[str] | None = None
    planes: list[str] | None = None
    estado: str | None = Field(None, max_length=15)
    orden: int | None = Field(None, ge=0, le=9999)
    disponible_contratacion: bool | None = None
    visible_home: bool | None = None
    visible_precios: bool | None = None
    visible_materias: bool | None = None
    visible_herramientas: bool | None = None
    visible_menu_publico: bool | None = None
    destacado: bool | None = None


@router.patch("/modulos/{clave}")
def cambiar(clave: str, d: CambioModulo, request: Request, a: m.AdminPlataforma = Depends(superadmin),
            db: Session = Depends(get_db)):
    if d.imagen and not (d.imagen.startswith("https://") or d.imagen.startswith("/")):
        raise HTTPException(422, "La imagen debe ser una dirección https:// o una ruta del sitio.")
    nuevo, cambios = catalogo.guardar(db, clave, d.model_dump(exclude_none=True), a.email)
    if cambios:
        _registrar(db, a, "catalogo_modulo_cambiado", request, entidad="pl_modulo",
                   detalle={"clave": clave, "cambios": cambios})
    db.commit()
    return {**nuevo, **_conteos(db)[clave]}


@router.get("/modulos/enfoque-pensiones")
def enfoque_vista_previa(a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    """Vista previa del enfoque en pensiones: qué módulos y planes cambiarían de visibilidad. No guarda nada."""
    return catalogo.plan_enfoque_pensiones(db)


@router.post("/modulos/enfoque-pensiones")
def enfoque_aplicar(request: Request, a: m.AdminPlataforma = Depends(superadmin), db: Session = Depends(get_db)):
    plan = catalogo.aplicar_enfoque_pensiones(db, a.email)
    if plan["modulos"] or plan["planes"] or plan["especialidades"]:
        for x in plan["planes"]:
            for k, (antes, despues) in x["cambios"].items():
                db.add(m.CmCambioPrecio(entidad="paquete", entidad_id=x["id"], campo=k, antes=str(antes)[:200],
                                        despues=str(despues)[:200], admin_id=a.id))
        _registrar(db, a, "enfoque_pensiones_aplicado", request, entidad="pl_modulo",
                   detalle={"modulos": [x["clave"] for x in plan["modulos"]], "planes": [x["clave"] for x in plan["planes"]],
                           "especialidades": [x["clave"] for x in plan["especialidades"]]})
    db.commit()
    return {"aplicado": plan, "pendiente": catalogo.plan_enfoque_pensiones(db)}


@router.get("/modulos/{clave}/historial")
def historial(clave: str, a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    if clave not in catalogo.INV:
        raise HTTPException(404, "Módulo desconocido.")
    filas = db.scalars(select(m.Auditoria).where(m.Auditoria.accion.in_(EVENTOS_CATALOGO + EVENTOS_CLIENTE))
                       .order_by(m.Auditoria.fecha.desc()).limit(1000))
    res = []
    for f in filas:
        det = f.detalle or {}
        if det.get("clave") == clave or det.get("modulo") == clave:
            res.append({"fecha": f.fecha.isoformat(), "accion": f.accion, "quien": f.usuario_email,
                        "organizacion_id": f.organizacion_id, "detalle": det})
        if len(res) >= 100:
            break
    return res


# ------------------------------------------------------------------ por despacho

def _acceso(db: Session, oid: int) -> list[dict]:
    cfg = catalogo.config(db)
    est = modulos.estado(db, oid)
    filas = {f.modulo: f for f in db.scalars(select(m.OrganizacionModulo).where(m.OrganizacionModulo.organizacion_id == oid))}
    res = []
    for x in catalogo.INVENTARIO:
        c, t = x["clave"], x["tipo"]
        if t == "publico":
            continue
        base = {"clave": c, "nombre": cfg[c]["nombre"], "tipo": t, "estado_modulo": cfg[c]["estado"],
                "categoria": cfg[c]["categoria"], "sin_apagar": cfg[c]["sin_apagar"], "orden": cfg[c]["orden"]}
        if t == "contratable":
            e = est[c]
            res.append({**base, "contratado": e["contratado"], "activo": e["activo"], "nucleo": e["nucleo"],
                        "beta": e["beta"], "vence": e["vence"], "bloqueo": e["bloqueo"]})
        else:
            f = filas.get(c)
            ok, motivo = catalogo.acceso_funcion(db, oid, c)
            res.append({**base, "contratado": True, "activo": ok, "nucleo": True, "habilitado": not (f and not f.activo),
                        "beta": bool(f and f.beta), "vence": f.vence.isoformat() if f and f.vence else None, "bloqueo": motivo})
    return sorted(res, key=lambda x: x["orden"])


@router.get("/clientes/{cid}/acceso-modulos")
def acceso(cid: int, a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    o = _cliente(db, cid)
    hist = db.scalars(select(m.Auditoria).where(m.Auditoria.organizacion_id == o.id, m.Auditoria.accion.in_(EVENTOS_CLIENTE))
                      .order_by(m.Auditoria.fecha.desc()).limit(50))
    return {"modulos": _acceso(db, o.id), "especialidad_principal": o.especialidad_principal,
            "especialidades": [{"clave": c["clave"], "nombre": c["nombre"]} for c in mt.catalogo(db, todas=True)],
            "historial": [{"fecha": h.fecha.isoformat(), "accion": h.accion, "quien": h.usuario_email, "detalle": h.detalle or {}}
                          for h in hist]}


class CambioAcceso(BaseModel):
    beta: bool | None = None
    vence: str | None = Field(None, max_length=10)  # AAAA-MM-DD; "" lo quita
    habilitado: bool | None = None  # solo funcionalidades incluidas


@router.patch("/clientes/{cid}/acceso-modulos/{clave}")
def cambiar_acceso(cid: int, clave: str, d: CambioAcceso, request: Request, a: m.AdminPlataforma = Depends(admin_plataforma),
                   db: Session = Depends(get_db)):
    o = _cliente(db, cid)
    x = catalogo.INV.get(clave)
    if not x or x["tipo"] == "publico":
        raise HTTPException(404, "Módulo desconocido.")
    vence: date | None | str = "sin cambio"
    if d.vence is not None:
        try:
            vence = date.fromisoformat(d.vence) if d.vence else None
        except ValueError:
            raise HTTPException(422, "Fecha inválida (use AAAA-MM-DD).")
    if d.habilitado is not None and x["tipo"] != "incluido":
        raise HTTPException(422, "Para este módulo use «Contratado».")
    if d.habilitado is False and x.get("sin_apagar"):
        raise HTTPException(409, "Ese módulo lo usan otros: no se puede apagar para un despacho.")
    f = db.scalar(select(m.OrganizacionModulo).where(m.OrganizacionModulo.organizacion_id == o.id,
                                                     m.OrganizacionModulo.modulo == clave))
    if f is None:
        if x["tipo"] == "contratable":
            e = modulos.estado(db, o.id)[clave]
            f = m.OrganizacionModulo(organizacion_id=o.id, modulo=clave, contratado=e["contratado"],
                                     activo=e["activo"] or (e["contratado"] and e["bloqueo"] is not None))
        else:
            f = m.OrganizacionModulo(organizacion_id=o.id, modulo=clave, contratado=True, activo=True)
        db.add(f)
    cambios = {}
    if d.beta is not None and d.beta != f.beta:
        cambios["beta"], f.beta = d.beta, d.beta
    if vence != "sin cambio" and vence != f.vence:
        cambios["vence"] = vence.isoformat() if vence else None
        f.vence = vence
    if d.habilitado is not None and d.habilitado != f.activo:
        cambios["habilitado"], f.activo = d.habilitado, d.habilitado
    db.flush()
    if cambios:
        _registrar(db, a, "modulo_acceso_cambiado", request, organizacion_id=o.id, entidad="organizacion", entidad_id=o.id,
                   detalle={"modulo": clave, **cambios})
    db.commit()
    return _acceso(db, o.id)


class CambioEspecialidad(BaseModel):
    especialidad: str | None = Field(None, max_length=30)  # vacío = sin especialidad principal


@router.patch("/clientes/{cid}/especialidad")
def especialidad_principal(cid: int, d: CambioEspecialidad, request: Request, a: m.AdminPlataforma = Depends(admin_plataforma),
                           db: Session = Depends(get_db)):
    o = _cliente(db, cid)
    nueva = d.especialidad or None
    if nueva and nueva not in mt.MATERIAS:
        raise HTTPException(422, "Especialidad desconocida.")
    if nueva != o.especialidad_principal:
        antes = o.especialidad_principal
        o.especialidad_principal = nueva
        _registrar(db, a, "especialidad_principal_cambiada", request, organizacion_id=o.id, entidad="organizacion", entidad_id=o.id,
                   detalle={"antes": antes, "despues": nueva})
    db.commit()
    return {"especialidad_principal": o.especialidad_principal}
