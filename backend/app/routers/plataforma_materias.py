"""Panel de Nomira: catálogo de materias y cuántos despachos practica cada una (sin datos de expedientes)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..services import materias as mt
from .plataforma import admin_plataforma

router = APIRouter(prefix="/api/plataforma/materias", tags=["Plataforma — Materias"])


@router.get("")
def resumen(a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    despachos = dict(db.execute(select(m.OrganizacionMateria.materia, func.count()).where(m.OrganizacionMateria.activa.is_(True))
                                .group_by(m.OrganizacionMateria.materia)).all())
    asuntos = dict(db.execute(select(m.AgAsunto.materia, func.count()).group_by(m.AgAsunto.materia)).all())
    eligieron = db.scalar(select(func.count(func.distinct(m.OrganizacionMateria.organizacion_id)))) or 0
    cat = mt.catalogo()
    for c in cat:
        c["despachos"] = despachos.get(c["clave"], 0)
        c["asuntos"] = asuntos.get(c["clave"], 0)  # conteo agregado, sin datos de ningún asunto
        c["detalle"] = mt.resumen(c["clave"])
    return {"materias": cat, "despachos_que_eligieron": eligieron, "revisado": mt.REVISADO}
