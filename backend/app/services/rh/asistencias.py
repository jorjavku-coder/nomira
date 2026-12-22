"""Registro electrónico de asistencia (módulo «rh»).

Desde el 1 de enero de 2027 el patrón debe registrar electrónicamente la hora de inicio y fin de la jornada de cada
persona trabajadora y ponerlo a disposición de la autoridad (LFT art. 132, fr. XXXIV, reforma DOF 1-may-2026). La STPS
emitirá las disposiciones generales con el alcance y las excepciones; este módulo guarda lo que la ley ya pide.

Reglas:
- Una marca nunca se borra ni se edita. Corregir = anular (con motivo y quién) y, si hace falta, agregar una marca manual
  con su motivo. Todo queda en el Excel para la autoridad.
- No se guarda ubicación ni foto: solo la hora, quién marcó y desde dónde (portal del trabajador o captura de RH).
- Las horas de la semana se comparan con la jornada máxima del año (48 h en 2026, 46 en 2027, 44 en 2028, 42 en 2029 y
  40 en 2030) del motor de liquidaciones, para que la empresa vea hoy cómo le pegará cada reducción. Se cuenta el tiempo
  entre entrada y salida: si la comida se toma fuera del centro de trabajo, se marca salida y entrada (art. 64 LFT).
"""
from __future__ import annotations

import io
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from ... import models as m
from ..agenda.base import ZONA
from ..liquidacion.motor import jornada_legal

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
REPETIDA = timedelta(seconds=60)  # dos toques seguidos no hacen dos marcas
MAX_TURNO = timedelta(hours=24)  # una entrada sin salida en 24 h queda «sin salida»
ANIOS_REFORMA = (2027, 2028, 2029, 2030)


def ahora() -> datetime:
    return datetime.now(timezone.utc)


def local(dt: datetime) -> datetime:
    return dt.astimezone(ZONA)


def h2(x: float) -> str:
    return str(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def lunes_de(d: date) -> date:
    return d - timedelta(days=d.weekday())


def marcas(db: Session, empleado_ids: list[int], desde: datetime, hasta: datetime, con_anuladas: bool = False) -> list[m.RhAsistencia]:
    if not empleado_ids:
        return []
    q = select(m.RhAsistencia).where(m.RhAsistencia.empleado_id.in_(empleado_ids), m.RhAsistencia.momento >= desde,
                                     m.RhAsistencia.momento < hasta)
    if not con_anuladas:
        q = q.where(m.RhAsistencia.anulada.is_(False))
    return list(db.scalars(q.order_by(m.RhAsistencia.momento, m.RhAsistencia.id)))


def ultima(db: Session, empleado_id: int) -> m.RhAsistencia | None:
    return db.scalar(select(m.RhAsistencia).where(m.RhAsistencia.empleado_id == empleado_id, m.RhAsistencia.anulada.is_(False))
                     .order_by(m.RhAsistencia.momento.desc(), m.RhAsistencia.id.desc()).limit(1))


def siguiente_tipo(db: Session, empleado_id: int, cuando: datetime | None = None) -> str:
    """Toca «salida» si la última marca es una entrada de menos de 24 horas; si no, «entrada»."""
    u = ultima(db, empleado_id)
    cuando = cuando or ahora()
    return "salida" if u and u.tipo == "entrada" and cuando - u.momento < MAX_TURNO else "entrada"


def registrar(db: Session, e: m.RhEmpleado, tipo: str | None = None, momento: datetime | None = None, origen: str = "portal",
              usuario_id: int | None = None, motivo: str | None = None) -> m.RhAsistencia:
    momento = momento or ahora()
    tipo = tipo or siguiente_tipo(db, e.id, momento)
    if tipo not in ("entrada", "salida"):
        raise ValueError("Tipo de marca no válido.")
    if origen == "portal":
        u = ultima(db, e.id)
        if u and abs(momento - u.momento) < REPETIDA:
            raise ValueError("Ya quedó registrada hace un momento.")
    x = m.RhAsistencia(organizacion_id=e.organizacion_id, empresa_id=e.empresa_id, empleado_id=e.id, tipo=tipo, momento=momento,
                       origen=origen, registrado_por=usuario_id, motivo=(motivo or "").strip()[:300] or None)
    db.add(x)
    db.flush()
    return x


def turnos(lista: list[m.RhAsistencia]) -> list[dict]:
    """Empareja entrada → salida en orden. Cada turno cuenta para el día (hora local) en que empezó, así un turno de
    noche que cruza la medianoche no se parte."""
    res: list[dict] = []
    abierta: m.RhAsistencia | None = None
    for x in lista:
        if x.tipo == "entrada":
            if abierta is not None:
                res.append({"entrada": abierta, "salida": None})
            abierta = x
        else:
            if abierta is not None and x.momento - abierta.momento < MAX_TURNO:
                res.append({"entrada": abierta, "salida": x})
                abierta = None
            else:
                if abierta is not None:
                    res.append({"entrada": abierta, "salida": None})
                    abierta = None
                res.append({"entrada": None, "salida": x})
    if abierta is not None:
        res.append({"entrada": abierta, "salida": None})
    return res


def _dia(t: dict) -> date:
    return local((t["entrada"] or t["salida"]).momento).date()


def semana(db: Session, organizacion_id: int, empresa_id: int, lunes: date, ref: datetime | None = None) -> dict:
    ref = ref or ahora()
    lunes = lunes_de(lunes)
    dias = [lunes + timedelta(days=i) for i in range(7)]
    desde = datetime.combine(lunes, time(0), ZONA)
    hasta = desde + timedelta(days=7)
    emps = list(db.scalars(select(m.RhEmpleado).where(m.RhEmpleado.organizacion_id == organizacion_id, m.RhEmpleado.empresa_id == empresa_id,
                                                      m.RhEmpleado.estado == "activo").order_by(m.RhEmpleado.nombre)))
    # se lee un día antes y uno después para emparejar turnos que cruzan los bordes de la semana
    todas = marcas(db, [e.id for e in emps], desde - timedelta(days=1), hasta + timedelta(days=1))
    por_emp: dict[int, list] = {}
    for x in todas:
        por_emp.setdefault(x.empleado_id, []).append(x)
    anio = lunes.year if lunes.year == dias[-1].year else dias[-1].year
    maxima, dobles = jornada_legal(anio)
    filas = []
    for e in emps:
        ts = [t for t in turnos(por_emp.get(e.id, [])) if desde.date() <= _dia(t) < hasta.date()]
        por_dia = {d: {"fecha": d.isoformat(), "horas": 0.0, "turnos": [], "incompleto": False} for d in dias}
        for t in ts:
            dd = por_dia[_dia(t)]
            ent, sal = t["entrada"], t["salida"]
            if ent and sal:
                dd["horas"] += (sal.momento - ent.momento).total_seconds() / 3600
            elif not (ent and ref - ent.momento < MAX_TURNO):  # una entrada de hoy aún sin salida no es error
                dd["incompleto"] = True
            dd["turnos"].append({"entrada": local(ent.momento).strftime("%H:%M") if ent else None,
                                 "salida": local(sal.momento).strftime("%H:%M") if sal else None,
                                 "manual": any(x and x.origen == "manual" for x in (ent, sal))})
        total = sum(d["horas"] for d in por_dia.values())
        extra = max(0.0, total - maxima)
        filas.append({
            "id": e.id, "nombre": e.nombre, "puesto": e.puesto,
            "dias": [{**v, "horas": h2(v["horas"]), "mas_de_12": v["horas"] > 12} for v in por_dia.values()],
            "total": h2(total), "extra": h2(extra), "dobles": h2(min(extra, dobles)), "triples": h2(max(0.0, extra - dobles)),
            "incompletos": sum(1 for v in por_dia.values() if v["incompleto"]),
            "reforma": [{"anio": a, "maxima": jornada_legal(a)[0], "extra": h2(max(0.0, total - jornada_legal(a)[0]))} for a in ANIOS_REFORMA],
        })
    return {"lunes": lunes.isoformat(), "dias": [{"fecha": d.isoformat(), "nombre": DIAS[i]} for i, d in enumerate(dias)],
            "anio": anio, "jornada_maxima": maxima, "dobles_max": dobles, "empleados": filas,
            "con_marcas": sum(1 for f in filas if float(f["total"]) > 0 or f["incompletos"]),
            "reforma": [{"anio": a, "maxima": jornada_legal(a)[0]} for a in ANIOS_REFORMA]}


def marca_dict(x: m.RhAsistencia, nombres: dict | None = None) -> dict:
    lo = local(x.momento)
    return {"id": x.id, "empleado_id": x.empleado_id, "tipo": x.tipo, "fecha": lo.date().isoformat(), "hora": lo.strftime("%H:%M"),
            "momento": x.momento.isoformat(), "origen": x.origen, "motivo": x.motivo, "registrado_por": (nombres or {}).get(x.registrado_por),
            "anulada": x.anulada, "anulada_motivo": x.anulada_motivo, "anulada_por": (nombres or {}).get(x.anulada_por)}


def excel(db: Session, organizacion_id: int, empresa: m.RhEmpresa, desde: date, hasta: date) -> bytes:
    """Todas las marcas del periodo, también las anuladas, para entregarlas a la autoridad si las pide."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    emps = {e.id: e for e in db.scalars(select(m.RhEmpleado).where(m.RhEmpleado.organizacion_id == organizacion_id,
                                                                   m.RhEmpleado.empresa_id == empresa.id))}
    ini = datetime.combine(desde, time(0), ZONA)
    fin = datetime.combine(hasta + timedelta(days=1), time(0), ZONA)
    lista = marcas(db, list(emps), ini, fin, con_anuladas=True)
    usuarios = {u.id: u.nombre for u in db.scalars(select(m.Usuario).where(m.Usuario.organizacion_id == organizacion_id))}
    wb = Workbook()
    ws = wb.active
    ws.title = "Marcas"
    ws.append([f"Registro electrónico de jornada — {empresa.nombre}"])
    ws.append([f"Del {desde.strftime('%d/%m/%Y')} al {hasta.strftime('%d/%m/%Y')} · hora del centro de México · art. 132, fr. XXXIV LFT"])
    ws.append([])
    enc = ["Trabajador", "RFC", "Fecha", "Día", "Hora", "Marca", "Origen", "Registró", "Motivo", "Estado", "Motivo de anulación", "Anuló"]
    ws.append(enc)
    for c in ws[4]:
        c.font = Font(bold=True)
    for x in lista:
        e, lo = emps.get(x.empleado_id), local(x.momento)
        ws.append([e.nombre if e else "", e.rfc if e else "", lo.strftime("%d/%m/%Y"), DIAS[lo.weekday()], lo.strftime("%H:%M"),
                   x.tipo.capitalize(), "Portal del trabajador" if x.origen == "portal" else "Captura de RH",
                   usuarios.get(x.registrado_por, ""), x.motivo or "", "Anulada" if x.anulada else "Válida",
                   x.anulada_motivo or "", usuarios.get(x.anulada_por, "")])
    ws.column_dimensions["A"].width = 32
    for col in "BCDEFGHIJKL":
        ws.column_dimensions[col].width = 16
    ws.freeze_panes = "A5"
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
