"""Asistencias (módulo «rh»): registro electrónico de entrada y salida, semana contra la jornada máxima y Excel."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..deps import auditar, puede_editar, usuario_actual
from ..services.agenda.base import ZONA
from ..services.rh import asistencias as asi
from ..services.rh import base as rb

router = APIRouter(prefix="/api/rh/asistencias", tags=["Asistencias"])
DIAS_ATRAS = 60  # hasta cuándo se puede capturar o corregir una marca


def _empresa(db: Session, eid: int | None, u: m.Usuario) -> m.RhEmpresa:
    if eid is None:
        x = rb.empresa_propia(db, db.get(m.Organizacion, u.organizacion_id))
        db.flush()
        return x
    x = db.get(m.RhEmpresa, eid)
    if not x or x.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "Empresa no encontrada.")
    return x


def _empleado(db: Session, eid: int, u: m.Usuario) -> m.RhEmpleado:
    x = db.get(m.RhEmpleado, eid)
    if not x or x.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "Empleado no encontrado.")
    return x


def _nombres(db: Session, oid: int) -> dict:
    return {x.id: x.nombre for x in db.scalars(select(m.Usuario).where(m.Usuario.organizacion_id == oid))}


@router.get("/semana")
def semana(empresa: int | None = None, lunes: date | None = None, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    emp = _empresa(db, empresa, u)
    hoy = asi.local(asi.ahora()).date()
    r = asi.semana(db, u.organizacion_id, emp.id, lunes or hoy)
    db.commit()
    empresas = db.scalars(select(m.RhEmpresa).where(m.RhEmpresa.organizacion_id == u.organizacion_id, m.RhEmpresa.activa.is_(True))
                          .order_by(m.RhEmpresa.propia.desc(), m.RhEmpresa.nombre))
    return {**r, "hoy": hoy.isoformat(), "empresa": {"id": emp.id, "nombre": emp.nombre},
            "empresas": [{"id": x.id, "nombre": x.nombre, "propia": x.propia} for x in empresas],
            "puede_editar": u.rol in ("administrador", "analista")}


@router.get("/empleado/{eid}")
def del_empleado(eid: int, desde: date, hasta: date, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    e = _empleado(db, eid, u)
    if hasta < desde or (hasta - desde).days > 62:
        raise HTTPException(422, "Elija un periodo de hasta dos meses.")
    ini = datetime.combine(desde, datetime.min.time(), ZONA)
    lista = asi.marcas(db, [e.id], ini, ini + timedelta(days=(hasta - desde).days + 1), con_anuladas=True)
    nombres = _nombres(db, u.organizacion_id)
    return {"empleado": {"id": e.id, "nombre": e.nombre}, "marcas": [asi.marca_dict(x, nombres) for x in lista]}


class MarcaIn(BaseModel):
    empleado_id: int
    tipo: str = Field(pattern="^(entrada|salida)$")
    fecha: date
    hora: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    motivo: str = Field(min_length=5, max_length=300)


@router.post("/marcas", status_code=201)
def capturar(d: MarcaIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    """Captura de RH (olvido, falla del celular, trabajo fuera). Siempre con motivo y queda marcada como «manual»."""
    e = _empleado(db, d.empleado_id, u)
    hh, mm = (int(x) for x in d.hora.split(":"))
    momento = datetime(d.fecha.year, d.fecha.month, d.fecha.day, hh, mm, tzinfo=ZONA)
    ahora = asi.ahora()
    if momento > ahora + timedelta(minutes=1):
        raise HTTPException(422, "No se pueden capturar marcas a futuro.")
    if momento < ahora - timedelta(days=DIAS_ATRAS):
        raise HTTPException(422, f"Solo se pueden capturar marcas de los últimos {DIAS_ATRAS} días.")
    x = asi.registrar(db, e, d.tipo, momento, "manual", u.id, d.motivo)
    auditar(db, u, "asistencia_manual", "rh_empleado", e.id, {"tipo": d.tipo}, request)
    db.commit()
    return asi.marca_dict(x, _nombres(db, u.organizacion_id))


class AnularIn(BaseModel):
    motivo: str = Field(min_length=5, max_length=300)


@router.post("/marcas/{mid}/anular")
def anular(mid: int, d: AnularIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    x = db.get(m.RhAsistencia, mid)
    if not x or x.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "Marca no encontrada.")
    if x.anulada:
        raise HTTPException(409, "La marca ya estaba anulada.")
    if x.momento < asi.ahora() - timedelta(days=DIAS_ATRAS):
        raise HTTPException(422, f"Solo se pueden corregir marcas de los últimos {DIAS_ATRAS} días.")
    x.anulada, x.anulada_por, x.anulada_motivo, x.anulada_en = True, u.id, d.motivo.strip(), asi.ahora()
    auditar(db, u, "asistencia_anular", "rh_empleado", x.empleado_id, {"marca": x.id}, request)
    db.commit()
    return {"ok": True}


@router.get("/excel")
def descargar(desde: date, hasta: date, empresa: int | None = None, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    emp = _empresa(db, empresa, u)
    if hasta < desde or (hasta - desde).days > 370:
        raise HTTPException(422, "Elija un periodo de hasta un año.")
    datos = asi.excel(db, u.organizacion_id, emp, desde, hasta)
    db.commit()
    return Response(datos, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="asistencias-{desde.isoformat()}-{hasta.isoformat()}.xlsx"'})
