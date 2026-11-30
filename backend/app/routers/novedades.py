"""Novedades legales: DOF (automático) y periódicos oficiales estatales (cotejo). Incluido en todos los planes."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..deps import auditar, usuario_actual
from ..services.novedades import base as nb
from ..services.suscripciones import hoy

router = APIRouter(prefix="/api/novedades", tags=["Novedades legales"])
publico = APIRouter(prefix="/api/publico/novedades", tags=["Novedades legales (público)"])


def _catalogo() -> dict:
    return {"materias": [{"clave": k, "nombre": v["nombre"]} for k, v in nb.MATERIAS.items()],
            "estados": [{"clave": k, "nombre": n, "url": u} for k, (n, u) in nb.ESTADOS.items()]}


def _ultima_lectura(db: Session) -> dict | None:
    s = db.scalar(select(m.GcSincronizacion).order_by(m.GcSincronizacion.revisado_en.desc()).limit(1))
    return {"fecha": s.fecha.isoformat(), "estado": s.estado, "revisado_en": s.revisado_en.isoformat()} if s else None


@router.get("")
def listar(materia: str | None = None, fuente: str | None = None, dias: int = Query(30, ge=1, le=365), q: str | None = None,
           todas: bool = False, mias: bool = False, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    pref = nb.preferencias(db, u.organizacion_id)
    db.commit()
    h = hoy()
    pubs = nb.consultar(db, u.organizacion_id, materia=materia, fuente=fuente, desde=h - timedelta(days=dias), q=q,
                        solo_relevantes=not todas, limite=300)
    if mias and (pref.materias or pref.estados):
        mats, edos = set(pref.materias or []), set(pref.estados or [])
        pubs = [p for p in pubs if (mats & set(p.materias or [])) or p.fuente in edos]
    conteo: dict[str, int] = {}
    for p in pubs:
        for x in p.materias or []:
            conteo[x] = conteo.get(x, 0) + 1
    return {**_catalogo(), "publicaciones": [nb.a_dict(p) for p in pubs], "conteo": conteo, "ultima_lectura_dof": _ultima_lectura(db),
            "preferencias": {"materias": pref.materias or [], "estados": pref.estados or [], "correo_diario": pref.correo_diario},
            "es_admin": u.rol == "administrador"}


class PreferenciasIn(BaseModel):
    materias: list[str] = Field(default_factory=list, max_length=len(nb.MATERIAS))
    estados: list[str] = Field(default_factory=list, max_length=len(nb.ESTADOS))
    correo_diario: bool = False


@router.put("/preferencias")
def guardar_preferencias(d: PreferenciasIn, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if u.rol != "administrador":
        raise HTTPException(403, "Solo un administrador del despacho puede cambiar las materias que se siguen.")
    if any(x not in nb.MATERIAS for x in d.materias) or any(x not in nb.ESTADOS for x in d.estados):
        raise HTTPException(422, "Materia o estado desconocido.")
    p = nb.preferencias(db, u.organizacion_id)
    p.materias, p.estados, p.correo_diario = list(dict.fromkeys(d.materias)), list(dict.fromkeys(d.estados)), d.correo_diario
    auditar(db, u, "novedades_preferencias", "gc_preferencia", p.id, d.model_dump())
    db.commit()
    return {"ok": True}


class CotejoIn(BaseModel):
    estado: str
    fecha: date
    texto: str = Field(min_length=20, max_length=60000)
    url: str | None = Field(None, max_length=500)


@router.post("/cotejar")
def cotejar(d: CotejoIn, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if u.rol not in ("administrador", "analista"):
        raise HTTPException(403, "Su usuario es de solo consulta.")
    if d.estado not in nb.ESTADOS:
        raise HTTPException(422, "Estado desconocido.")
    if d.url and not d.url.lower().startswith(("http://", "https://")):
        raise HTTPException(422, "La liga debe empezar con http:// o https://.")
    if d.fecha > hoy() + timedelta(days=1):
        raise HTTPException(422, "La fecha de la edición no puede ser futura.")
    nuevas = nb.cotejar_estatal(db, u.organizacion_id, d.estado, d.fecha, d.texto, d.url)
    auditar(db, u, "novedades_cotejo", "gc_publicacion", None, {"estado": d.estado, "fecha": d.fecha.isoformat(), "renglones": len(nuevas)})
    db.commit()
    return {"guardadas": len(nuevas), "relevantes": sum(1 for p in nuevas if p.relevante),
            "publicaciones": [nb.a_dict(p) for p in nuevas]}


@router.delete("/{pid}")
def borrar(pid: int, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    p = db.get(m.GcPublicacion, pid)
    if not p or p.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "No encontrada (las del DOF no se pueden borrar).")
    if u.rol not in ("administrador", "analista"):
        raise HTTPException(403, "Su usuario es de solo consulta.")
    db.delete(p)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ público (sitio web): solo DOF, solo normativas

@publico.get("")
def publico_listar(materia: str | None = None, dias: int = Query(14, ge=1, le=60), db: Session = Depends(get_db)):
    if materia and materia not in nb.MATERIAS:
        raise HTTPException(422, "Materia desconocida.")
    pubs = nb.consultar(db, None, materia=materia, fuente="dof", desde=hoy() - timedelta(days=dias), limite=120)
    total = db.scalar(select(func.count(m.GcPublicacion.id)).where(m.GcPublicacion.organizacion_id.is_(None)))
    return {**_catalogo(), "publicaciones": [nb.a_dict(p) for p in pubs], "total_historico": total or 0,
            "ultima_lectura_dof": _ultima_lectura(db)}
