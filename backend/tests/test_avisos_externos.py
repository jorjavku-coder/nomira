"""Correo de avisos (notificaciones reenviadas) y extensión «Enviar a Nomira»: cotejo con expedientes vigilados,
remitentes permitidos, llaves personales revocables y aislamiento entre despachos."""
import base64

import pymupdf
import pytest

from app import models as m
from app.config import ajustes
from app.db import SessionLocal

from .test_agenda import A, ag, asunto, buzon  # noqa: F401
from .test_estrados import LISTA

SECRETO = "secreto-de-prueba-123"


@pytest.fixture
def correo_on(monkeypatch):
    monkeypatch.setattr(ajustes(), "correo_entrante_dominio", "avisos.nomirasoft.com")
    monkeypatch.setattr(ajustes(), "correo_entrante_secreto", SECRETO)


def _vigilar_estatal(o, aid, expediente="123/2026"):
    r = o.c.put(f"{A}/asuntos/{aid}/vigilancia", headers=o.h,
                json={"fuente": "estatal", "expediente": expediente, "sala": "Juzgado Tercero Civil de Toluca, Edomex"})
    assert r.status_code == 200, r.text
    return r.json()


def test_vigilancia_estatal(ag):
    a = asunto(ag)
    assert ag.c.put(f"{A}/asuntos/{a['id']}/vigilancia", headers=ag.h, json={"fuente": "estatal", "expediente": "123/2026"}).status_code == 422
    v = _vigilar_estatal(ag, a["id"])
    assert v["fuente"] == "estatal" and v["fuente_texto"] == "Boletín judicial estatal"
    assert ag.c.post(f"{A}/vigilancias/{v['id']}/revisar", headers=ag.h).status_code == 409


def test_correo_de_avisos(ag, buzon, correo_on, cliente):
    e = ag.c.get(f"{A}/avisos-externos", headers=ag.h).json()["correo"]
    assert e["disponible"] and e["direccion"].endswith("@avisos.nomirasoft.com")
    a = asunto(ag)
    _vigilar_estatal(ag, a["id"])
    from sqlalchemy import select
    with SessionLocal() as s:
        correo_usuario = s.scalar(select(m.Usuario.email).where(m.Usuario.organizacion_id == ag.org_id))
    cuerpo = {"To": e["direccion"], "From": "Notificaciones <notificaciones@pjedomex.gob.mx>", "Subject": "Notificación electrónica",
              "TextBody": LISTA}
    # sin secreto o con secreto incorrecto: no se acepta
    assert cliente.post("/api/correo-entrante", json=cuerpo).status_code == 401
    r = cliente.post("/api/correo-entrante", json=cuerpo, headers={"X-Nomira-Secreto": SECRETO})
    assert r.status_code == 200 and r.json() == {"estado": "ok", "encontrados": 1, "nuevas": 1}, r.text
    # el mismo correo otra vez no duplica
    assert cliente.post("/api/correo-entrante", json=cuerpo, headers={"X-Nomira-Secreto": SECRETO}).json()["nuevas"] == 0
    pubs = ag.c.get(f"{A}/estrados", headers=ag.h).json()["publicaciones"]
    assert pubs[0]["origen"] == "correo" and "123/2026" in pubs[0]["descripcion"]
    assert any("estrados" in x["asunto"] or "publicación" in x["asunto"].lower() for x in buzon)
    # remitente desconocido: se rechaza y se cuenta
    r = cliente.post("/api/correo-entrante", json={**cuerpo, "From": "spam@ejemplo.com"}, headers={"X-Nomira-Secreto": SECRETO})
    assert r.json()["estado"] == "remitente_no_permitido"
    # reenvío manual desde el correo del propio usuario, con el boletín en PDF (formato genérico)
    doc = pymupdf.open()
    pag = doc.new_page()
    pag.insert_text((50, 72), "Juzgado Tercero Civil  456/2026  Se cita a las partes", fontsize=9)
    a2 = asunto(ag, numero="456/2026")
    _vigilar_estatal(ag, a2["id"], "456/2026")
    r = cliente.post("/api/correo-entrante", headers={"X-Nomira-Secreto": SECRETO},
                     json={"to": [e["direccion"]], "from": correo_usuario, "subject": "Fwd: boletín", "text": "",
                           "attachments": [{"filename": "boletin.pdf", "content_type": "application/pdf", "content": base64.b64encode(doc.tobytes()).decode()}]})
    assert r.json()["encontrados"] == 1, r.text
    # cambiar la dirección: la anterior deja de funcionar
    nueva = ag.c.post(f"{A}/avisos-externos/correo/cambiar", headers=ag.h).json()["direccion"]
    assert nueva != e["direccion"]
    assert cliente.post("/api/correo-entrante", json=cuerpo, headers={"X-Nomira-Secreto": SECRETO}).json()["estado"] == "sin_buzon"


def test_correo_sin_configurar(ag, cliente):
    assert ag.c.get(f"{A}/avisos-externos", headers=ag.h).json()["correo"]["direccion"] is None
    assert cliente.post("/api/correo-entrante", json={}).status_code == 503


def test_extension(ag, cliente, buzon):
    a = asunto(ag)
    _vigilar_estatal(ag, a["id"])
    r = ag.c.post(f"{A}/extension/tokens", headers=ag.h, json={"nombre": "Chrome de la oficina"})
    assert r.status_code == 201
    llave, tid = r.json()["token"], r.json()["id"]
    assert llave.startswith("nmx_ext_")
    assert "token" not in ag.c.get(f"{A}/avisos-externos", headers=ag.h).json()["extension"]["tokens"][0]  # solo se muestra al crearla
    h = {"Authorization": f"Bearer {llave}"}
    assert cliente.post("/api/extension/enviar", json={"texto": LISTA}).status_code == 401
    r = cliente.post("/api/extension/enviar", headers=h, json={"texto": LISTA, "url": "https://consultaboletin.pjedomex.gob.mx/x?y=1"})
    assert r.status_code == 200 and r.json()["encontrados"] == 1 and r.json()["nuevas"][0]["origen"] == "extension", r.text
    # revocada: ya no sirve
    assert ag.c.delete(f"{A}/extension/tokens/{tid}", headers=ag.h).status_code == 200
    assert cliente.post("/api/extension/enviar", headers=h, json={"texto": LISTA}).status_code == 401


def test_aislamiento(ag, cliente, correo_on):
    from .conftest import Org
    otro = Org(cliente, 77)
    b_otro = otro.c.get("/api/agenda/avisos-externos", headers=otro.h).json()["correo"]["direccion"]
    b_ag = ag.c.get(f"{A}/avisos-externos", headers=ag.h).json()["correo"]["direccion"]
    assert b_otro != b_ag
    t = ag.c.post(f"{A}/extension/tokens", headers=ag.h, json={}).json()["id"]
    assert otro.c.delete(f"/api/agenda/extension/tokens/{t}", headers=otro.h).status_code == 404


def _firmar(cuerpo: bytes, secreto: str, msg_id="msg_1", marca=None):
    import hashlib
    import hmac
    import time
    marca = str(int(time.time())) if marca is None else marca
    llave = base64.b64decode(secreto.removeprefix("whsec_"))
    firma = base64.b64encode(hmac.new(llave, f"{msg_id}.{marca}.".encode() + cuerpo, hashlib.sha256).digest()).decode()
    return {"svix-id": msg_id, "svix-timestamp": marca, "svix-signature": f"v1,{firma}", "Content-Type": "application/json"}


def test_correo_por_resend(ag, cliente, buzon, monkeypatch):
    import json
    from app.routers import avisos_externos as rx
    secreto = "whsec_" + base64.b64encode(b"llave-de-prueba-para-resend-1234").decode()
    monkeypatch.setattr(ajustes(), "correo_entrante_dominio", "abc123.resend.app")
    monkeypatch.setattr(ajustes(), "correo_entrante_secreto", "")
    monkeypatch.setattr(ajustes(), "resend_webhook_secreto", secreto)
    monkeypatch.setattr(ajustes(), "resend_api_key", "")
    monkeypatch.setattr(ajustes(), "resend_api_key_recepcion", "re_prueba")
    direccion = ag.c.get(f"{A}/avisos-externos", headers=ag.h).json()["correo"]["direccion"]
    assert direccion.endswith("@abc123.resend.app")
    a = asunto(ag)
    _vigilar_estatal(ag, a["id"])
    monkeypatch.setattr(rx, "_resend_correo", lambda eid: ({"from": "avisos@pjedomex.gob.mx", "to": [direccion], "subject": "Notificación",
                                                              "text": LISTA, "html": None}, []))
    cuerpo = json.dumps({"type": "email.received", "data": {"email_id": "e1", "to": [direccion], "from": "avisos@pjedomex.gob.mx"}}).encode()
    assert cliente.post("/api/correo-entrante/resend", content=cuerpo, headers={"Content-Type": "application/json"}).status_code == 401
    malo = _firmar(cuerpo, secreto, marca="1000")  # vieja: fuera de los 5 minutos
    assert cliente.post("/api/correo-entrante/resend", content=cuerpo, headers=malo).status_code == 401
    r = cliente.post("/api/correo-entrante/resend", content=cuerpo, headers=_firmar(cuerpo, secreto))
    assert r.status_code == 200 and r.json()["nuevas"] == 1, r.text
    otro = json.dumps({"type": "email.sent", "data": {}}).encode()
    assert cliente.post("/api/correo-entrante/resend", content=otro, headers=_firmar(otro, secreto)).json() == {"estado": "ignorado"}
