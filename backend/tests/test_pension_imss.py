"""Simulador de pensión IMSS Ley 73 y Modalidad 40."""
from datetime import date
from decimal import Decimal

import pytest

from app.services import pension_imss as p

HOY = date(2026, 12, 15)


def test_ejemplo_publicado_ley_73():
    # Salario $600, 1,500 semanas, 65 años, con esposa, salario mínimo 2026 ($315.04): $17,088.87 al mes
    # (ejemplo de calculadoras.uno con el mismo método).
    r = p.calcular_pension(1500, Decimal("600"), 65, 2026, True, 0, 0)
    assert r["renglon"] == "1.76 a 2.00" and r["cuantia_basica_pct"] == "42.67" and r["incrementos"] == "19"
    assert r["porcentaje"] == "73.355"
    assert abs(Decimal(r["pension_mensual"]) - Decimal("17088.87")) < Decimal("0.10")


def test_incrementos_y_renglones():
    assert p.incrementos(500) == 0 and p.incrementos(512) == 0 and p.incrementos(513) == Decimal("0.5") and p.incrementos(527) == 1 and p.incrementos(552) == 1
    assert p.incrementos(552 + 12) == 1 and p.incrementos(552 + 13) == Decimal("1.5") and p.incrementos(552 + 27) == 2
    assert p.renglon_167(Decimal("1"))[1] == Decimal("80.00") and p.renglon_167(Decimal("1.01"))[1] == Decimal("77.11")
    assert p.renglon_167(Decimal("6.00"))[1] == Decimal("13.62") and p.renglon_167(Decimal("6.01"))[0] == "6.01 o más"


def test_edad_minima_tope_y_sin_derecho():
    r60 = p.calcular_pension(1000, Decimal("500"), 60, 2026, False, 0, 0)
    r65 = p.calcular_pension(1000, Decimal("500"), 65, 2026, False, 0, 0)
    assert r60["factor_edad"] == "75" and Decimal(r60["pension_mensual"]) < Decimal(r65["pension_mensual"])
    bajo = p.calcular_pension(520, Decimal("320"), 60, 2026, False, 0, 0)
    assert bajo["pension_minima"] and bajo["pension_mensual"] == str((Decimal("315.04") * 365 / 12).quantize(Decimal("0.01")))
    alto = p.calcular_pension(2000, Decimal("5000"), 65, 2026, True, 2, 0)
    assert alto["topado"] and alto["salario_promedio"] == "2932.75"
    # con asignaciones no pasa del 100 % del salario promedio
    assert Decimal(alto["pasos"][4]["valor"].strip("+ %")) == 35
    no = p.calcular_pension(450, Decimal("500"), 65, 2026, False, 0, 0)
    assert not no["tiene_derecho"] and no["faltan_semanas"] == 50 and no["pension_mensual"] == "0.00"


def test_asignaciones():
    assert p.asignaciones(True, 2, 2)[0] == 35  # padres solo cuentan sin esposa ni hijos
    assert p.asignaciones(False, 0, 2)[0] == 20
    assert p.asignaciones(False, 0, 0)[0] == 15


def test_modalidad_40_nuevas_reglas_y_costo():
    base = dict(semanas=1200, salario_promedio=Decimal("400"), edad=65, anio=2027, esposa=True, hoy=HOY)
    with pytest.raises(p.ErrorDatos):  # nuevo inscrito sin último salario
        p.simular(**base, m40={"salario_diario": "2000", "semanas": 260, "inscrito_antes": False})
    r = p.simular(**base, m40={"salario_diario": "2000", "semanas": 260, "inscrito_antes": False, "ultimo_sbc": "600"})
    m = r["modalidad40"]
    assert m["salario_ajustado"] and m["salario_diario"] == "717.31" and m["limite"].startswith("su último salario")
    assert Decimal(m["aumento_mensual"]) > 0 and m["meses_para_recuperar"] > 0
    assert m["costo_por_anio"][0]["anio"] == 2026 and m["costo_por_anio"][0]["cuota_pct"] == "14.438"
    assert m["costo_por_anio"][1]["cuota_pct"] == "15.528"
    antes = p.simular(**base, m40={"salario_diario": "2000", "semanas": 260, "inscrito_antes": True})
    assert antes["modalidad40"]["salario_diario"] == "2000.00"
    assert Decimal(antes["modalidad40"]["resultado"]["pension_mensual"]) > Decimal(m["resultado"]["pension_mensual"])
    assert len(r["por_edad"]) == 6 and r["por_edad"][0]["factor"] == "75"


def test_endpoint_publico(cliente):
    r = cliente.post("/api/publico/pension-imss", json={"semanas": 1500, "salario_promedio": "600", "edad": 65, "anio": 2026, "esposa": True})
    assert r.status_code == 200, r.text
    assert abs(Decimal(r.json()["actual"]["pension_mensual"]) - Decimal("17088.87")) < Decimal("0.10")
    assert cliente.post("/api/publico/pension-imss", json={"semanas": 1500, "salario_promedio": "600", "edad": 59}).status_code == 422


def test_quiero_abogado_con_pension(cliente, org, plataforma):
    from sqlalchemy import select

    from app import models as m
    from app.db import SessionLocal
    from tests.test_crecimiento import P, plan
    from tests.test_evidencia import activar
    plan(org)
    activar(plataforma, org, "leads")
    assert org.c.put(f"{P}/red", headers=org.h, json={"activo": True, "estados": ["CDMX"]}).status_code == 200
    r = cliente.post("/api/publico/quiero-abogado", json={"estado": "CDMX", "nombre": "Luis Ficticio", "telefono": "55 1111 2222", "acepta": True,
                                                         "pension": {"semanas": 1500, "salario_promedio": "600", "edad": 65, "esposa": True,
                                                                     "modalidad40": {"salario_diario": "900", "semanas": 104, "inscrito_antes": True}}})
    assert r.status_code == 201, r.text
    with SessionLocal() as db:
        pr = db.scalars(select(m.LdProspecto).where(m.LdProspecto.canal == "nomira")).one()
        assert "simulador de pensión IMSS" in pr.descripcion and "Modalidad 40" in pr.descripcion
