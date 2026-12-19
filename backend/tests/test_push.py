"""Notificaciones en el celular (Web Push): llave propia, suscripción solo a servicios de navegadores, mensaje cifrado
y mínimo, avisos de la agenda y recordatorio diario del SISE (una vez al día)."""
import base64
import json
import os
from datetime import datetime, timedelta

import http_ece
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from app import models as m
from app.services import push
from app.services.agenda import avisos, base

from .test_agenda import A, ag, buzon, evento  # noqa: F401
from .test_pjf import asunto

b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def navegador():
    llave = ec.generate_private_key(ec.SECP256R1())
    auth = os.urandom(16)
    pub = llave.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return llave, auth, {"p256dh": b64(pub), "auth": b64(auth)}


def suscribir(o, endpoint="https://fcm.googleapis.com/fcm/send/abc"):
    llave, auth, keys = navegador()
    r = o.c.post("/api/push/suscripcion", headers=o.h, json={"endpoint": endpoint, "keys": keys, "dispositivo": "Android"})
    return r, llave, auth


def buzon_push(monkeypatch, estado=201):
    enviados = []

    def falso(url, cuerpo, enc):
        enviados.append({"url": url, "cuerpo": cuerpo, "enc": enc})
        return estado
    monkeypatch.setattr(push, "_post", falso)
    return enviados


def test_llave_y_suscripcion(org, db):
    r = org.c.get("/api/push/clave", headers=org.h)
    assert r.status_code == 200 and len(r.json()["clave"]) == 87 and r.json()["dispositivos"] == 0
    assert org.c.get("/api/push/clave", headers=org.h).json()["clave"] == r.json()["clave"]  # la llave se conserva
    assert db.get(m.PlSecreto, push.CLAVE_VAPID) is not None
    # solo servicios de notificaciones de navegadores (evita que el servidor llame a direcciones arbitrarias)
    for malo in ("https://evil.example.com/x", "http://fcm.googleapis.com/x", "https://fcm.googleapis.com.evil.com/x"):
        assert suscribir(org, malo)[0].status_code == 422
    r, _, _ = suscribir(org)
    assert r.status_code == 200 and r.json()["dispositivos"] == 1
    assert suscribir(org)[0].json()["dispositivos"] == 1  # el mismo navegador no se duplica
    assert org.c.post("/api/push/suscripcion", headers=org.h, json={"endpoint": "https://fcm.googleapis.com/x2",
                                                                    "keys": {"p256dh": "corto", "auth": "x"}}).status_code == 422
    assert org.c.request("DELETE", "/api/push/suscripcion", headers=org.h,
                         json={"endpoint": "https://fcm.googleapis.com/fcm/send/abc"}).json()["dispositivos"] == 0


def test_envio_cifrado_y_dispositivos_vencidos(org, db, monkeypatch):
    enviados = buzon_push(monkeypatch)
    assert org.c.post("/api/push/prueba", headers=org.h).status_code == 409  # sin dispositivos
    _, llave, auth = suscribir(org)
    assert org.c.post("/api/push/prueba", headers=org.h).json()["enviadas"] == 1
    e = enviados[0]
    assert e["enc"]["Content-Encoding"] == "aes128gcm" and e["enc"]["Authorization"].startswith("vapid t=")
    datos = json.loads(http_ece.decrypt(e["cuerpo"], private_key=llave, auth_secret=auth, version="aes128gcm"))
    assert datos["titulo"] == "Nomira" and datos["url"] == "/agenda/configuracion"
    # el servicio dice que el dispositivo ya no existe: se quita solo
    buzon_push(monkeypatch, 410)
    uid = db.query(m.PushSuscripcion).first().usuario_id
    assert push.enviar(db, uid, "x", "y") == 0
    assert db.query(m.PushSuscripcion).count() == 0


def test_aviso_de_agenda_llega_al_celular_sin_datos_del_caso(ag, db, monkeypatch, buzon):  # noqa: F811
    enviados = buzon_push(monkeypatch)
    _, llave, auth = suscribir(ag)
    hoy = base.hoy()
    evento(ag, tipo="plazo", titulo="Contestar demanda de Juan Ficticio", fecha=(hoy + timedelta(days=1)).isoformat())
    r = avisos.ejecutar(db, datetime.combine(hoy, datetime.min.time(), tzinfo=base.ZONA).replace(hour=9))
    assert r["avisos"] >= 1 and r.get("push") == 1
    d = json.loads(http_ece.decrypt(enviados[0]["cuerpo"], private_key=llave, auth_secret=auth, version="aes128gcm"))
    assert "Juan Ficticio" not in d["titulo"] + d["cuerpo"] and d["url"] == "/agenda"  # «reservado» por omisión
    # con detalle completo sí muestra el título del pendiente
    p = ag.c.get(f"{A}/preferencias", headers=ag.h).json()
    assert p["push_detalle"] == "reservado" and p["recordatorio_sise"] is True
    ag.c.put(f"{A}/preferencias", headers=ag.h, json={**p, "push_detalle": "completo"})
    titulo, cuerpo = avisos.texto_push(db, [(db.query(m.AgEvento).first(), "hoy")], "completo")
    assert titulo == "Vence hoy" and "Juan Ficticio" in cuerpo
    assert ag.c.put(f"{A}/preferencias", headers=ag.h, json={**p, "push_detalle": "todo"}).status_code == 422


def test_recordatorio_diario_del_sise(ag, db, monkeypatch, buzon):  # noqa: F811
    enviados = buzon_push(monkeypatch)
    _, llave, auth = suscribir(ag)
    a = asunto(ag)
    ag.c.put(f"{A}/asuntos/{a['id']}/vigilancia", headers=ag.h,
             json={"fuente": "pjf", "circuito": "1", "id_sala": "10", "sala": "Juzgado Primero de Distrito", "expediente": "1234/2026"})
    lunes = base.hoy()
    while lunes.weekday() != 0:
        lunes += timedelta(days=1)
    a_las = lambda d, h: datetime.combine(d, datetime.min.time(), tzinfo=base.ZONA).replace(hour=h)
    assert avisos.ejecutar(db, a_las(lunes, 7)).get("sise", 0) == 0  # antes de las 8
    assert avisos.ejecutar(db, a_las(lunes, 8))["sise"] == 1
    d = json.loads(http_ece.decrypt(enviados[-1]["cuerpo"], private_key=llave, auth_secret=auth, version="aes128gcm"))
    assert d["titulo"] == "Revisión del SISE de hoy" and "1 juzgado" in d["cuerpo"] and d["url"] == "/agenda/estrados"
    assert avisos.ejecutar(db, a_las(lunes, 9))["sise"] == 0  # una vez al día
    assert avisos.ejecutar(db, a_las(lunes + timedelta(days=5), 9)).get("sise", 0) == 0  # sábado no
    assert avisos.ejecutar(db, a_las(lunes + timedelta(days=1), 9))["sise"] == 1  # al día siguiente, otra vez
    # quien lo desactiva ya no lo recibe
    p = ag.c.get(f"{A}/preferencias", headers=ag.h).json()
    ag.c.put(f"{A}/preferencias", headers=ag.h, json={**p, "recordatorio_sise": False})
    db.expire_all()
    assert avisos.ejecutar(db, a_las(lunes + timedelta(days=2), 9)).get("sise", 0) == 0
    # el resumen diario por correo incluye la lista de búsquedas
    _, html, texto = avisos.correo_resumen(db, db.query(m.Usuario).first(), {}, lunes, avisos.juzgados_sise(db, ag.org_id))
    assert "Revisión del SISE de hoy" in html and "1234/2026" in texto


def test_extension_en_el_sise_separa_juzgados_y_avisa_al_celular(ag, cliente, db, monkeypatch, buzon):  # noqa: F811
    from .test_pjf import LISTA as LISTA_PJF
    enviados = buzon_push(monkeypatch)
    suscribir(ag)
    h_an = ag.usuario("analista", "analista@org1.test")  # quien recibe el aviso (el que envía no se avisa a sí mismo)
    analista = ag.c.get(f"{A}/catalogos", headers=h_an).json()["yo"]
    r_an = ag.c.post("/api/push/suscripcion", headers=h_an, json={"endpoint": "https://fcm.googleapis.com/fcm/send/an",
                                                                  "keys": navegador()[2], "dispositivo": "Android"})
    assert r_an.status_code == 200
    a1, a2 = asunto(ag, responsable_id=analista), asunto(ag)  # el analista es responsable del asunto del juzgado 10
    for a, sala in ((a1, "10"), (a2, "527")):  # mismo número de expediente en dos juzgados distintos
        ag.c.put(f"{A}/asuntos/{a['id']}/vigilancia", headers=ag.h,
                 json={"fuente": "pjf", "circuito": "1", "id_sala": sala, "sala": f"Juzgado {sala}", "expediente": "1234/2026",
                       "responsable_id": None})
    llave = ag.c.post(f"{A}/extension/tokens", headers=ag.h, json={"nombre": "Chrome"}).json()["token"]
    h = {"Authorization": f"Bearer {llave}"}
    ayer = (base.hoy() - timedelta(days=1)).strftime("%d/%m/%Y")
    r = cliente.post("/api/extension/enviar", headers=h, json={"texto": LISTA_PJF, "organo": "10", "fecha": ayer,
                                                               "url": "https://www.dgej.cjf.gob.mx/SiseInternet/consulta/busquedaacuerdos.aspx"})
    assert r.status_code == 200, r.text
    assert r.json()["revisados"] == 1 and r.json()["encontrados"] == 1  # solo el del juzgado 10, no el del 527
    pub = db.query(m.AgPublicacion).one()
    assert pub.fecha_publicacion == base.hoy() - timedelta(days=1)  # la fecha de la lista, no la de hoy
    assert cliente.post("/api/extension/enviar", headers=h, json={"texto": LISTA_PJF, "organo": "999"}).status_code == 409
    assert cliente.post("/api/extension/enviar", headers=h, json={"texto": LISTA_PJF, "organo": "x1"}).status_code == 422
    # aviso al celular de los demás responsables, sin datos del caso por omisión
    assert any(e["url"].endswith("/an") for e in enviados)
