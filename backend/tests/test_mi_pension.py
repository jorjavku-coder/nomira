"""Mi pensión ISSEMYM: pensionados (clientes finales) entran con código, suben talones, ven la vista previa gratis,
pagan el informe, se suscriben y piden abogado con su autorización."""
import hashlib
import hmac
import json
import re
import time
from datetime import timedelta
from pathlib import Path

import pytest

from app import models as m
from app import sinteticos as sx
from app.config import ajustes
from app.services import correo
from app.services.comercial import stripe as st
from app.services.pension import base as pn

P = "/api/mi-pension"
EMAIL = "pensionada.ficticia@ejemplo.test"


@pytest.fixture
def buzon(monkeypatch):
    enviados = []
    monkeypatch.setattr(correo, "configurado", lambda: True)
    monkeypatch.setattr(correo, "enviar", lambda dest, asunto, html, texto, **kw: enviados.append({"para": dest, "texto": texto}))
    return enviados


def _entrar(cliente, buzon, email=EMAIL):
    r = cliente.post(f"{P}/codigo", json={"email": email, "acepto_privacidad": True})
    assert r.status_code == 200, r.text
    cod = re.search(r"\b(\d{6})\b", buzon[-1]["texto"]).group(1)
    r = cliente.post(f"{P}/verificar", json={"email": email, "codigo": cod})
    assert r.status_code == 200, r.text
    return {"X-Sesion": r.json()["sesion"]}


def _talon(con_aguinaldo=False, prestamo=False) -> bytes:
    per = [("0102", "PENSION POR JUBILACION", "12000.00")]
    if con_aguinaldo:
        per.append(("0701", "AGUINALDO PENSIONADOS", "16000.00"))
    ded = [("5408", "IMPUESTO SOBRE LA RENTA", "1850.00" if con_aguinaldo else "950.00"), ("5540", "CUOTAS DE SERVICIOS DE SALUD", "450.00")]
    if prestamo:
        ded.append(("5701", "PRESTAMO A CORTO PLAZO", "800.00"))
    periodo = "16 - 30 DE NOVIEMBRE DE 2026" if con_aguinaldo else "1 - 15 DE NOVIEMBRE DE 2026"
    return sx.crear_pdf([sx.recibo(periodo, per, deducciones=ded)], informativas=False)


def _webhook(cliente, ev):
    cuerpo = json.dumps(ev).encode()
    ts = int(time.time())
    firma = hmac.new(b"whsec_x", f"{ts}.".encode() + cuerpo, hashlib.sha256).hexdigest()
    return cliente.post("/api/comercial/stripe/webhook", content=cuerpo, headers={"Stripe-Signature": f"t={ts},v1={firma}"})


def test_entrada_con_codigo_y_privacidad(cliente, buzon):
    assert cliente.post(f"{P}/codigo", json={"email": EMAIL}).status_code == 422  # sin aceptar el aviso no se crea la cuenta
    h = _entrar(cliente, buzon)
    assert cliente.get(f"{P}/yo", headers=h).json()["email"].startswith("p")
    assert cliente.get(f"{P}/yo").status_code == 401
    assert cliente.post(f"{P}/verificar", json={"email": EMAIL, "codigo": "000000"}).status_code == 422


def test_flujo_completo_pago_suscripcion_y_abogado(cliente, db, buzon, monkeypatch):
    monkeypatch.setattr(ajustes(), "stripe_secret_key", "sk_test_x")
    monkeypatch.setattr(ajustes(), "stripe_webhook_secret", "whsec_x")
    pagos, subs = [], []
    monkeypatch.setattr(st, "crear_checkout", lambda **kw: pagos.append(kw) or {"id": "cs_test_pn", "url": "https://checkout.stripe.com/c/pay/cs_test_pn"})
    monkeypatch.setattr(st, "crear_suscripcion", lambda **kw: subs.append(kw) or {"id": "cs_test_pn_sus", "url": "https://checkout.stripe.com/c/pay/cs_test_pn_sus"})
    h = _entrar(cliente, buzon)
    rev = cliente.post(f"{P}/revisiones", headers=h, json={"tipo": "informe"}).json()
    # sin talones no se puede pagar; un archivo que no es talón no se cobra
    assert cliente.post(f"{P}/revisiones/{rev['id']}/pagar", headers=h).status_code == 422
    r = cliente.post(f"{P}/revisiones/{rev['id']}/talones", headers=h, files={"archivo": ("x.txt", b"hola", "text/plain")})
    assert r.status_code == 422
    r = cliente.post(f"{P}/revisiones/{rev['id']}/talones", headers=h, files={"archivo": ("quincena.pdf", _talon(prestamo=True), "application/pdf")})
    assert r.status_code == 201, r.text
    r = cliente.post(f"{P}/revisiones/{rev['id']}/talones", headers=h, files={"archivo": ("aguinaldo.pdf", _talon(con_aguinaldo=True), "application/pdf")})
    vp = r.json()["vista_previa"]
    assert vp["leidos"] == 2 and vp["repetidos"] == 0 and vp["tiene_aguinaldo"] and vp["isr_retenido"] == "2800.00" and "informe" not in r.json()
    # no se guarda el nombre ni la clave de servidor
    t = db.query(m.PnTalon).first()
    assert "EJEMPLO SINTETICO" not in json.dumps(t.lectura) and "900000001" not in json.dumps(t.lectura)
    # pagar $270
    r = cliente.post(f"{P}/revisiones/{rev['id']}/pagar", headers=h)
    assert r.json()["url"].startswith("https://checkout.stripe.com/") and str(pagos[0]["total"]) == "270.00"
    assert pagos[0]["metadata"] == {"tipo": "pension_informe", "revision": str(rev["id"])}
    obj = {"id": "cs_test_pn", "payment_status": "paid", "amount_total": 100, "currency": "mxn", "metadata": {"tipo": "pension_informe"}}
    _webhook(cliente, {"id": "evt_pn0", "type": "checkout.session.completed", "livemode": False, "data": {"object": obj}})
    assert cliente.get(f"{P}/revisiones/{rev['id']}", headers=h).json()["estado"] == "pendiente_pago"  # importe distinto
    _webhook(cliente, {"id": "evt_pn1", "type": "checkout.session.completed", "livemode": False, "data": {"object": {**obj, "amount_total": 27000}}})
    d = cliente.get(f"{P}/revisiones/{rev['id']}", headers=h).json()
    assert d["estado"] == "pagada"
    titulos = " | ".join(x["titulo"] for x in d["informe"]["hallazgos"])
    assert "Aguinaldo" in titulos and "préstamo" in titulos and "Declaración anual" in titulos
    agu = next(x for x in d["informe"]["hallazgos"] if x["titulo"].startswith("Aguinaldo"))
    assert "$3,519.30" in agu["texto"] and "art. 93, fr. XIV" in agu["texto"]
    # suscripción de $35 solo después del informe
    r = cliente.post(f"{P}/suscripcion", headers=h)
    assert r.status_code == 200 and str(subs[0]["total_mensual"]) == "35.00"
    assert cliente.post(f"{P}/revisiones", headers=h, json={"tipo": "seguimiento"}).status_code == 422
    _webhook(cliente, {"id": "evt_pn2", "type": "checkout.session.completed", "livemode": False,
                       "data": {"object": {"id": "cs_test_pn_sus", "mode": "subscription", "payment_status": "paid", "amount_total": 3500,
                                           "currency": "mxn", "subscription": "sub_pn_1", "metadata": {"tipo": "pension_suscripcion"}}}})
    assert cliente.get(f"{P}/yo", headers=h).json()["suscripcion"]["estado"] == "activa"
    seg = cliente.post(f"{P}/revisiones", headers=h, json={"tipo": "seguimiento"})
    assert seg.status_code == 201 and seg.json()["estado"] == "incluida"
    _webhook(cliente, {"id": "evt_pn3", "type": "invoice.payment_failed", "livemode": False, "data": {"object": {"subscription": "sub_pn_1"}}})
    assert cliente.get(f"{P}/yo", headers=h).json()["suscripcion"]["estado"] == "pago_fallido"
    # abogado: exige autorización expresa; sin despacho disponible queda para el equipo de Nomira
    assert cliente.post(f"{P}/revisiones/{rev['id']}/abogado", headers=h, json={"nombre": "Pensionada Ficticia"}).status_code == 422
    r = cliente.post(f"{P}/revisiones/{rev['id']}/abogado", headers=h, json={"nombre": "Pensionada Ficticia", "telefono": "7220000000",
                                                                             "autorizo_compartir": True})
    assert r.status_code == 201
    s = db.query(m.PnSolicitudAbogado).one()
    assert s.estado == "nueva"


def test_otra_persona_no_ve_la_revision_y_borrado(cliente, db, buzon):
    h1 = _entrar(cliente, buzon)
    rev = cliente.post(f"{P}/revisiones", headers=h1, json={}).json()
    cliente.post(f"{P}/revisiones/{rev['id']}/talones", headers=h1, files={"archivo": ("q.pdf", _talon(), "application/pdf")})
    h2 = _entrar(cliente, buzon, "otra.persona@ejemplo.test")
    assert cliente.get(f"{P}/revisiones/{rev['id']}", headers=h2).status_code == 404
    ruta = db.query(m.PnTalon).one().ruta
    assert Path(ruta).exists()
    assert cliente.delete(f"{P}/cuenta", headers=h1).status_code == 200
    assert not Path(ruta).exists() and db.query(m.PnTalon).count() == 0
    assert cliente.get(f"{P}/yo", headers=h1).status_code == 401  # la sesión ya no sirve


def test_limpieza_por_plazos(cliente, db, buzon):
    h = _entrar(cliente, buzon)
    rev = cliente.post(f"{P}/revisiones", headers=h, json={}).json()
    cliente.post(f"{P}/revisiones/{rev['id']}/talones", headers=h, files={"archivo": ("q.pdf", _talon(), "application/pdf")})
    r = db.get(m.PnRevision, rev["id"])
    r.creado_en = m.ahora() - timedelta(days=pn.DIAS_BORRADOR + 1)
    db.commit()
    assert pn.limpiar(db)["borradores"] == 1
    db.commit()
    assert db.get(m.PnRevision, rev["id"]) is None


def test_panel_de_plataforma(cliente, db, buzon, plataforma):
    r = plataforma.c.get("/api/plataforma/mi-pension", headers=plataforma.h)
    assert r.status_code == 200 and r.json()["precios"] == {"informe": "270.00", "mensual": "35.00"}
    assert cliente.get("/api/plataforma/mi-pension").status_code in (401, 403)


def _quincena(periodo: str, isr: str = "0.00") -> bytes:
    ded = [("5540", "CUOTAS DE SERVICIOS DE SALUD", "450.00")] + ([("5408", "IMPUESTO SOBRE LA RENTA", isr)] if isr != "0.00" else [])
    return sx.crear_pdf([sx.recibo(periodo, [("0102", "PENSION POR JUBILACION", "12000.00")], deducciones=ded)], informativas=False)


def test_organiza_por_periodo_duplicados_y_faltantes(cliente, buzon):
    h = _entrar(cliente, buzon)
    rev = cliente.post(f"{P}/revisiones", headers=h, json={}).json()
    subir = lambda nombre, datos: cliente.post(f"{P}/revisiones/{rev['id']}/talones", headers=h,  # noqa: E731
                                               files={"archivo": (nombre, datos, "application/pdf")})
    subir("c.pdf", _quincena("1 - 15 DE NOVIEMBRE DE 2026", "950.00"))  # fuera de orden
    subir("a.pdf", _quincena("1 - 15 DE OCTUBRE DE 2026"))
    subir("b.pdf", _quincena("16 - 31 DE OCTUBRE DE 2026"))
    r = subir("a-otra-vez.pdf", _quincena("1 - 15 DE OCTUBRE DE 2026")).json()  # el mismo talón dos veces
    o = r["organizados"]
    assert [p["etiqueta"] for p in o["periodos"] if not p["duplicado"]] == [
        "1.ª quincena de octubre de 2026", "2.ª quincena de octubre de 2026", "1.ª quincena de noviembre de 2026"]
    assert o["duplicados"] == 1 and o["faltantes"] == []
    assert r["vista_previa"]["isr_retenido"] == "950.00"  # el duplicado no se cuenta dos veces
    subir("d.pdf", _quincena("1 - 15 DE DICIEMBRE DE 2026"))
    hist = cliente.get(f"{P}/historial", headers=h).json()
    assert hist["faltantes"] == ["2.ª quincena de noviembre de 2026"]
    assert hist["por_anio"] == [{"anio": 2026, "talones": 4, "neto": str(4 * 12000 - 4 * 450 - 950) + ".00", "isr": "950.00"}]
    assert cliente.get(f"{P}/historial").status_code == 401
