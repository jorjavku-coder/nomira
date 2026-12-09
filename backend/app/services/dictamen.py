"""Comparación del dictamen de la institución (p. ej. ISSEMYM) contra el total que resulta de los recibos.

El total de los recibos es la suma de las claves activas del catálogo en el periodo del expediente. La comparación
solo es válida si el dictamen cubre los mismos conceptos y el mismo periodo: el informe lo dice siempre.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from .. import models as m

CENT = Decimal("0.01")


def total_recibos(res: dict) -> Decimal:
    if res.get("consolidado") and res.get("total_expediente") is not None:
        return Decimal(res["total_expediente"])
    return sum((Decimal(p["total"]) for p in res.get("plazas") or []), Decimal("0.00"))


def comparar(e: m.Expediente, res: dict) -> dict | None:
    if e.dictamen_monto is None:
        return None
    dictamen = Decimal(e.dictamen_monto).quantize(CENT)
    recibos = total_recibos(res).quantize(CENT)
    dif = (recibos - dictamen).quantize(CENT)
    pct = ((dif / dictamen) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if dictamen else None
    sentido = "igual" if dif == 0 else ("mayor" if dif > 0 else "menor")
    return {
        "monto": f"{dictamen:.2f}", "institucion": e.dictamen_institucion or "la institución",
        "fecha": e.dictamen_fecha.isoformat() if e.dictamen_fecha else None, "folio": e.dictamen_folio,
        "nota": e.dictamen_nota, "total_recibos": f"{recibos:.2f}", "diferencia": f"{dif:.2f}",
        "diferencia_abs": f"{abs(dif):.2f}", "porcentaje": f"{pct:.2f}" if pct is not None else None, "sentido": sentido,
        "provisional": not res.get("estado_validacion", {}).get("validado", False),
        "consolidado": bool(res.get("consolidado")),
    }


def conclusion(c: dict) -> str:
    inst = c["institucion"]
    if c["sentido"] == "igual":
        return f"El monto de los recibos coincide con el dictamen de {inst}."
    if c["sentido"] == "mayor":
        return (f"Según los recibos, el monto es MAYOR al dictaminado por {inst} en ${float(c['diferencia_abs']):,.2f} "
                f"({c['porcentaje']}%). Esta diferencia podría reclamarse a favor del trabajador.")
    return (f"Según los recibos, el monto es MENOR al dictaminado por {inst} en ${float(c['diferencia_abs']):,.2f} "
            f"({c['porcentaje'].lstrip('-')}%). Revise si el dictamen incluye conceptos o periodos que no están en el catálogo o en los recibos.")


AVISO = ("La comparación es válida solo si el dictamen y este cálculo cubren los mismos conceptos (claves activas del "
         "catálogo) y el mismo periodo. El cálculo suma únicamente percepciones de los recibos; no incluye intereses, "
         "actualizaciones ni deducciones.")
