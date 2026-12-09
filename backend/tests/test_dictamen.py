"""Dictamen de la institución: opcional, se compara contra el total de los recibos y sale en el informe PDF/Excel."""
import io
from decimal import Decimal

import pymupdf
from openpyxl import load_workbook

from app.sinteticos import BASE, crear_pdf, recibo


def _exp(org):
    eid = org.expediente(nombre="EJEMPLO SINTETICO MARIA FERNANDA")
    org.subir(eid, crear_pdf([recibo("01-15 de Enero de 2025", BASE, num="1")]))
    return eid


def test_sin_dictamen_no_hay_comparativo(org):
    eid = _exp(org)
    assert org.resultado(eid)["dictamen"] is None
    texto = " ".join(p.get_text() for p in pymupdf.open(stream=org.c.get(f"/api/expedientes/{eid}/exportar/pdf", headers=org.h).content, filetype="pdf"))
    assert "Informe de revisión de recibos de nómina" in texto and "Comparativo" not in texto


def test_dictamen_menor_que_recibos(org, org2):
    eid = _exp(org)
    total = Decimal(org.resultado(eid)["total_expediente"])
    monto = total - Decimal("1000.00")
    r = org.c.put(f"/api/expedientes/{eid}/dictamen", headers=org.h,
                  json={"monto": str(monto), "institucion": "ISSEMYM", "folio": "DIC-123", "fecha": "2026-11-20"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["sentido"] == "mayor" and Decimal(d["diferencia"]) == Decimal("1000.00") and d["institucion"] == "ISSEMYM"
    assert org2.c.put(f"/api/expedientes/{eid}/dictamen", headers=org2.h, json={"monto": "1"}).status_code == 404
    pdf = org.c.get(f"/api/expedientes/{eid}/exportar/pdf", headers=org.h)
    texto = " ".join(p.get_text() for p in pymupdf.open(stream=pdf.content, filetype="pdf"))
    for esperado in ("Informe comparativo", "Comparativo con el dictamen de ISSEMYM", "DIC-123", "$1,000.00", "MAYOR", "Elaboró"):
        assert esperado in texto, esperado
    wb = load_workbook(io.BytesIO(org.c.get(f"/api/expedientes/{eid}/exportar/excel", headers=org.h).content))
    resumen = {a: b for a, b in wb["Resumen"].iter_rows(values_only=True) if a}
    assert Decimal(str(resumen["Diferencia (recibos − dictamen)"])) == Decimal("1000.00")
    # quitar el dictamen
    assert org.c.put(f"/api/expedientes/{eid}/dictamen", headers=org.h, json={"monto": None}).json() is None
    assert org.resultado(eid)["dictamen"] is None


def test_dictamen_mayor_y_con_expediente_validado(org):
    eid = _exp(org)
    org.c.post(f"/api/expedientes/{eid}/validar", headers=org.h, json={"acepta_faltantes": True})
    total = Decimal(org.resultado(eid)["total_expediente"])
    d = org.c.put(f"/api/expedientes/{eid}/dictamen", headers=org.h, json={"monto": str(total + 500)}).json()
    assert d["sentido"] == "menor" and d["provisional"] is False and d["porcentaje"].startswith("-")
