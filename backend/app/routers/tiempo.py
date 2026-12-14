"""Registro de horas (incluido en todos los planes, junto con Clientes y cobranza).

- Cronómetro en el servidor: se inicia en la computadora y se detiene desde el celular; sigue aunque se cierre la
  pestaña. Cada usuario tiene a lo más un cronómetro corriendo (iniciar otro detiene el anterior).
- Captura manual (fecha + minutos) para lo que no se cronometró.
- Las horas facturables y con tarifa se convierten en un honorario del cliente (cr_cargos) en un clic; desde ahí siguen
  el flujo normal de cobranza (pagos, recibos, liga de pago, factura). Lo ya cobrado no se edita ni se borra.

Ver: el administrador ve las de todo el despacho; los demás, solo las suyas. Capturar: administrador y analista."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, condecimal
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import ajustes
from ..db import get_db
from ..deps import auditar, puede_editar, usuario_actual
from ..services.agenda.base import hoy
from ..services.clientes import base as cb

router = APIRouter(prefix="/api/tiempo", tags=["Registro de horas"])
Tarifa = condecimal(ge=0, max_digits=12, decimal_places=2)
MAX_MINUTOS = 24 * 60
CENTAVO = Decimal("0.01")


def _zona() -> ZoneInfo:
    return ZoneInfo(ajustes().zona_horaria)


def minutos_corriendo(r: m.TmRegistro, ahora: datetime | None = None) -> int:
    if r.fin is not None:
        return r.minutos
    ahora = ahora or datetime.now(timezone.utc)
    return max(0, int((ahora - r.inicio).total_seconds() // 60))


def importe(r: m.TmRegistro) -> Decimal:
    if not r.facturable or not r.tarifa_hora:
        return Decimal("0")
    return (Decimal(r.minutos) / Decimal(60) * r.tarifa_hora).quantize(CENTAVO, ROUND_HALF_UP)


def duracion(minutos: int) -> str:
    h, mi = divmod(int(minutos), 60)
    return f"{h} h {mi:02d} min" if h else f"{mi} min"


def r_dict(r: m.TmRegistro, nombres: dict, asuntos: dict, clientes: dict) -> dict:
    corriendo = r.fin is None
    return {"id": r.id, "usuario_id": r.usuario_id, "usuario": nombres.get(r.usuario_id), "asunto_id": r.asunto_id,
            "asunto": asuntos.get(r.asunto_id), "cliente_id": r.cliente_id, "cliente": clientes.get(r.cliente_id),
            "descripcion": r.descripcion, "inicio": r.inicio.isoformat(), "fin": r.fin.isoformat() if r.fin else None,
            "fecha": r.inicio.astimezone(_zona()).date().isoformat(), "corriendo": corriendo,
            "minutos": minutos_corriendo(r), "tarifa_hora": str(r.tarifa_hora) if r.tarifa_hora is not None else None,
            "facturable": r.facturable, "importe": None if corriendo else str(importe(r)), "cargo_id": r.cargo_id,
            "cobrado": r.cargo_id is not None}


def _catalogos(db: Session, org: int, regs: list[m.TmRegistro]) -> tuple[dict, dict, dict]:
    nombres = dict(db.execute(select(m.Usuario.id, m.Usuario.nombre).where(m.Usuario.organizacion_id == org)).all())
    a_ids = {r.asunto_id for r in regs if r.asunto_id}
    c_ids = {r.cliente_id for r in regs if r.cliente_id}
    asuntos = dict(db.execute(select(m.AgAsunto.id, m.AgAsunto.titulo).where(m.AgAsunto.id.in_(a_ids))).all()) if a_ids else {}
    clientes = dict(db.execute(select(m.CrCliente.id, m.CrCliente.nombre).where(m.CrCliente.id.in_(c_ids))).all()) if c_ids else {}
    return nombres, asuntos, clientes


def _dicts(db: Session, org: int, regs: list[m.TmRegistro]) -> list[dict]:
    n, a, c = _catalogos(db, org, regs)
    return [r_dict(r, n, a, c) for r in regs]


def _propio(db: Session, rid: int, u: m.Usuario) -> m.TmRegistro:
    r = db.get(m.TmRegistro, rid)
    if not r or r.organizacion_id != u.organizacion_id or (u.rol != "administrador" and r.usuario_id != u.id):
        raise HTTPException(404, "Registro no encontrado.")
    return r


def _ligar(db: Session, u: m.Usuario, asunto_id: int | None, cliente_id: int | None) -> tuple[int | None, int | None]:
    """Valida asunto y cliente del despacho. Sin cliente, toma el del asunto."""
    if asunto_id:
        a = db.get(m.AgAsunto, asunto_id)
        if not a or a.organizacion_id != u.organizacion_id:
            raise HTTPException(422, "Ese asunto no es de su despacho.")
        cliente_id = cliente_id or a.cr_cliente_id
    if cliente_id and not cb.de_org(db, cliente_id, u.organizacion_id):
        raise HTTPException(422, "Ese cliente no es de su despacho.")
    return asunto_id or None, cliente_id or None


def _ultima_tarifa(db: Session, u: m.Usuario) -> Decimal | None:
    return db.scalar(select(m.TmRegistro.tarifa_hora).where(m.TmRegistro.organizacion_id == u.organizacion_id, m.TmRegistro.usuario_id == u.id,
                                                            m.TmRegistro.tarifa_hora.is_not(None)).order_by(m.TmRegistro.id.desc()).limit(1))


def _detener(r: m.TmRegistro, ahora: datetime | None = None) -> None:
    ahora = ahora or datetime.now(timezone.utc)
    r.minutos = min(MAX_MINUTOS, minutos_corriendo(r, ahora))
    r.fin = ahora


# ------------------------------------------------------------------ consulta

@router.get("")
def listar(desde: date | None = None, hasta: date | None = None, usuario_id: int | None = None, asunto_id: int | None = None,
           cliente_id: int | None = None, pendientes: bool = False, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    """Registros del periodo (por omisión, los últimos 30 días) con totales."""
    hasta = hasta or hoy()
    desde = desde or hasta - timedelta(days=30)
    if desde > hasta:
        raise HTTPException(422, "La fecha inicial es posterior a la final.")
    z = _zona()
    q = select(m.TmRegistro).where(m.TmRegistro.organizacion_id == u.organizacion_id,
                                   m.TmRegistro.inicio >= datetime.combine(desde, time.min, z),
                                   m.TmRegistro.inicio < datetime.combine(hasta + timedelta(days=1), time.min, z))
    if u.rol != "administrador":
        q = q.where(m.TmRegistro.usuario_id == u.id)
    elif usuario_id:
        q = q.where(m.TmRegistro.usuario_id == usuario_id)
    if asunto_id:
        q = q.where(m.TmRegistro.asunto_id == asunto_id)
    if cliente_id:
        q = q.where(m.TmRegistro.cliente_id == cliente_id)
    if pendientes:
        q = q.where(m.TmRegistro.cargo_id.is_(None), m.TmRegistro.facturable.is_(True), m.TmRegistro.fin.is_not(None))
    regs = list(db.scalars(q.order_by(m.TmRegistro.inicio.desc(), m.TmRegistro.id.desc()).limit(1000)))
    items = _dicts(db, u.organizacion_id, regs)
    cerrados = [r for r in regs if r.fin is not None]
    sin_cobrar = [r for r in cerrados if r.facturable and r.cargo_id is None]
    return {"desde": desde.isoformat(), "hasta": hasta.isoformat(), "registros": items,
            "totales": {"minutos": sum(r.minutos for r in cerrados), "minutos_facturables": sum(r.minutos for r in cerrados if r.facturable),
                        "minutos_sin_cobrar": sum(r.minutos for r in sin_cobrar),
                        "importe_sin_cobrar": str(sum((importe(r) for r in sin_cobrar), Decimal("0")))},
            "ve_todo": u.rol == "administrador"}


@router.get("/activo")
def activo(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    """El cronómetro que el usuario tiene corriendo (o null) y su última tarifa, para precargar el formulario."""
    r = db.scalar(select(m.TmRegistro).where(m.TmRegistro.organizacion_id == u.organizacion_id, m.TmRegistro.usuario_id == u.id,
                                             m.TmRegistro.fin.is_(None)).order_by(m.TmRegistro.id.desc()).limit(1))
    t = _ultima_tarifa(db, u)
    return {"activo": _dicts(db, u.organizacion_id, [r])[0] if r else None, "ultima_tarifa": str(t) if t is not None else None,
            "servidor": datetime.now(timezone.utc).isoformat()}


# ------------------------------------------------------------------ cronómetro

class IniciarIn(BaseModel):
    descripcion: str = Field(min_length=2, max_length=300)
    asunto_id: int | None = None
    cliente_id: int | None = None
    tarifa_hora: Tarifa | None = None
    facturable: bool = True


@router.post("/iniciar", status_code=201)
def iniciar(d: IniciarIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    asunto_id, cliente_id = _ligar(db, u, d.asunto_id, d.cliente_id)
    ahora = datetime.now(timezone.utc)
    for viejo in db.scalars(select(m.TmRegistro).where(m.TmRegistro.organizacion_id == u.organizacion_id, m.TmRegistro.usuario_id == u.id,
                                                       m.TmRegistro.fin.is_(None))):
        _detener(viejo, ahora)
    r = m.TmRegistro(organizacion_id=u.organizacion_id, usuario_id=u.id, asunto_id=asunto_id, cliente_id=cliente_id,
                     descripcion=d.descripcion.strip(), inicio=ahora, tarifa_hora=d.tarifa_hora, facturable=d.facturable)
    db.add(r)
    db.flush()
    auditar(db, u, "tiempo_iniciado", "tm_registro", r.id, None, request)
    db.commit()
    return _dicts(db, u.organizacion_id, [r])[0]


@router.post("/{rid}/detener")
def detener(rid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    r = _propio(db, rid, u)
    if r.fin is None:
        _detener(r)
        auditar(db, u, "tiempo_detenido", "tm_registro", r.id, {"minutos": r.minutos}, request)
        db.commit()
    return _dicts(db, u.organizacion_id, [r])[0]


# ------------------------------------------------------------------ captura manual y edición

class ManualIn(BaseModel):
    descripcion: str = Field(min_length=2, max_length=300)
    fecha: date
    minutos: int = Field(ge=1, le=MAX_MINUTOS)
    asunto_id: int | None = None
    cliente_id: int | None = None
    tarifa_hora: Tarifa | None = None
    facturable: bool = True


@router.post("", status_code=201)
def capturar(d: ManualIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    if d.fecha > hoy():
        raise HTTPException(422, "No se puede registrar tiempo en una fecha futura.")
    asunto_id, cliente_id = _ligar(db, u, d.asunto_id, d.cliente_id)
    inicio = datetime.combine(d.fecha, time(9, 0), _zona()).astimezone(timezone.utc)
    r = m.TmRegistro(organizacion_id=u.organizacion_id, usuario_id=u.id, asunto_id=asunto_id, cliente_id=cliente_id,
                     descripcion=d.descripcion.strip(), inicio=inicio, fin=inicio + timedelta(minutes=d.minutos), minutos=d.minutos,
                     tarifa_hora=d.tarifa_hora, facturable=d.facturable)
    db.add(r)
    db.flush()
    auditar(db, u, "tiempo_capturado", "tm_registro", r.id, {"minutos": d.minutos}, request)
    db.commit()
    return _dicts(db, u.organizacion_id, [r])[0]


class EditarIn(BaseModel):
    descripcion: str = Field(min_length=2, max_length=300)
    minutos: int | None = Field(None, ge=1, le=MAX_MINUTOS)
    asunto_id: int | None = None
    cliente_id: int | None = None
    tarifa_hora: Tarifa | None = None
    facturable: bool = True


@router.put("/{rid}")
def editar(rid: int, d: EditarIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    r = _propio(db, rid, u)
    if r.cargo_id:
        raise HTTPException(409, "Este tiempo ya se cobró: cancele el honorario en Clientes si necesita corregirlo.")
    r.asunto_id, r.cliente_id = _ligar(db, u, d.asunto_id, d.cliente_id)
    r.descripcion, r.tarifa_hora, r.facturable = d.descripcion.strip(), d.tarifa_hora, d.facturable
    if d.minutos and r.fin is not None:
        r.minutos = d.minutos
        r.fin = r.inicio + timedelta(minutes=d.minutos)
    auditar(db, u, "tiempo_editado", "tm_registro", r.id, None, request)
    db.commit()
    return _dicts(db, u.organizacion_id, [r])[0]


@router.delete("/{rid}")
def borrar(rid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    r = _propio(db, rid, u)
    if r.cargo_id:
        raise HTTPException(409, "Este tiempo ya se cobró y no se puede borrar.")
    auditar(db, u, "tiempo_borrado", "tm_registro", r.id, {"minutos": r.minutos, "descripcion": r.descripcion[:80]}, request)
    db.delete(r)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ cobrar

class CobrarIn(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)
    concepto: str | None = Field(None, max_length=200)
    vence: date | None = None


@router.post("/cobrar", status_code=201)
def cobrar(d: CobrarIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    """Convierte horas terminadas, facturables y con tarifa de UN cliente en un honorario de su cuenta."""
    regs = list(db.scalars(select(m.TmRegistro).where(m.TmRegistro.id.in_(set(d.ids)), m.TmRegistro.organizacion_id == u.organizacion_id)
                           .with_for_update()))
    if len(regs) != len(set(d.ids)):
        raise HTTPException(404, "Algún registro no existe.")
    if u.rol != "administrador" and any(r.usuario_id != u.id for r in regs):
        raise HTTPException(404, "Algún registro no existe.")
    if any(r.cargo_id for r in regs):
        raise HTTPException(409, "Algún registro ya se cobró.")
    if any(r.fin is None for r in regs):
        raise HTTPException(409, "Detenga el cronómetro antes de cobrar ese tiempo.")
    if any(not r.facturable for r in regs):
        raise HTTPException(422, "Hay registros marcados como no facturables.")
    if any(not r.tarifa_hora for r in regs):
        raise HTTPException(422, "Ponga la tarifa por hora a todos los registros antes de cobrarlos.")
    clientes = {r.cliente_id for r in regs}
    if None in clientes:
        raise HTTPException(422, "Todos los registros deben tener cliente (directo o por su asunto).")
    if len(clientes) != 1:
        raise HTTPException(422, "Cobre por separado el tiempo de cada cliente.")
    c = cb.de_org(db, clientes.pop(), u.organizacion_id)
    if not c:
        raise HTTPException(422, "Cliente no encontrado.")
    total = sum((importe(r) for r in regs), Decimal("0"))
    if total <= 0:
        raise HTTPException(422, "El importe a cobrar es cero.")
    minutos = sum(r.minutos for r in regs)
    z = _zona()
    fechas = sorted(r.inicio.astimezone(z).date() for r in regs)
    rango = f"{fechas[0]:%d/%m/%Y}" + (f" al {fechas[-1]:%d/%m/%Y}" if fechas[-1] != fechas[0] else "")
    concepto = (d.concepto or "").strip() or f"Honorarios por {duracion(minutos)} de trabajo ({rango})"
    rel = None
    asuntos = {r.asunto_id for r in regs}
    if len(asuntos) == 1 and None not in asuntos:
        a = db.get(m.AgAsunto, next(iter(asuntos)))
        if a and a.cr_cliente_id == c.id:
            rel = {"modulo": "agenda", "id": a.id, "titulo": a.titulo, "ruta": f"/agenda/asuntos/{a.id}"}
    hecho = hoy()
    g = m.CrCargo(organizacion_id=u.organizacion_id, cliente_id=c.id, concepto=concepto[:250], monto=total, fecha=hecho,
                  vence=d.vence or hecho + timedelta(days=15), relacionado=rel, creado_por_id=u.id)
    db.add(g)
    db.flush()
    for r in regs:
        r.cargo_id = g.id
    auditar(db, u, "tiempo_cobrado", "cr_cliente", c.id, {"registros": len(regs), "cargo_id": g.id}, request)
    db.commit()
    return {"cargo_id": g.id, "cliente_id": c.id, "monto": str(total), "concepto": g.concepto, "minutos": minutos}
