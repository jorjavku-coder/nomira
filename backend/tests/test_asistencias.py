"""Asistencias (registro electrónico de jornada, art. 132 fr. XXXIV LFT): el trabajador marca desde su portal, RH captura
o corrige con motivo (nada se borra), la semana se compara con la jornada de cada año hasta 40 h y sale el Excel."""
import io
from datetime import date, datetime, timedelta

import openpyxl
import pytest

from app import models as m
from app.services.agenda.base import ZONA
from app.services.rh import asistencias as asi

from .test_evidencia import activar
from .test_rh import alta

A = "/api/rh/asistencias"


@pytest.fixture
def rh(org, plataforma):
    activar(plataforma, org, "rh")
    return org


def portal(o, eid):
    acceso = o.c.post(f"/api/rh/empleados/{eid}/portal", headers=o.h).json()
    token, nip = acceso["url"].rsplit("/", 1)[1], acceso["nip"]
    ses = o.c.post(f"/api/portal-rh/acceso/{token}/entrar", json={"nip": nip}).json()["sesion"]
    return {"Authorization": f"Bearer {ses}"}


def marca(db, e, tipo, cuando: datetime, origen="portal"):
    db.add(m.RhAsistencia(organizacion_id=e.organizacion_id, empresa_id=e.empresa_id, empleado_id=e.id, tipo=tipo,
                          momento=cuando, origen=origen))


def test_portal_marca_entrada_y_salida(rh, monkeypatch):
    emp = rh.c.get("/api/rh/resumen", headers=rh.h).json()["empresas"][0]["id"]
    e = alta(rh, emp)
    h = portal(rh, e["id"])
    yo = rh.c.get("/api/portal-rh/yo", headers=h).json()
    assert yo["asistencia"]["siguiente"] == "entrada" and yo["asistencia"]["jornada_maxima"] in (48, 46)
    r = rh.c.post("/api/portal-rh/asistencia", headers=h)
    assert r.status_code == 201 and r.json()["tipo"] == "entrada" and r.json()["origen"] == "portal"
    assert rh.c.post("/api/portal-rh/asistencia", headers=h).status_code == 409  # doble toque: no duplica
    t0 = asi.ahora()
    monkeypatch.setattr(asi, "ahora", lambda: t0 + timedelta(hours=8, minutes=30))
    r = rh.c.post("/api/portal-rh/asistencia", headers=h).json()
    assert r["tipo"] == "salida" and r["asistencia"]["siguiente"] == "entrada"
    assert sum(1 for x in r["asistencia"]["hoy"] if True) >= 1


def test_semana_contra_jornada_y_reforma(rh, db):
    emp = rh.c.get("/api/rh/resumen", headers=rh.h).json()["empresas"][0]["id"]
    e = db.get(m.RhEmpleado, alta(rh, emp)["id"])
    lunes = date(2027, 1, 4)  # semana de 2027: máximo 46 h
    for i in range(6):  # lunes a sábado de 8:00 a 17:00 = 9 h diarias = 54 h
        d = lunes + timedelta(days=i)
        marca(db, e, "entrada", datetime(d.year, d.month, d.day, 8, 0, tzinfo=ZONA))
        marca(db, e, "salida", datetime(d.year, d.month, d.day, 17, 0, tzinfo=ZONA))
    # domingo: turno de noche que cruza la medianoche (cuenta para el domingo) y un olvido de salida el día anterior
    marca(db, e, "entrada", datetime(2027, 1, 10, 22, 0, tzinfo=ZONA))
    marca(db, e, "salida", datetime(2027, 1, 11, 2, 0, tzinfo=ZONA))
    db.commit()
    r = rh.c.get(f"{A}/semana?lunes=2027-01-06", headers=rh.h).json()  # cualquier día de la semana lleva a su lunes
    assert r["lunes"] == "2027-01-04" and r["anio"] == 2027 and r["jornada_maxima"] == 46 and r["dobles_max"] == 9
    f = r["empleados"][0]
    assert f["total"] == "58.00" and f["extra"] == "12.00" and f["dobles"] == "9.00" and f["triples"] == "3.00"
    assert f["dias"][6]["horas"] == "4.00" and f["dias"][6]["turnos"][0] == {"entrada": "22:00", "salida": "02:00", "manual": False}
    assert [x["maxima"] for x in f["reforma"]] == [46, 44, 42, 40] and f["reforma"][-1]["extra"] == "18.00"  # en 2030 con 40 h
    assert f["incompletos"] == 0


def test_correcciones_con_motivo_y_nada_se_borra(rh, db, org2, plataforma):
    emp = rh.c.get("/api/rh/resumen", headers=rh.h).json()["empresas"][0]["id"]
    e = alta(rh, emp)
    ayer = (asi.local(asi.ahora()) - timedelta(days=1)).date()
    base = {"empleado_id": e["id"], "fecha": str(ayer)}
    assert rh.c.post(f"{A}/marcas", headers=rh.h, json={**base, "tipo": "entrada", "hora": "09:00", "motivo": "x"}).status_code == 422  # motivo
    r = rh.c.post(f"{A}/marcas", headers=rh.h, json={**base, "tipo": "entrada", "hora": "09:00", "motivo": "Olvidó marcar, lo confirmó su jefa"})
    assert r.status_code == 201 and r.json()["origen"] == "manual" and r.json()["registrado_por"] == "Admin 1"
    mid = r.json()["id"]
    manana = (asi.local(asi.ahora()) + timedelta(days=2)).date()
    assert rh.c.post(f"{A}/marcas", headers=rh.h, json={**base, "fecha": str(manana), "tipo": "salida", "hora": "09:00",
                                                         "motivo": "Prueba de futuro"}).status_code == 422
    viejo = (asi.local(asi.ahora()) - timedelta(days=90)).date()
    assert rh.c.post(f"{A}/marcas", headers=rh.h, json={**base, "fecha": str(viejo), "tipo": "salida", "hora": "09:00",
                                                         "motivo": "Demasiado atrás"}).status_code == 422
    assert rh.c.post(f"{A}/marcas/{mid}/anular", headers=rh.h, json={"motivo": "Se capturó en el día equivocado"}).status_code == 200
    assert rh.c.post(f"{A}/marcas/{mid}/anular", headers=rh.h, json={"motivo": "Otra vez"}).status_code == 409
    hist = rh.c.get(f"{A}/empleado/{e['id']}?desde={ayer}&hasta={ayer}", headers=rh.h).json()["marcas"]
    assert len(hist) == 1 and hist[0]["anulada"] and hist[0]["anulada_motivo"].startswith("Se capturó")  # sigue ahí
    activar(plataforma, org2, "rh")
    assert org2.c.post(f"{A}/marcas/{mid}/anular", headers=org2.h, json={"motivo": "Ajena intento"}).status_code == 404
    assert org2.c.get(f"{A}/empleado/{e['id']}?desde={ayer}&hasta={ayer}", headers=org2.h).status_code == 404
    # consulta no puede capturar
    hc = rh.usuario("consulta", "consulta@org1.test")
    assert rh.c.post(f"{A}/marcas", headers=hc, json={**base, "tipo": "salida", "hora": "18:00", "motivo": "Sin permiso alguno"}).status_code == 403


def test_excel_incluye_anuladas(rh, db):
    emp = rh.c.get("/api/rh/resumen", headers=rh.h).json()["empresas"][0]["id"]
    e = db.get(m.RhEmpleado, alta(rh, emp)["id"])
    marca(db, e, "entrada", datetime(2027, 1, 4, 9, 0, tzinfo=ZONA))
    marca(db, e, "salida", datetime(2027, 1, 4, 18, 0, tzinfo=ZONA), origen="manual")
    db.commit()
    x = db.query(m.RhAsistencia).filter(m.RhAsistencia.tipo == "salida").one()
    x.anulada, x.anulada_motivo = True, "Hora equivocada"
    db.commit()
    r = rh.c.get(f"{A}/excel?desde=2027-01-01&hasta=2027-01-31", headers=rh.h)
    assert r.status_code == 200 and "asistencias-2027-01-01" in r.headers["content-disposition"]
    ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
    filas = [list(c.value for c in row) for row in ws.iter_rows(min_row=5)]
    assert [f[5] for f in filas] == ["Entrada", "Salida"] and filas[0][4] == "09:00"
    assert filas[1][9] == "Anulada" and filas[1][10] == "Hora equivocada" and filas[1][6] == "Captura de RH"
    assert "132" in ws["A2"].value
