"""Calendario de cumplimiento (módulo «rh»): perfil de la empresa, obligaciones con fecha, evidencias y avisos."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..deps import auditar, puede_editar, usuario_actual
from ..services.rh import base as rb
from ..services.rh import cumplimiento as cu

router = APIRouter(prefix="/api/rh/cumplimiento", tags=["Calendario de cumplimiento"])


def _hoy() -> date:
    from ..services import suscripciones as sus
    return sus.hoy()


def _empresa(db: Session, eid: int | None, u: m.Usuario) -> m.RhEmpresa:
    if eid is None:
        x = rb.empresa_propia(db, db.get(m.Organizacion, u.organizacion_id))
        db.flush()
        return x
    x = db.get(m.RhEmpresa, eid)
    if not x or x.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "Empresa no encontrada.")
    return x


def _tarea(db: Session, tid: int, u: m.Usuario) -> m.CuTarea:
    t = db.get(m.CuTarea, tid)
    if not t or t.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "Obligación no encontrada.")
    return t


def tarea_dict(db: Session, t: m.CuTarea, ref: date, evid: list | None = None, usuarios: dict | None = None) -> dict:
    return {"id": t.id, "clave": t.clave, "periodo": t.periodo, "titulo": t.titulo, "vence": t.vence.isoformat(),
            "dias": (t.vence - ref).days, "estado": cu.estado_visible(t, ref), "responsable_id": t.responsable_id,
            "responsable": (usuarios or {}).get(t.responsable_id), "cumplida_en": t.cumplida_en.isoformat() if t.cumplida_en else None,
            "nota": t.nota, **cu.info(t.clave, db),
            "evidencias": [{"id": e.id, "nombre": e.nombre, "tamano": e.tamano, "creado_en": e.creado_en.isoformat() if e.creado_en else None}
                           for e in (evid or [])]}


def _perfil_dict(p: cu.Perfil, f: m.CuPerfil | None, contados: int) -> dict:
    return {"trabajadores": p.trabajadores, "trabajadores_capturados": f.trabajadores if f else None, "trabajadores_rh": contados,
            "tipo_persona": p.tipo_persona, "servicios_especializados": p.servicios_especializados,
            "repse_fecha": p.repse_fecha.isoformat() if p.repse_fecha else None,
            "nom035_ultima": p.nom035_ultima.isoformat() if p.nom035_ultima else None, "configurado": f is not None}


@router.get("")
def calendario(empresa: int | None = None, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    ref = _hoy()
    emp = _empresa(db, empresa, u)
    cu.sincronizar(db, emp, ref)
    db.commit()
    p, f = cu.perfil(db, emp)
    tareas = list(db.scalars(select(m.CuTarea).where(m.CuTarea.empresa_id == emp.id).order_by(m.CuTarea.vence, m.CuTarea.id)))
    evid: dict[int, list] = {}
    if tareas:
        for e in db.scalars(select(m.CuEvidencia).where(m.CuEvidencia.tarea_id.in_([t.id for t in tareas])).order_by(m.CuEvidencia.id)):
            evid.setdefault(e.tarea_id, []).append(e)
    equipo = list(db.scalars(select(m.Usuario).where(m.Usuario.organizacion_id == u.organizacion_id, m.Usuario.activo.is_(True)).order_by(m.Usuario.nombre)))
    nombres = {x.id: x.nombre for x in equipo}
    lista = [tarea_dict(db, t, ref, evid.get(t.id), nombres) for t in tareas]
    resumen = {k: sum(1 for x in lista if x["estado"] == k) for k in ("vencida", "revisar", "por_vencer", "pendiente", "cumplida", "no_aplica")}
    empresas = list(db.scalars(select(m.RhEmpresa).where(m.RhEmpresa.organizacion_id == u.organizacion_id, m.RhEmpresa.activa.is_(True))
                               .order_by(m.RhEmpresa.propia.desc(), m.RhEmpresa.nombre)))
    return {"hoy": ref.isoformat(), "revisado": cu.REVISADO, "puede_editar": u.rol in ("administrador", "analista"),
            "empresa": {"id": emp.id, "nombre": emp.nombre, "propia": emp.propia},
            "empresas": [{"id": x.id, "nombre": x.nombre, "propia": x.propia} for x in empresas],
            "perfil": _perfil_dict(p, f, cu.contar_trabajadores(db, emp.id)), "aplicables": cu.aplicables(p),
            "tareas": lista, "resumen": resumen, "equipo": [{"id": x.id, "nombre": x.nombre} for x in equipo],
            "repeticiones": cu.REPETICIONES}


class PerfilIn(BaseModel):
    trabajadores: int | None = Field(None, ge=0, le=1_000_000)
    tipo_persona: str = Field("moral", pattern="^(moral|fisica)$")
    servicios_especializados: bool = False
    repse_fecha: date | None = None
    nom035_ultima: date | None = None


@router.put("/perfil/{eid}")
def guardar_perfil(eid: int, d: PerfilIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    emp = _empresa(db, eid, u)
    ref = _hoy()
    for campo in ("repse_fecha", "nom035_ultima"):
        v = getattr(d, campo)
        if v and (v > ref or v.year < 2000):
            raise HTTPException(422, "Revise la fecha: no puede ser futura.")
    f = db.get(m.CuPerfil, emp.id) or m.CuPerfil(empresa_id=emp.id, organizacion_id=emp.organizacion_id)
    f.trabajadores, f.tipo_persona, f.servicios_especializados = d.trabajadores, d.tipo_persona, d.servicios_especializados
    f.repse_fecha = d.repse_fecha if d.servicios_especializados else None
    f.nom035_ultima, f.actualizado_en = d.nom035_ultima, m.ahora()
    db.add(f)
    db.flush()
    cu.sincronizar(db, emp, ref)
    auditar(db, u, "cumplimiento_perfil", "rh_empresa", emp.id, {"accion": "editar"}, request)
    db.commit()
    return {"ok": True}


class TareaIn(BaseModel):
    estado: str | None = Field(None, pattern="^(pendiente|cumplida|no_aplica)$")
    cumplida_en: date | None = None
    responsable_id: int | None = None
    quitar_responsable: bool = False
    nota: str | None = Field(None, max_length=4000)


@router.put("/tareas/{tid}")
def editar_tarea(tid: int, d: TareaIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    t = _tarea(db, tid, u)
    ref = _hoy()
    if d.responsable_id is not None:
        r = db.get(m.Usuario, d.responsable_id)
        if not r or r.organizacion_id != u.organizacion_id or not r.activo:
            raise HTTPException(422, "Elija a una persona de su equipo.")
        t.responsable_id = r.id
    if d.quitar_responsable:
        t.responsable_id = None
    if d.nota is not None:
        t.nota = d.nota.strip() or None
    if d.estado:
        if d.estado == "cumplida":
            c = d.cumplida_en or ref
            if c > ref:
                raise HTTPException(422, "La fecha de cumplimiento no puede ser futura.")
            t.cumplida_en = c
        else:
            t.cumplida_en = None
        t.estado = d.estado
    db.flush()
    cu.sincronizar(db, db.get(m.RhEmpresa, t.empresa_id), ref)  # p. ej. la siguiente evaluación de la NOM-035
    auditar(db, u, "cumplimiento_tarea", "cu_tarea", t.id, {"estado": t.estado}, request)
    db.commit()
    return {"ok": True}


@router.post("/tareas/{tid}/evidencias", status_code=201)
async def subir_evidencia(tid: int, request: Request, archivo: UploadFile = File(...), u: m.Usuario = Depends(puede_editar),
                          db: Session = Depends(get_db)):
    t = _tarea(db, tid, u)
    n = db.query(m.CuEvidencia).filter(m.CuEvidencia.tarea_id == t.id).count()
    if n >= 20:
        raise HTTPException(422, "Esta obligación ya tiene 20 archivos.")
    contenido = await archivo.read(rb.MAX_ARCHIVO + 1)
    try:
        rel, nombre = rb.guardar_archivo(t.organizacion_id, f"cumplimiento/{t.id}", archivo.filename or "", contenido)
    except ValueError as e:
        raise HTTPException(422, str(e))
    e = m.CuEvidencia(organizacion_id=t.organizacion_id, tarea_id=t.id, archivo=rel, nombre=nombre, tamano=len(contenido), subido_por=u.id)
    db.add(e)
    db.flush()
    auditar(db, u, "cumplimiento_evidencia", "cu_tarea", t.id, {"accion": "subir"}, request)
    db.commit()
    return {"id": e.id, "nombre": e.nombre}


def _evidencia(db: Session, eid: int, u: m.Usuario) -> m.CuEvidencia:
    e = db.get(m.CuEvidencia, eid)
    if not e or e.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "Archivo no encontrado.")
    return e


@router.get("/evidencias/{eid}")
def ver_evidencia(eid: int, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    e = _evidencia(db, eid, u)
    p = rb.ruta(e.archivo)
    if not p.exists():
        raise HTTPException(404, "No se encontró el archivo.")
    return FileResponse(p, media_type=rb.MIME.get(p.suffix, "application/octet-stream"), filename=e.nombre, content_disposition_type="inline")


@router.delete("/evidencias/{eid}")
def borrar_evidencia(eid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    e = _evidencia(db, eid, u)
    p = rb.ruta(e.archivo)
    tid = e.tarea_id
    db.delete(e)
    auditar(db, u, "cumplimiento_evidencia", "cu_tarea", tid, {"accion": "borrar"}, request)
    db.commit()
    try:
        p.unlink(missing_ok=True)
    except OSError:
        pass
    return {"ok": True}


class PropiaIn(BaseModel):
    empresa_id: int
    titulo: str = Field(min_length=3, max_length=200)
    descripcion: str | None = Field(None, max_length=2000)
    repeticion: str = Field("unica", pattern="^(unica|mensual|trimestral|anual)$")
    primera_fecha: date


@router.post("/propias", status_code=201)
def crear_propia(d: PropiaIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    emp = _empresa(db, d.empresa_id, u)
    if db.query(m.CuPropia).filter(m.CuPropia.empresa_id == emp.id, m.CuPropia.activa.is_(True)).count() >= 100:
        raise HTTPException(422, "Esta empresa ya tiene 100 obligaciones propias.")
    x = m.CuPropia(organizacion_id=emp.organizacion_id, empresa_id=emp.id, titulo=d.titulo.strip(),
                   descripcion=(d.descripcion or "").strip() or None, repeticion=d.repeticion, primera_fecha=d.primera_fecha)
    db.add(x)
    db.flush()
    cu.sincronizar(db, emp, _hoy())
    auditar(db, u, "cumplimiento_propia", "rh_empresa", emp.id, {"accion": "crear"}, request)
    db.commit()
    return {"id": x.id}


@router.delete("/propias/{pid}")
def quitar_propia(pid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    """Deja de generar fechas nuevas. Las ya cumplidas o con evidencia se conservan."""
    x = db.get(m.CuPropia, pid)
    if not x or x.organizacion_id != u.organizacion_id:
        raise HTTPException(404, "Obligación no encontrada.")
    x.activa = False
    db.flush()
    cu.sincronizar(db, db.get(m.RhEmpresa, x.empresa_id), _hoy())
    auditar(db, u, "cumplimiento_propia", "rh_empresa", x.empresa_id, {"accion": "quitar"}, request)
    db.commit()
    return {"ok": True}
