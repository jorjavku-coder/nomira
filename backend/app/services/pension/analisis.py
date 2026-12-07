"""Lectura de talones de pensión del ISSEMYM y armado de la vista previa y del informe.

Reglas:
- Solo se informa lo que se lee del talón y lo que dice la ley; no se dan conclusiones legales.
- Lo que no se lee con certeza no se inventa: el talón queda «no leído» y no se cobra por él.
- De cada talón se guardan periodo, conceptos e importes. No se guardan nombre, RFC, CURP, clave de
  servidor ni plaza.
"""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from ..extraccion import abrir_pdf, extraer_pagina
from ..lector_recibos import leer_recibo
from ..liquidacion import motor

CERO = Decimal("0.00")
MAX_PAGINAS = 6
DIAS_MES = Decimal("30.4")

_ISR = re.compile(r"\bI\.?\s?S\.?\s?R\b|IMPUESTO\s+SOBRE\s+(LA\s+)?RENTA", re.I)
_AGUINALDO = re.compile(r"AGUINALDO|GRATIFICACI[OÓ]N\s+ANUAL", re.I)
_PRESTAMO = re.compile(r"PR[EÉ]STAMO|CR[EÉ]DITO|FINANCIER|ABONO", re.I)
_SALUD = re.compile(r"SALUD|SERVICIOS?\s+M[EÉ]DIC|CUOTA", re.I)

AVISO = ("Este informe es informativo. Explica lo que dice su talón y lo que establece la ley, pero no es asesoría legal ni "
         "fiscal y no sustituye la revisión de un abogado o contador. Nomira no es un despacho.")


def _d(v) -> Decimal:
    return Decimal(str(v)) if v not in (None, "") else CERO


def leer_archivo(ruta: str) -> list[dict]:
    """Lee cada página que parezca un talón. Devuelve solo datos de pago (sin datos de identificación)."""
    salida: list[dict] = []
    with abrir_pdf(ruta) as pdf:
        for n, pagina in enumerate(pdf, start=1):
            if n > MAX_PAGINAS:
                break
            r = leer_recibo(extraer_pagina(pagina, n))
            if not r or not any(f.importe is not None for f in r.filas):
                continue
            salida.append({
                "pagina": n, "periodo_texto": r.periodo_texto,
                "inicio": r.periodo_inicio.isoformat() if r.periodo_inicio else None,
                "fin": r.periodo_fin.isoformat() if r.periodo_fin else None,
                "total_percepciones": str(r.total_percepciones) if r.total_percepciones is not None else None,
                "total_deducciones": str(r.total_deducciones) if r.total_deducciones is not None else None,
                "neto": str(r.total_neto) if r.total_neto is not None else None,
                "filas": [{"tipo": f.tipo, "clave": f.clave, "concepto": f.concepto,
                           "importe": str(f.importe) if f.importe is not None else None} for f in r.filas],
            })
    return salida


def _recibos(talones: list) -> list[dict]:
    rec = [r for t in talones if t.estado == "leido" for r in (t.lectura or {}).get("recibos", [])]
    return sorted(rec, key=lambda r: (r.get("fin") or r.get("inicio") or "9999", r.get("pagina") or 0))


def _suma(r: dict, tipo: str, patron: re.Pattern | None = None) -> Decimal:
    return sum((_d(f["importe"]) for f in r["filas"] if f["tipo"] == tipo and f.get("importe") is not None
                and (patron is None or patron.search(f.get("concepto") or ""))), CERO)


def _totales(r: dict) -> tuple[Decimal, Decimal, Decimal]:
    per = _d(r["total_percepciones"]) if r.get("total_percepciones") else _suma(r, "percepcion")
    ded = _d(r["total_deducciones"]) if r.get("total_deducciones") else _suma(r, "deduccion")
    neto = _d(r["neto"]) if r.get("neto") else per - ded
    return per, ded, neto


def vista_previa(talones: list) -> dict:
    """Lo que se muestra GRATIS antes de pagar: suficiente para saber que el talón se leyó bien."""
    rec = _recibos(talones)
    isr = sum((_suma(r, "deduccion", _ISR) for r in rec), CERO)
    return {
        "talones": len(talones), "leidos": sum(1 for t in talones if t.estado == "leido"),
        "no_leidos": [t.nombre for t in talones if t.estado != "leido"],
        "periodos": [r.get("periodo_texto") or "Periodo no identificado" for r in rec],
        "isr_retenido": str(isr), "tiene_aguinaldo": any(_suma(r, "percepcion", _AGUINALDO) > 0 for r in rec),
        "puede_pagar": bool(rec),
    }


def _fecha(r: dict) -> date:
    for k in ("fin", "inicio"):
        if r.get(k):
            return date.fromisoformat(r[k])
    return date.today()


def _dias(r: dict) -> int:
    if r.get("inicio") and r.get("fin"):
        return max(1, (date.fromisoformat(r["fin"]) - date.fromisoformat(r["inicio"])).days + 1)
    return 15


def informe(talones: list) -> dict:
    rec = _recibos(talones)
    hallazgos: list[dict] = []
    detalle = []
    for r in rec:
        per, ded, neto = _totales(r)
        isr = _suma(r, "deduccion", _ISR)
        aguinaldo = _suma(r, "percepcion", _AGUINALDO)
        uma = motor.uma(_fecha(r)) or Decimal(motor.UMAS[0][1])
        detalle.append({"periodo": r.get("periodo_texto") or "Periodo no identificado", "percepciones": str(per), "deducciones": str(ded),
                        "neto": str(neto), "isr": str(isr), "uma": str(uma),
                        "filas": [f for f in r["filas"] if f.get("importe") is not None]})
        etiqueta = r.get("periodo_texto") or "uno de sus talones"
        if aguinaldo > 0:
            exento = motor.r2(uma * 30)
            gravado = max(CERO, aguinaldo - exento)
            hallazgos.append({
                "nivel": "info", "titulo": f"Aguinaldo en {etiqueta}: {motor.pesos(aguinaldo)}",
                "texto": (f"Para el ISR, el aguinaldo está libre hasta 30 UMA: {motor.pesos(exento)} (UMA de {motor.pesos(uma)}). "
                          f"Lo que pasa de esa cantidad, {motor.pesos(gravado)}, es la parte que paga impuesto "
                          f"(art. 93, fr. XIV de la Ley del ISR). En este talón le retuvieron {motor.pesos(isr)} de ISR en total. "
                          "Si el aguinaldo se pagó junto con la pensión de la quincena, la retención se calcula sobre la suma y puede salir más alta. "
                          "Hay quien sostiene que el aguinaldo de un pensionado es parte de su pensión, exenta hasta 15 UMA diarias "
                          "(art. 93, fr. IV); quien le retuvo no aplicó ese criterio. Si quiere discutirlo, es un tema para un abogado o contador."),
            })
        elif isr > 0:
            pension_diaria = motor.r2((per - aguinaldo) / Decimal(_dias(r)))
            tope = motor.r2(uma * 15)
            if pension_diaria <= tope:
                hallazgos.append({"nivel": "revisar", "titulo": f"Le retuvieron ISR en {etiqueta} y su pensión diaria no pasa de 15 UMA",
                                  "texto": (f"Su pensión equivale a unos {motor.pesos(pension_diaria)} diarios y la ley exenta las pensiones "
                                            f"hasta 15 UMA diarias ({motor.pesos(tope)}), art. 93, fr. IV de la Ley del ISR. Le retuvieron "
                                            f"{motor.pesos(isr)}. Conviene que un contador o abogado revise por qué.")})
            else:
                hallazgos.append({"nivel": "info", "titulo": f"ISR en {etiqueta}: {motor.pesos(isr)}",
                                  "texto": (f"Su pensión equivale a unos {motor.pesos(pension_diaria)} diarios, más de 15 UMA ({motor.pesos(tope)}). "
                                            "La ley solo exenta hasta ese monto; el excedente paga ISR, así que es normal que le retengan.")})
        prestamos = [f for f in r["filas"] if f["tipo"] == "deduccion" and f.get("importe") and _PRESTAMO.search(f.get("concepto") or "")]
        for f in prestamos:
            hallazgos.append({"nivel": "info", "titulo": f"Descuento por préstamo o crédito en {etiqueta}: {motor.pesos(_d(f['importe']))}",
                              "texto": f"Concepto «{f.get('concepto')}». Revise con quien le dio el préstamo cuánto le falta por pagar y hasta cuándo."})
    # comparación entre el primero y el último talón leídos
    if len(rec) >= 2:
        a, b = rec[0], rec[-1]
        def mapa(r):
            return {(f["tipo"], (f.get("clave") or f.get("concepto") or "").strip()): f for f in r["filas"] if f.get("importe") is not None}
        ma, mb = mapa(a), mapa(b)
        for k in sorted(set(ma) | set(mb)):
            fa, fb = ma.get(k), mb.get(k)
            nombre = (fb or fa).get("concepto") or k[1]
            tipo = "descuento" if k[0] == "deduccion" else "pago"
            if fa and not fb:
                hallazgos.append({"nivel": "info", "titulo": f"Ya no aparece el {tipo} «{nombre}»",
                                  "texto": f"Estaba en {a.get('periodo_texto') or 'el primer talón'} por {motor.pesos(_d(fa['importe']))}."})
            elif fb and not fa:
                hallazgos.append({"nivel": "revisar" if k[0] == "deduccion" else "info", "titulo": f"Nuevo {tipo}: «{nombre}»",
                                  "texto": f"Aparece en {b.get('periodo_texto') or 'el último talón'} por {motor.pesos(_d(fb['importe']))}."})
            elif abs(_d(fa["importe"]) - _d(fb["importe"])) >= Decimal("1.00") and not _AGUINALDO.search(nombre) \
                    and not (_ISR.search(nombre) and any(_suma(x, "percepcion", _AGUINALDO) > 0 for x in (a, b))):  # ya se explica en el aguinaldo
                hallazgos.append({"nivel": "info", "titulo": f"Cambió el {tipo} «{nombre}»",
                                  "texto": f"Pasó de {motor.pesos(_d(fa['importe']))} a {motor.pesos(_d(fb['importe']))}."})
    isr_total = sum((_d(x["isr"]) for x in detalle), CERO)
    if isr_total > 0:
        hallazgos.append({"nivel": "info", "titulo": "Declaración anual",
                          "texto": ("Si al final del año le retuvieron más ISR del que le correspondía, la diferencia se puede pedir en la "
                                    "declaración anual, que se presenta en abril. Un contador puede revisarlo con sus constancias de retenciones.")})
    return {"talones": detalle, "hallazgos": hallazgos, "isr_total": str(isr_total), "aviso": AVISO,
            "no_leidos": [t.nombre for t in talones if t.estado != "leido"],
            "fundamento": "Ley del Impuesto sobre la Renta, art. 93, fracciones IV y XIV; UMA publicada por el INEGI."}
