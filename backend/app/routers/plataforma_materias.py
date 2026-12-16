"""Panel de Nomira: catálogo de materias y cuántos despachos practica cada una (sin datos de expedientes)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..services import materias as mt
from .plataforma import _registrar, admin_plataforma, superadmin

router = APIRouter(prefix="/api/plataforma/materias", tags=["Plataforma — Materias"])


@router.get("")
def resumen(a: m.AdminPlataforma = Depends(admin_plataforma), db: Session = Depends(get_db)):
    despachos = dict(db.execute(select(m.OrganizacionMateria.materia, func.count()).where(m.OrganizacionMateria.activa.is_(True))
                                .group_by(m.OrganizacionMateria.materia)).all())
    asuntos = dict(db.execute(select(m.AgAsunto.materia, func.count()).group_by(m.AgAsunto.materia)).all())
    eligieron = db.scalar(select(func.count(func.distinct(m.OrganizacionMateria.organizacion_id)))) or 0
    principales = dict(db.execute(select(m.Organizacion.especialidad_principal, func.count())
                                  .where(m.Organizacion.especialidad_principal.is_not(None))
                                  .group_by(m.Organizacion.especialidad_principal)).all())
    cfg = mt.config(db)
    cat = mt.catalogo(db, todas=True)
    for c in cat:
        c["despachos"] = despachos.get(c["clave"], 0)
        c["principal_en"] = principales.get(c["clave"], 0)
        c["asuntos"] = asuntos.get(c["clave"], 0)  # conteo agregado, sin datos de ningún asunto
        c["detalle"] = mt.resumen(c["clave"], db=db)
        c["config"] = cfg[c["clave"]]
    return {"materias": cat, "despachos_que_eligieron": eligieron, "revisado": mt.REVISADO,
            "modulos": [{"clave": k, "nombre": v["nombre"]} for k, v in mt.modulos.MODULOS.items()],
            "puede_editar": a.rol == "superadministrador"}


class CambioEspecialidad(BaseModel):
    nombre: str | None = Field(None, max_length=120)
    descripcion: str | None = Field(None, max_length=500)
    habilitada: bool | None = None
    destacada: bool | None = None
    visible_home: bool | None = None
    orden: int | None = Field(None, ge=0, le=9999)
    modulos: list[str] | None = None
    tipos_expediente: list[str] | None = None
    documentos: list[str] | None = None
    checklist: list[str] | None = None
    fuentes: list[str] | None = None
    calculadoras: list[str] | None = None


@router.patch("/{clave}")
def editar(clave: str, d: CambioEspecialidad, request: Request, a: m.AdminPlataforma = Depends(superadmin),
           db: Session = Depends(get_db)):
    cambios = mt.guardar_config(db, clave, d.model_dump(exclude_none=True), a.email)
    if cambios:
        _registrar(db, a, "especialidad_cambiada", request, entidad="pl_especialidad", detalle={"clave": clave, "cambios": cambios})
    db.commit()
    return mt.config(db)[clave]
