"""Reporte explicado de la calculadora de jornada: por correo, con límite diario, en versión empresa y trabajador,
y con la opción de que un despacho de la red contacte a la persona."""
from sqlalchemy import select

from app import models as m
from app.db import SessionLocal
from app.services import correo

from .test_crecimiento import P, plan

URL = "/api/publico/jornada/reporte"
LUN_VIE = [{"trabaja": i < 5, "entrada": "09:00", "salida": "18:00", "comida": 60} for i in range(7)]
BASE = {"horas_dia": ["9", "9", "9", "9", "9", "0", "0"], "tipo_jornada": "diurna", "salario_diario": "500", "trabajadores": 1,
        "nombre": "Ana Ficticia", "email": "ana@ficticio.test", "acepta": True, "turnos": LUN_VIE, "sale_a_comer": False}


def _buzon(monkeypatch):
    enviados = []
    monkeypatch.setattr(correo, "configurado", lambda: True)
    monkeypatch.setattr(correo, "enviar", lambda dest, asunto, html, texto, **kw: enviados.append({"para": dest, "asunto": asunto, "texto": texto}))
    return enviados


def test_reporte_empresa_y_trabajador_por_correo(cliente, monkeypatch):
    enviados = _buzon(monkeypatch)
    assert cliente.post(URL, json={**BASE, "perfil": "empresa", "acepta": False}).status_code == 422
    assert cliente.post(URL, json={**BASE, "perfil": "empresa", "email": "no-es-correo"}).status_code == 422
    r = cliente.post(URL, json={**BASE, "perfil": "empresa"})
    assert r.status_code == 200, r.text
    rep = r.json()["reporte"]
    assert r.json()["enviado"] and enviados[-1]["para"] == ["ana@ficticio.test"]
    assert rep["veredicto"]["tono"] == "atencion" and "desde 2028" in rep["veredicto"]["texto"]
    assert rep["horario"] == ["Lunes a viernes: de 9:00 a. m. a 6:00 p. m. (60 min de comida)"]
    assert any("no puede salir a comer" in x for x in rep["atender"])
    titulos = [x["titulo"] for x in rep["hacer"]]
    assert titulos[0] == "Ajuste el horario antes de 2028." and "Deje salir a comer." in titulos
    assert "60 minutos antes" in rep["hacer"][0]["texto"]
    assert "Lo que hay que atender" in enviados[-1]["texto"] and "Ajuste el horario" in enviados[-1]["texto"]
    t = cliente.post(URL, json={**BASE, "perfil": "trabajador"}).json()["reporte"]
    assert t["hacer"][0]["titulo"].startswith("Las horas de más son horas extra") and "$125.00" in t["hacer"][0]["texto"]
    assert any("Procuraduría" in x["texto"] for x in t["hacer"])
    # máximo 3 reportes al día por correo
    assert cliente.post(URL, json={**BASE, "perfil": "trabajador"}).status_code == 200
    r = cliente.post(URL, json={**BASE, "perfil": "trabajador"})
    assert r.status_code == 429 and "mañana" in r.json()["detail"]
    # campo trampa: no se envía nada
    n = len(enviados)
    assert cliente.post(URL, json={**BASE, "perfil": "empresa", "email": "robot@x.test", "sitio_web": "http://spam"}).json()["enviado"] is False
    assert len(enviados) == n


def test_quiere_abogado_llega_a_la_red(cliente, org, plataforma, monkeypatch):
    from tests.test_evidencia import activar
    _buzon(monkeypatch)
    datos = {**BASE, "perfil": "empresa", "trabajadores": 12, "quiere_abogado": True, "estado": "CDMX", "telefono": "55 1234 5678"}
    assert cliente.post(URL, json={**datos, "acepta_contacto": False}).status_code == 422
    sin_red = cliente.post(URL, json={**datos, "acepta_contacto": True, "email": "b@ficticio.test"}).json()
    assert sin_red["enviado"] and sin_red["abogado"] == {"asignado": False, "despacho": None}
    plan(org)
    activar(plataforma, org, "leads")
    assert org.c.put(f"{P}/red", headers=org.h, json={"activo": True, "estados": ["CDMX"]}).status_code == 200
    r = cliente.post(URL, json={**datos, "acepta_contacto": True, "email": "c@ficticio.test"}).json()
    assert r["abogado"] == {"asignado": True, "despacho": "Org 1"}
    with SessionLocal() as db:
        p = db.scalars(select(m.LdProspecto).where(m.LdProspecto.canal == "nomira")).one()
        assert p.organizacion_id == org.org_id and "calculadora de jornada" in p.descripcion and "Empresa (patrón)" in p.descripcion
        assert "Personas con este horario: 12" in p.descripcion
