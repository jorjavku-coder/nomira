"""Calculadoras públicas de sueldo neto y aguinaldo (ISR 2026, subsidio, IMSS, salario mínimo 2027)."""
from datetime import date
from decimal import Decimal as D

from fastapi.testclient import TestClient

from app.main import app
from app.services.liquidacion import motor, nomina_neto as n


def test_isr_y_subsidio_2026():
    r = n.neto(D("12000"), "mensual", 2026, 6)
    assert r["isr"]["tarifa"] == "946.62"  # 420.95 + (12,000 − 7,168.52) × 10.88 % (Anexo 8 RMF 2026)
    assert r["isr"]["subsidio"] == "0"  # 12,000 pasa del límite de 11,492.66
    r = n.neto(D("11000"), "mensual", 2026, 6)
    assert r["isr"]["subsidio"] == "535.65"  # 15.02 % × UMA mensual (117.31 × 30.4)
    r = n.neto(D("11000"), "mensual", 2026, 1)
    assert D(r["isr"]["subsidio"]) > D("535.65")  # enero: 15.59 %


def test_salario_minimo_sin_retenciones():
    sm = motor.SALARIOS_MINIMOS[2027][0]
    assert sm == "348.12"
    r = n.neto(D(sm), "diario", 2027, 3)
    assert r["isr"]["retencion"] == "0" and r["imss"]["total"] == "0.00"
    assert any("UMA de 2027" in a for a in r["avisos"]) and any("subsidio" in a for a in r["avisos"])


def test_imss_y_neto_a_bruto():
    r = n.neto(D("30000"), "mensual", 2026, 6)
    tot = sum(D(x["importe"]) for x in r["imss"]["detalle"])
    assert D(r["imss"]["total"]) == tot and any("excedente" in x["concepto"] for x in r["imss"]["detalle"])
    b = n.bruto_desde_neto(D("20000"), "mensual", anio=2026, mes=6)
    assert abs(D(b["neto"]["mensual"]) - D("20000")) < D("0.5")
    q = n.neto(D("15000"), "quincenal", 2026, 6)
    assert q["bruto"]["mensual"] == "30000.00"


def test_aguinaldo():
    a = n.aguinaldo(D("15000"), "mensual", 2026)
    assert a["bruto"] == "7500.00" and a["exento"] == "3519.30"  # 15 000 ÷ 30 × 15; exento 30 UMA
    assert D(a["isr"]["retencion"]) == min(D(a["isr"]["art96"]), D(a["isr"]["art174"]))
    medio = n.aguinaldo(D("15000"), "mensual", 2026, fecha_ingreso=date(2026, 7, 1))
    assert medio["dias_trabajados"] == 184
    poco = n.aguinaldo(D("15000"), "mensual", 2026, D("10"))
    assert poco["dias_aguinaldo"] == "15"


def test_endpoints_publicos():
    c = TestClient(app)
    r = c.post("/api/publico/sueldo-neto", json={"monto": "25000", "periodo": "mensual", "anio": 2026, "mes": 6})
    assert r.status_code == 200 and D(r.json()["neto"]["mensual"]) < D("25000")
    r = c.post("/api/publico/sueldo-neto", json={"monto": "20000", "sentido": "neto_a_bruto", "anio": 2027})
    assert r.status_code == 200 and D(r.json()["bruto"]["mensual"]) > D("20000")
    assert c.post("/api/publico/sueldo-neto", json={"monto": "1000", "anio": 2030}).status_code == 422
    r = c.post("/api/publico/aguinaldo", json={"salario": "500", "periodo": "diario", "anio": 2026})
    assert r.status_code == 200 and r.json()["bruto"] == "7500.00"
