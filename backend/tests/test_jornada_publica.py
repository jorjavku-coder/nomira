"""Calculadora pública «¿Cumple mi empresa con las 46 horas?» y carga de tablas nuevas (salario mínimo y UMA)."""
from datetime import date
from decimal import Decimal

from app.services.liquidacion import motor

D = Decimal


def test_diagnostico_48_horas_lunes_a_sabado():
    r = motor.diagnostico_jornada([D(8)] * 6 + [D(0)], "diurna", D("400"), trabajadores=10)
    por_anio = {f["anio"]: f for f in r["anios"]}
    assert por_anio[2026]["cumple"] is True
    assert por_anio[2027]["horas_extra"] == "2.00" and por_anio[2027]["jornada_maxima"] == 46
    # 400 / 8 = 50 la hora; 2 h dobles = 200 a la semana; × 52 = 10,400; × 10 personas
    assert por_anio[2027]["costo_semanal"] == "200.00"
    assert por_anio[2027]["costo_anual"] == "10400.00"
    assert por_anio[2027]["costo_anual_total"] == "104000.00"
    assert por_anio[2030]["horas_extra"] == "8.00"
    assert any("registrar electrónicamente" in a for a in r["avisos"])


def test_diagnostico_triples_domingo_y_sin_descanso():
    r = motor.diagnostico_jornada([D(10)] * 7, "diurna", D("320"))
    f2027 = next(f for f in r["anios"] if f["anio"] == 2027)
    # 70 h: 24 extra = 9 dobles + 15 triples; 320/8 = 40 la hora → (18 + 45) × 40 = 2,520
    assert f2027["dobles"] == "9.00" and f2027["triples"] == "15.00"
    assert f2027["costo_semanal"] == "2520.00"
    textos = " ".join(r["avisos"])
    assert "art. 69" in textos and "prima dominical" in textos


def test_diagnostico_datos_invalidos():
    import pytest
    with pytest.raises(motor.ErrorDatos):
        motor.diagnostico_jornada([D(8)] * 6, "diurna", D("300"))
    with pytest.raises(motor.ErrorDatos):
        motor.diagnostico_jornada([D(25)] + [D(0)] * 6, "diurna", D("300"))


def test_agregar_tablas_no_pisa_y_valida(monkeypatch):
    monkeypatch.setattr(motor, "SALARIOS_MINIMOS", dict(motor.SALARIOS_MINIMOS))
    monkeypatch.setattr(motor, "UMAS", list(motor.UMAS))
    errores = motor.agregar_tablas("2028=352.84/493.78, 2027=1/2, basura", "2027-02-01=122.50, x=1")
    assert motor.salario_minimo(2028, "general") == (D("352.84"), 2028)
    assert motor.salario_minimo(2027, "general")[0] == D("348.12")  # no pisa lo publicado
    assert motor.uma(date(2027, 3, 1)) == D("122.50")
    assert motor.uma(date(2027, 1, 15)) == D("117.31")
    assert len(errores) == 3


def test_endpoint_publico(cliente):
    r = cliente.post("/api/publico/jornada", json={"horas_dia": [9, 9, 9, 9, 9, 3, 0], "tipo_jornada": "diurna", "salario_diario": 500})
    assert r.status_code == 200, r.text
    assert next(f for f in r.json()["anios"] if f["anio"] == 2027)["horas_extra"] == "2.00"
    assert cliente.post("/api/publico/jornada", json={"horas_dia": [8] * 6, "salario_diario": 500}).status_code == 422
