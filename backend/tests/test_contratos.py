"""Contratos con firma electrónica simple: borrador desde plantilla, cierre con huella, firma del despacho y del
cliente con código, PDF final con constancia, rechazo, enlaces y aislamiento."""
import base64
import io
import re

import pymupdf
import pytest
from PIL import Image, ImageDraw

from app import models as m

from .test_agenda import buzon  # noqa: F401
from .test_evidencia import activar

C = "/api/contratos"
F = "/api/firma"


def trazo(vacio=False):
    img = Image.new("RGBA", (500, 160), (0, 0, 0, 0))
    if not vacio:
        ImageDraw.Draw(img).line([(20, 120), (120, 30), (220, 130), (330, 40), (470, 110)], fill=(10, 20, 60, 255), width=5)
    b = io.BytesIO()
    img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


@pytest.fixture
def ab(org, plataforma):
    activar(plataforma, org, "contratos")
    return org


def _cliente(o, email="cliente.ficticio@ejemplo.test"):
    r = o.c.post("/api/clientes", headers=o.h, json={"nombre": "CLIENTE SINTETICO PEREZ", "email": email, "rfc": "XAXX010101000"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _listo(o, cliente_id):
    c = o.c.post(C, headers=o.h, json={"plantilla": "servicios_profesionales", "cliente_id": cliente_id}).json()
    assert c["estado"] == "borrador" and c["valores"]["cliente_nombre"] == "CLIENTE SINTETICO PEREZ"
    assert {f["rol"] for f in c["firmantes"]} == {"despacho", "cliente"}
    valores = {x["clave"]: x["valor"] or f"dato {x['clave']}" for x in c["campos"]}
    r = o.c.patch(f"{C}/{c['id']}", headers=o.h, json={"valores": valores, "mensaje": "Le comparto el contrato."})
    assert r.status_code == 200 and r.json()["faltantes"] == []
    return r.json()


def test_sin_modulo_no_entra(org):
    assert org.c.get(C, headers=org.h).status_code == 403


def test_flujo_completo(ab, buzon, db):  # noqa: F811
    cid = _cliente(ab)
    planti = ab.c.get(f"{C}/plantillas", headers=ab.h).json()
    assert len(planti["nomira"]) >= 4
    c = ab.c.post(C, headers=ab.h, json={"plantilla": "servicios_profesionales", "cliente_id": cid}).json()
    assert ab.c.post(f"{C}/{c['id']}/enviar", headers=ab.h).status_code == 422  # faltan campos
    c = _listo(ab, cid)
    r = ab.c.post(f"{C}/{c['id']}/enviar", headers=ab.h)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["contrato"]["estado"] == "en_firma" and len(d["contrato"]["sha256"]) == 64
    assert "{{" not in d["contrato"]["vista"]
    (enl,) = d["enlaces"]
    assert enl["correo_enviado"] is True and enl["codigo"] is None
    assert any("para firma" in x["asunto"] for x in buzon)
    token = enl["enlace"].split("#", 1)[1]
    # el texto ya no se puede cambiar
    assert ab.c.patch(f"{C}/{c['id']}", headers=ab.h, json={"cuerpo": "otro"}).status_code == 409

    # el despacho firma
    sha = d["contrato"]["sha256"]
    assert ab.c.post(f"{C}/{c['id']}/firmar", headers=ab.h, json={"nombre_escrito": "Lic Prueba Uno", "firma_png": trazo(True),
                                                                  "acepto": True, "sha256": sha}).status_code == 422
    assert ab.c.post(f"{C}/{c['id']}/firmar", headers=ab.h, json={"nombre_escrito": "Lic Prueba Uno", "firma_png": trazo(),
                                                                  "acepto": True, "sha256": "0" * 64}).status_code == 409
    r = ab.c.post(f"{C}/{c['id']}/firmar", headers=ab.h, json={"nombre_escrito": "Lic Prueba Uno", "firma_png": trazo(),
                                                               "acepto": True, "sha256": sha})
    assert r.status_code == 200 and r.json()["firmados"] == 1

    # el cliente: sin enlace válido, 404; con enlace ve el texto, pide código y firma
    assert ab.c.post(f"{F}/estado", headers={"X-Enlace": "x" * 40}).status_code == 404
    h = {"X-Enlace": token}
    e = ab.c.post(f"{F}/estado", headers=h).json()
    assert e["titulo"] == c["titulo"] and e["sha256"] == sha and e["verificado"] is False and "•••" in e["email"]
    assert ab.c.post(f"{F}/firmar", headers=h, json={"nombre_escrito": "x", "firma_png": trazo(), "acepto": True, "sha256": sha}).status_code == 401
    assert ab.c.post(f"{F}/codigo", headers=h).status_code == 200
    codigo = re.search(r"\b(\d{6})\b", buzon[-1]["texto"]).group(1)
    assert ab.c.post(f"{F}/verificar", headers=h, json={"codigo": "000000" if codigo != "000000" else "111111"}).status_code == 422
    s = ab.c.post(f"{F}/verificar", headers=h, json={"codigo": codigo}).json()["sesion"]
    h["X-Sesion-Firma"] = s
    assert ab.c.post(f"{F}/estado", headers=h).json()["verificado"] is True
    r = ab.c.post(f"{F}/firmar", headers=h, json={"nombre_escrito": "Cliente Sintetico Perez", "firma_png": trazo(),
                                                  "acepto": True, "sha256": sha})
    assert r.status_code == 200 and r.json()["completo"] is True
    # el enlace ya no sirve; el PDF final llegó por correo con la constancia
    assert ab.c.post(f"{F}/estado", headers=h).status_code == 404
    final = [x for x in buzon if x["asunto"].startswith("Firmado")]
    assert len(final) == 2  # cliente y abogado, por separado
    det = ab.c.get(f"{C}/{c['id']}", headers=ab.h).json()
    assert det["estado"] == "firmado" and det["pdf_final"] is True
    pdf = ab.c.get(f"{C}/{c['id']}/pdf?tipo=final", headers=ab.h)
    assert pdf.status_code == 200
    texto = "".join(p.get_text() for p in pymupdf.open(stream=pdf.content, filetype="pdf"))
    assert "Constancia de firma electrónica" in texto and sha in texto and "Cliente Sintetico Perez" in texto
    assert "comprobó su identidad" in texto
    # copia en los documentos del cliente
    assert db.query(m.CrDocumento).filter_by(cliente_id=cid, tipo="contrato").count() == 1


def test_codigo_del_despacho_rechazo_y_aislamiento(ab, org2, buzon):  # noqa: F811
    c = _listo(ab, _cliente(ab))
    firm = [{"rol": "despacho", "nombre": "Lic Prueba"},
            {"rol": "cliente", "nombre": "Cliente Sin Correo", "telefono": "5512345678", "verificacion": "despacho"}]
    assert ab.c.patch(f"{C}/{c['id']}", headers=ab.h, json={"firmantes": firm}).status_code == 200
    assert org2.c.get(f"{C}/{c['id']}", headers=org2.h).status_code in (403, 404)
    d = ab.c.post(f"{C}/{c['id']}/enviar", headers=ab.h).json()
    (enl,) = d["enlaces"]
    assert enl["correo_enviado"] is False and re.fullmatch(r"\d{6}", enl["codigo"])
    h = {"X-Enlace": enl["enlace"].split("#")[1]}
    assert ab.c.post(f"{F}/codigo", headers=h).json()["medio"] == "despacho"
    s = ab.c.post(f"{F}/verificar", headers=h, json={"codigo": enl["codigo"]}).json()["sesion"]
    # enlace nuevo: el anterior deja de servir
    fid = enl["firmante_id"]
    nuevo = ab.c.post(f"{C}/{c['id']}/firmantes/{fid}/enlace", headers=ab.h).json()
    assert ab.c.post(f"{F}/estado", headers=h).status_code == 404
    h = {"X-Enlace": nuevo["enlace"].split("#")[1]}
    s = ab.c.post(f"{F}/verificar", headers=h, json={"codigo": nuevo["codigo"]}).json()["sesion"]
    r = ab.c.post(f"{F}/rechazar", headers=h | {"X-Sesion-Firma": s}, json={"motivo": "Quiero cambiar los honorarios"})
    assert r.status_code == 200
    det = ab.c.get(f"{C}/{c['id']}", headers=ab.h).json()
    assert det["estado"] == "rechazado" and det["firmantes"][1]["motivo_rechazo"].startswith("Quiero")
    assert any("no firmó" in x["asunto"] for x in buzon)
    copia = ab.c.post(f"{C}/{c['id']}/duplicar", headers=ab.h).json()
    assert copia["estado"] == "borrador" and copia["cuerpo"] == det["cuerpo"]
