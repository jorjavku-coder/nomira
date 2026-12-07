"""Panel de Soporte Nomira: Mi pensión ISSEMYM. Cifras del servicio y solicitudes de abogado por asignar.
No muestra talones, informes ni montos de pensión de nadie: solo lo necesario para canalizar la solicitud."""
from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..services.leads import base as ld
from ..services.pension import base as pn
from .plataforma import _registrar, admin_plataforma

router = APIRouter(prefix="/api/plataforma/mi-pension", tags=["Plataforma — Mi pensión"])


@router.get("")
def resumen(a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    def n(q):
        return db.scalar(q) or 0
    pagadas = n(select(func.count()).select_from(m.PnRevision).where(m.PnRevision.estado == "pagada"))
    ingresos = db.scalar(select(func.coalesce(func.sum(m.PnRevision.total), 0)).where(m.PnRevision.estado == "pagada")) or Decimal("0")
    sols = db.scalars(select(m.PnSolicitudAbogado).order_by(m.PnSolicitudAbogado.id.desc()).limit(100))
    orgs = {o.id: o.nombre for o in db.scalars(select(m.Organizacion))}
    return {
        "cuentas": n(select(func.count()).select_from(m.PnCuenta).where(m.PnCuenta.borrada_en.is_(None))),
        "informes_pagados": pagadas, "ingresos_informes": str(ingresos),
        "suscripciones_activas": n(select(func.count()).select_from(m.PnSuscripcion).where(m.PnSuscripcion.estado.in_(("activa", "pago_fallido")))),
        "precios": {"informe": str(pn.precio_informe()), "mensual": str(pn.precio_mensual())},
        "solicitudes": [{"id": s.id, "nombre": s.nombre, "telefono": ld.enmascarar_tel(s.telefono), "estado": s.estado,
                         "despacho": orgs.get(s.organizacion_id), "creado_en": s.creado_en.isoformat()} for s in sols],
    }


class EnviarIn(BaseModel):
    organizacion_id: int


@router.post("/solicitudes/{sid}/enviar")
def enviar(sid: int, d: EnviarIn, request: Request, a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    s = db.get(m.PnSolicitudAbogado, sid)
    if not s:
        raise HTTPException(404, "No existe esa solicitud.")
    if s.estado == "enviada":
        raise HTTPException(409, "Esa solicitud ya se envió a un despacho.")
    if not db.get(m.Organizacion, d.organizacion_id):
        raise HTTPException(404, "No existe ese despacho.")
    try:
        pn.enviar_a_despacho(db, s, d.organizacion_id)
    except pn.ErrorPension as e:
        raise HTTPException(422, str(e))
    _registrar(db, a, "pension_solicitud_enviada", request, organizacion_id=d.organizacion_id, entidad="pn_solicitud_abogado", entidad_id=s.id)
    db.commit()
    return {"ok": True}


@router.post("/solicitudes/{sid}/cerrar")
def cerrar(sid: int, request: Request, a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    s = db.get(m.PnSolicitudAbogado, sid)
    if not s:
        raise HTTPException(404, "No existe esa solicitud.")
    s.estado = "cerrada"
    _registrar(db, a, "pension_solicitud_cerrada", request, entidad="pn_solicitud_abogado", entidad_id=s.id)
    db.commit()
    return {"ok": True}
