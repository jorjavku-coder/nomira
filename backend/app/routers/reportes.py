"""Reportes del despacho para el socio (solo administrador): cuánto se cobró, quién debe, qué materias y qué clientes
dejan más, y las horas de cada abogado. Todo se calcula al momento con los datos del propio despacho (Clientes y
cobranza, Asuntos y Registro de horas); nada se guarda aparte. Se puede bajar en Excel."""
from __future__ import annotations

import io
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import ajustes
from ..db import get_db
from ..deps import solo_admin
from ..services.agenda.base import MATERIAS, hoy
from ..services.clientes import base as cb
from .tiempo import importe

router = APIRouter(prefix="/api/reportes", tags=["Reportes del despacho"])
CERO = Decimal("0")
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _s(v: Decimal) -> str:
    return str(v.quantize(Decimal("0.01")))


def _inicio_mes(d: date, atras: int = 0) -> date:
    total = d.year * 12 + d.month - 1 - atras
    return date(total // 12, total % 12 + 1, 1)


def calcular(db: Session, org: int, desde: date, hasta: date) -> dict:
    ref = hoy()
    z = ZoneInfo(ajustes().zona_horaria)
    clientes = dict(db.execute(select(m.CrCliente.id, m.CrCliente.nombre).where(m.CrCliente.organizacion_id == org)).all())
    usuarios = dict(db.execute(select(m.Usuario.id, m.Usuario.nombre).where(m.Usuario.organizacion_id == org, m.Usuario.activo.is_(True))).all())
    asuntos = list(db.scalars(select(m.AgAsunto).where(m.AgAsunto.organizacion_id == org)))
    materia_de = {a.id: a.materia for a in asuntos}
    cargos = {c.id: c for c in db.scalars(select(m.CrCargo).where(m.CrCargo.organizacion_id == org))}
    pagos = [p for p in db.scalars(select(m.CrPago).where(m.CrPago.organizacion_id == org)) if p.cancelado_en is None]

    # --- cobranza del periodo
    en_periodo = [p for p in pagos if desde <= p.fecha <= hasta]
    cobrado = sum((p.monto for p in en_periodo), CERO)
    honorarios = sum((c.monto for c in cargos.values() if c.cancelado_en is None and desde <= c.fecha <= hasta), CERO)
    cuentas = cb.cuentas_org(db, org, ref)
    vencido = sum((c.vencido for c in cuentas.values()), CERO)
    por_vencer = sum((c.por_vencer for c in cuentas.values()), CERO)

    # --- por cliente
    cob_cli: dict[int, Decimal] = defaultdict(lambda: CERO)
    for p in en_periodo:
        cob_cli[p.cliente_id] += p.monto
    ids = set(cob_cli) | {cid for cid, c in cuentas.items() if c.vencido > 0 or c.por_vencer > 0}
    por_cliente = sorted(({"cliente_id": cid, "cliente": clientes.get(cid, "—"), "cobrado": _s(cob_cli[cid]),
                           "por_cobrar": _s(cuentas[cid].vencido + cuentas[cid].por_vencer) if cid in cuentas else "0.00",
                           "vencido": _s(cuentas[cid].vencido) if cid in cuentas else "0.00"} for cid in ids),
                         key=lambda x: (-Decimal(x["cobrado"]), -Decimal(x["por_cobrar"])))[:100]

    # --- por materia: lo cobrado a honorarios ligados a un asunto; lo demás, «Sin asunto ligado»
    cob_mat: dict[str, Decimal] = defaultdict(lambda: CERO)
    for p in en_periodo:
        g = cargos.get(p.cargo_id) if p.cargo_id else None
        rel = (g.relacionado or {}) if g else {}
        mat = materia_de.get(int(rel.get("id") or 0)) if rel.get("modulo") == "agenda" else None
        cob_mat[mat or ""] += p.monto
    activos_mat: dict[str, int] = defaultdict(int)
    for a in asuntos:
        if a.estado == "activo":
            activos_mat[a.materia] += 1
    claves = sorted(set(cob_mat) | set(activos_mat), key=lambda k: (-cob_mat.get(k, CERO), -activos_mat.get(k, 0), k))
    por_materia = [{"materia": k, "nombre": MATERIAS.get(k, k.capitalize()) if k else "Sin asunto ligado",
                    "asuntos_activos": activos_mat.get(k, 0), "cobrado": _s(cob_mat.get(k, CERO))} for k in claves]

    # --- por abogado (horas del periodo y asuntos a su cargo)
    regs = list(db.scalars(select(m.TmRegistro).where(
        m.TmRegistro.organizacion_id == org, m.TmRegistro.fin.is_not(None),
        m.TmRegistro.inicio >= datetime.combine(desde, time.min, z), m.TmRegistro.inicio < datetime.combine(hasta + timedelta(days=1), time.min, z))))
    h: dict[int, dict] = defaultdict(lambda: {"minutos": 0, "facturables": 0, "importe": CERO, "cobrado": CERO})
    for r in regs:
        x = h[r.usuario_id]
        x["minutos"] += r.minutos
        if r.facturable:
            x["facturables"] += r.minutos
            x["importe"] += importe(r)
            if r.cargo_id:
                x["cobrado"] += importe(r)
    resp: dict[int, int] = defaultdict(int)
    for a in asuntos:
        if a.estado == "activo" and a.responsable_id:
            resp[a.responsable_id] += 1
    por_abogado = sorted(({"usuario_id": uid, "nombre": usuarios.get(uid, "Usuario dado de baja"), "minutos": h[uid]["minutos"],
                           "minutos_facturables": h[uid]["facturables"], "importe_horas": _s(h[uid]["importe"]),
                           "importe_cobrado": _s(h[uid]["cobrado"]), "asuntos_activos": resp.get(uid, 0)}
                          for uid in set(usuarios) | set(h) | set(resp)), key=lambda x: (-x["minutos"], -x["asuntos_activos"], x["nombre"]))

    # --- últimos 6 meses (cobrado y honorarios registrados por mes)
    meses = []
    for i in range(5, -1, -1):
        ini = _inicio_mes(ref, i)
        fin = _inicio_mes(ref, i - 1) - timedelta(days=1)
        meses.append({"mes": f"{MESES[ini.month - 1]} {ini.year}", "inicio": ini.isoformat(),
                      "cobrado": _s(sum((p.monto for p in pagos if ini <= p.fecha <= fin), CERO)),
                      "honorarios": _s(sum((c.monto for c in cargos.values() if c.cancelado_en is None and ini <= c.fecha <= fin), CERO))})

    sin_cobrar = [r for r in db.scalars(select(m.TmRegistro).where(m.TmRegistro.organizacion_id == org, m.TmRegistro.fin.is_not(None),
                                                                 m.TmRegistro.facturable.is_(True), m.TmRegistro.cargo_id.is_(None)))]
    return {"desde": desde.isoformat(), "hasta": hasta.isoformat(),
            "resumen": {"cobrado": _s(cobrado), "honorarios_registrados": _s(honorarios), "por_cobrar": _s(vencido + por_vencer),
                        "vencido": _s(vencido), "clientes_con_adeudo": sum(1 for c in cuentas.values() if c.vencido > 0),
                        "asuntos_activos": sum(1 for a in asuntos if a.estado == "activo"),
                        "minutos_registrados": sum(r.minutos for r in regs),
                        "horas_sin_cobrar_minutos": sum(r.minutos for r in sin_cobrar),
                        "horas_sin_cobrar_importe": _s(sum((importe(r) for r in sin_cobrar), CERO))},
            "meses": meses, "por_cliente": por_cliente, "por_materia": por_materia, "por_abogado": por_abogado}


def _periodo(desde: date | None, hasta: date | None) -> tuple[date, date]:
    hasta = hasta or hoy()
    desde = desde or hasta.replace(day=1)
    if desde > hasta:
        raise HTTPException(422, "La fecha inicial es posterior a la final.")
    if (hasta - desde).days > 3 * 366:
        raise HTTPException(422, "Elija un periodo de 3 años o menos.")
    return desde, hasta


@router.get("/despacho")
def despacho(desde: date | None = None, hasta: date | None = None, u: m.Usuario = Depends(solo_admin), db: Session = Depends(get_db)):
    d, h = _periodo(desde, hasta)
    return calcular(db, u.organizacion_id, d, h)


def _hoja(wb: Workbook, titulo: str, encabezados: list[str], filas: list[list], dinero: set[int] = frozenset()):
    ws = wb.create_sheet(titulo)
    ws.append(encabezados)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="123048")
    for f in filas:
        ws.append(f)
    for i in range(1, len(encabezados) + 1):
        ws.column_dimensions[get_column_letter(i)].width = 34 if i == 1 else 18
        if i - 1 in dinero:
            for fila in ws.iter_rows(min_row=2, min_col=i, max_col=i):
                fila[0].number_format = '"$"#,##0.00'
    ws.freeze_panes = "A2"


def _h(minutos: int) -> float:
    return round(minutos / 60, 2)


@router.get("/despacho.xlsx")
def despacho_excel(desde: date | None = None, hasta: date | None = None, u: m.Usuario = Depends(solo_admin), db: Session = Depends(get_db)):
    d, h = _periodo(desde, hasta)
    r = calcular(db, u.organizacion_id, d, h)
    wb = Workbook()
    wb.remove(wb.active)
    s = r["resumen"]
    _hoja(wb, "Resumen", ["Concepto", "Valor"], [
        ["Periodo", f"{d:%d/%m/%Y} al {h:%d/%m/%Y}"], ["Cobrado en el periodo", float(s["cobrado"])],
        ["Honorarios registrados en el periodo", float(s["honorarios_registrados"])], ["Por cobrar hoy (total)", float(s["por_cobrar"])],
        ["Vencido hoy", float(s["vencido"])], ["Clientes con adeudo vencido", s["clientes_con_adeudo"]], ["Asuntos activos", s["asuntos_activos"]],
        ["Horas registradas en el periodo", _h(s["minutos_registrados"])], ["Horas facturables sin cobrar", _h(s["horas_sin_cobrar_minutos"])],
        ["Importe de horas sin cobrar", float(s["horas_sin_cobrar_importe"])]])
    _hoja(wb, "Por mes", ["Mes", "Cobrado", "Honorarios registrados"],
          [[x["mes"], float(x["cobrado"]), float(x["honorarios"])] for x in r["meses"]], {1, 2})
    _hoja(wb, "Por cliente", ["Cliente", "Cobrado en el periodo", "Por cobrar hoy", "Vencido hoy"],
          [[x["cliente"], float(x["cobrado"]), float(x["por_cobrar"]), float(x["vencido"])] for x in r["por_cliente"]], {1, 2, 3})
    _hoja(wb, "Por materia", ["Materia", "Asuntos activos", "Cobrado en el periodo"],
          [[x["nombre"], x["asuntos_activos"], float(x["cobrado"])] for x in r["por_materia"]], {2})
    _hoja(wb, "Por abogado", ["Abogado", "Horas", "Horas facturables", "Importe de horas", "Ya cobrado", "Asuntos activos a su cargo"],
          [[x["nombre"], _h(x["minutos"]), _h(x["minutos_facturables"]), float(x["importe_horas"]), float(x["importe_cobrado"]),
            x["asuntos_activos"]] for x in r["por_abogado"]], {3, 4})
    buf = io.BytesIO()
    wb.save(buf)
    nombre = f"reporte-despacho-{d.isoformat()}-a-{h.isoformat()}.xlsx"
    return Response(buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})
