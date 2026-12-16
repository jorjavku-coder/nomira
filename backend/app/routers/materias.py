"""Materias jurídicas (reestructura, etapa 1): el despacho elige las que practica y ve cada una con sus módulos,
procedimientos de referencia, plazos legales y asuntos. Las materias no se cobran ni abren rutas."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..deps import auditar, solo_admin, usuario_actual
from ..services import materias as mt, modulos

router = APIRouter(prefix="/api/materias", tags=["Materias jurídicas"])
publico = APIRouter(prefix="/api/publico/materias", tags=["Materias jurídicas — sitio"])


class Eleccion(BaseModel):
    materias: list[str] = Field(max_length=len(mt.MATERIAS))


def _conteos(db: Session, oid: int) -> dict[str, dict]:
    filas = db.execute(select(m.AgAsunto.materia, m.AgAsunto.estado, func.count()).where(m.AgAsunto.organizacion_id == oid)
                       .group_by(m.AgAsunto.materia, m.AgAsunto.estado)).all()
    res: dict[str, dict] = {}
    for mat, est, n in filas:
        r = res.setdefault(mat, {"activos": 0, "total": 0})
        r["total"] += n
        if est == "activo":
            r["activos"] += n
    return res


@router.get("")
def mias(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    elegidas, sugeridas = mt.elegidas(db, u.organizacion_id)
    conteos = _conteos(db, u.organizacion_id)
    activos = modulos.activos(db, u.organizacion_id)
    cat = mt.catalogo(db, todas=False)
    visibles = {c["clave"] for c in cat}
    cat += [c for c in mt.catalogo(db, todas=True) if c["clave"] in elegidas and c["clave"] not in visibles]  # ya elegidas
    for c in cat:
        c["asuntos_activos"] = conteos.get(c["clave"], {}).get("activos", 0)
        c["modulos_activos"] = [x for x in c["modulos"] if x in activos]
    return {"elegidas": elegidas, "sugeridas": sugeridas, "catalogo": cat, "revisado": mt.REVISADO,
            "puede_editar": u.rol == "administrador", "principal": mt.principal(db, u.organizacion_id)}


@router.put("")
def elegir(d: Eleccion, request: Request, u: m.Usuario = Depends(solo_admin), db: Session = Depends(get_db)):
    ya = set(mt.elegidas(db, u.organizacion_id)[0])
    disponibles = set(mt.habilitadas(db)) | ya  # una especialidad deshabilitada ya elegida se conserva
    malas = [x for x in d.materias if x not in mt.MATERIAS or x not in disponibles]
    if malas:
        raise HTTPException(422, "Materia desconocida.")
    elegidas = mt.guardar(db, u.organizacion_id, d.materias)
    auditar(db, u, "materias_elegidas", "organizacion", u.organizacion_id, {"materias": elegidas}, request)
    db.commit()
    return {"elegidas": elegidas, "sugeridas": False}


@router.get("/{clave}")
def ver(clave: str, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if clave not in mt.MATERIAS:
        raise HTTPException(404, "No existe esa materia.")
    activos = modulos.activos(db, u.organizacion_id)
    r = mt.resumen(clave, activos, db)
    asuntos = db.scalars(select(m.AgAsunto).where(m.AgAsunto.organizacion_id == u.organizacion_id, m.AgAsunto.materia == clave,
                                                  m.AgAsunto.estado == "activo").order_by(m.AgAsunto.id.desc()).limit(50)).all()
    r["asuntos"] = [{"id": a.id, "titulo": a.titulo, "numero": a.numero, "tribunal": a.tribunal} for a in asuntos]
    r["agenda_activa"] = "agenda" in activos
    r["core"] = [{"clave": k, "nombre": modulos.MODULOS[k]["nombre"], "activo": k in activos} for k in mt.CORE]
    return r


@publico.get("")
def catalogo_publico(db: Session = Depends(get_db)):
    return {"materias": mt.catalogo(db), "revisado": mt.REVISADO}


@publico.get("/{clave}")
def materia_publica(clave: str, db: Session = Depends(get_db)):
    if clave not in mt.MATERIAS or clave not in mt.habilitadas(db):
        raise HTTPException(404, "No existe esa materia.")
    return mt.resumen(clave, db=db) | {"core": [{"clave": k, "nombre": modulos.MODULOS[k]["nombre"]} for k in mt.CORE]}
