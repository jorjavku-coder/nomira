"""Registro en línea con prueba gratis configurable (dic 2026: 2 días; con 0 días la cuenta nace sin plan y bloqueada).
Las especialidades elegidas se usan durante la prueba sin quedar contratadas. Confirmación por código, entrar con
Google, recuperar contraseña."""
import re
from datetime import timedelta
from urllib.parse import parse_qs, unquote, urlparse

import pytest

from app import models as m
from app.config import ajustes
from app.routers import acceso
from app.services import correo
from app.services import suscripciones as sus

A = "/api/auth"


@pytest.fixture
def buzon(monkeypatch):
    enviados = []
    monkeypatch.setattr(correo, "configurado", lambda: True)
    monkeypatch.setattr(correo, "modo_prueba", lambda: True)
    monkeypatch.setattr(correo, "enviar", lambda dest, asunto, html, texto, adjuntos=None: enviados.append({"para": dest, "asunto": asunto, "texto": texto}))
    return enviados


def codigo(buzon):
    return re.search(r"\b(\d{6})\b", buzon[-1]["texto"]).group(1)


DATOS = {"organizacion": "Despacho Prueba Ficticio", "nombre": "Lic. Laura Ficticia", "email": "laura@despacho-prueba.test",
         "telefono": "55 1111 2222", "contrasena": "Contrasena-Segura-9", "modulos": ["nomina", "afore", "evidencia"], "acepto": True}


def registrar(cliente, buzon, **kw):
    r = cliente.post(f"{A}/registro", json={**DATOS, **kw})
    assert r.status_code == 200, r.text
    v = cliente.post(f"{A}/registro/verificar", json={"reto": r.json()["reto"], "codigo": codigo(buzon)})
    assert v.status_code == 201, v.text
    return v.json()


def test_registro_con_correo_y_prueba(cliente, buzon, db):
    assert cliente.post(f"{A}/registro", json={**DATOS, "modulos": ["nomina", "agenda", "leads", "afore"]}).status_code == 422
    assert cliente.post(f"{A}/registro", json={**DATOS, "modulos": []}).status_code == 422
    assert cliente.post(f"{A}/registro", json={**DATOS, "acepto": False}).status_code == 422
    r = cliente.post(f"{A}/registro", json=DATOS).json()
    assert buzon[-1]["para"] == [DATOS["email"]] and "Confirme su correo" in buzon[-1]["asunto"]
    assert db.query(m.Usuario).filter_by(email=DATOS["email"]).count() == 0  # nada se guarda antes de confirmar
    # el reto no sirve como sesión ni revela el código
    assert cliente.get("/api/auth/yo", headers={"Authorization": f"Bearer {r['reto']}"}).status_code == 401
    assert codigo(buzon) not in r["reto"]
    assert cliente.post(f"{A}/registro/verificar", json={"reto": r["reto"], "codigo": "000000" if codigo(buzon) != "000000" else "111111"}).status_code == 401
    s = cliente.post(f"{A}/registro/verificar", json={"reto": r["reto"], "codigo": codigo(buzon)})
    assert s.status_code == 201, s.text
    s = s.json()
    from app.services import modulos
    assert sorted(s["modulos"]) == sorted([*modulos.NUCLEO, "nomina", "afore", "evidencia"])  # la prueba incluye lo elegido
    assert s["prueba"]["estado"] == "prueba" and not s["prueba"]["bloqueada"] and s["prueba"]["dias_restantes"] == 2
    assert "prueba gratuita" in buzon[-1]["asunto"].lower()
    h = {"Authorization": f"Bearer {s['token']}"}
    assert cliente.get("/api/agenda/asuntos", headers=h).status_code == 200
    assert cliente.get("/api/afore/casos", headers=h).status_code == 200
    p = db.query(m.PeriodoSuscripcion).filter_by(organizacion_id=s["usuario"]["organizacion_id"]).one()
    assert p.plan == "prueba" and (p.fin - p.inicio).days == 1 and not p.pagado
    org = db.get(m.Organizacion, s["usuario"]["organizacion_id"])
    assert org.origen == "registro" and org.modulos_prueba == ["nomina", "afore", "evidencia"]
    # nada queda contratado: al terminar la prueba un plan pagado no «regala» lo elegido
    assert not any(f.contratado for f in db.query(m.OrganizacionModulo).filter_by(organizacion_id=org.id) if f.modulo not in modulos.NUCLEO)
    p.inicio, p.fin = sus.hoy() - timedelta(days=5), sus.hoy() - timedelta(days=4)
    db.add(m.PeriodoSuscripcion(organizacion_id=org.id, plan="mensual", inicio=sus.hoy(), fin=sus.calcular_fin("mensual", sus.hoy()), pagado=True))
    db.commit()
    assert cliente.get("/api/agenda/asuntos", headers=h).status_code == 200
    assert cliente.get("/api/afore/casos", headers=h).status_code == 403
    sol = db.query(m.Solicitud).filter_by(email=DATOS["email"]).one()
    assert sol.tipo == "prueba" and "AFORE y pensiones" in sol.mensaje and "prueba gratis" in sol.mensaje
    ct = db.query(m.VtContacto).filter_by(email=DATOS["email"]).one()
    assert ct.fase == "mql" and ct.origen == "prueba"
    # el mismo correo no se registra dos veces
    assert cliente.post(f"{A}/registro", json=DATOS).status_code == 409
    # y entra con su contraseña
    assert cliente.post(f"{A}/login", json={"email": DATOS["email"], "contrasena": DATOS["contrasena"]}).status_code == 200


@pytest.fixture
def sin_prueba(db):
    from app.services.comercial import base as cm
    cm.config(db).dias_prueba = 0
    db.commit()


def test_sin_prueba_nace_sin_plan(cliente, buzon, db, sin_prueba):
    s = registrar(cliente, buzon)
    from app.services import modulos
    assert sorted(s["modulos"]) == sorted(modulos.NUCLEO)
    assert s["prueba"]["estado"] == "sin_plan" and s["prueba"]["bloqueada"]
    assert "/precios" in buzon[-1]["texto"] and "prueba gratu" not in buzon[-1]["texto"].lower()
    assert db.query(m.PeriodoSuscripcion).filter_by(organizacion_id=s["usuario"]["organizacion_id"]).count() == 0
    assert db.query(m.Solicitud).filter_by(email=DATOS["email"]).one().tipo == "registro"
    r = cliente.get("/api/agenda/asuntos", headers={"Authorization": f"Bearer {s['token']}"})
    assert r.status_code == 402 and "plan vigente" in r.json()["detail"]["mensaje"]


def test_sin_plan_bloquea_y_al_contratar_funciona(cliente, buzon, db, org, sin_prueba):
    s = registrar(cliente, buzon)
    h = {"Authorization": f"Bearer {s['token']}"}
    yo = cliente.get(f"{A}/yo", headers=h).json()
    assert yo["prueba"]["bloqueada"] and yo["prueba"]["estado"] == "sin_plan"
    c = cliente.post(f"{A}/prueba/contratar", headers=h, json={"mensaje": "Queremos el plan Independiente Pensiones"})
    assert c.status_code == 200
    assert db.query(m.Solicitud).filter_by(email=DATOS["email"], tipo="suscripcion").count() == 1
    # al registrar un plan pagado vuelve a funcionar
    db.add(m.PeriodoSuscripcion(organizacion_id=s["usuario"]["organizacion_id"], plan="mensual", inicio=sus.hoy(),
                                fin=sus.calcular_fin("mensual", sus.hoy()), pagado=True))
    db.commit()
    assert cliente.get("/api/agenda/asuntos", headers=h).status_code == 200  # el núcleo va incluido
    assert cliente.get("/api/afore/casos", headers=h).status_code == 403  # la especialidad llega al asignar su cotización
    # las cuentas que da de alta Nomira (sin periodos) no se bloquean
    assert cliente.get("/api/expedientes", headers=org.h).status_code == 200


def test_prueba_en_curso_termina_en_su_fecha(cliente, buzon, db, sin_prueba):
    """Una prueba asignada sigue hasta su fecha y luego bloquea."""
    s = registrar(cliente, buzon)
    oid = s["usuario"]["organizacion_id"]
    db.add(m.PeriodoSuscripcion(organizacion_id=oid, plan="prueba", inicio=sus.hoy() - timedelta(days=1),
                                fin=sus.hoy() + timedelta(days=1), pagado=False))
    db.commit()
    h = {"Authorization": f"Bearer {s['token']}"}
    assert cliente.get("/api/agenda/asuntos", headers=h).status_code == 200
    p = db.query(m.PeriodoSuscripcion).filter_by(organizacion_id=oid).one()
    p.inicio, p.fin = sus.hoy() - timedelta(days=10), sus.hoy() - timedelta(days=3)
    db.commit()
    assert cliente.get("/api/agenda/asuntos", headers=h).status_code == 402


def test_recuperar_contrasena(cliente, buzon, org):
    n = len(buzon)
    r = cliente.post(f"{A}/recuperar", json={"email": "nadie@nada.test"})
    assert r.status_code == 200 and len(buzon) == n  # misma respuesta, sin correo
    falso = r.json()["reto"]
    assert cliente.post(f"{A}/recuperar/cambiar", json={"reto": falso, "codigo": "123456", "nueva": "Otra-Contrasena-1"}).status_code == 401
    r = cliente.post(f"{A}/recuperar", json={"email": "admin1@org1.test"}).json()
    assert "Restablezca" in buzon[-1]["asunto"]
    ok = cliente.post(f"{A}/recuperar/cambiar", json={"reto": r["reto"], "codigo": codigo(buzon), "nueva": "Nueva-Contrasena-77"})
    assert ok.status_code == 200, ok.text
    assert cliente.get("/api/expedientes", headers=org.h).status_code == 401  # cerró las sesiones abiertas
    assert cliente.post(f"{A}/login", json={"email": "admin1@org1.test", "contrasena": "Contrasena-Segura-1"}).status_code == 401
    assert cliente.post(f"{A}/login", json={"email": "admin1@org1.test", "contrasena": "Nueva-Contrasena-77"}).status_code == 200
    # el mismo código no sirve dos veces (la sesión cambió de versión)
    assert cliente.post(f"{A}/recuperar/cambiar", json={"reto": r["reto"], "codigo": codigo(buzon), "nueva": "Otra-Mas-12345"}).status_code == 401


@pytest.fixture
def google(monkeypatch):
    monkeypatch.setattr(ajustes(), "google_client_id", "cliente-ficticio.apps.googleusercontent.com")
    monkeypatch.setattr(ajustes(), "google_client_secret", "secreto-ficticio")
    monkeypatch.setattr(ajustes(), "url_publica", "https://nomirasoft.com")
    identidad = {"email": "pedro@gmail.test", "sub": "1234567890", "name": "Pedro Google Ficticio"}
    monkeypatch.setattr(acceso, "_identidad", lambda code: {**identidad, "email_verified": True})
    return identidad


def _por_google(cliente, modo="entrar"):
    r = cliente.get(f"{A}/google/inicio?modo={modo}", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("https://accounts.google.com/")
    q = parse_qs(urlparse(r.headers["location"]).query)
    assert q["redirect_uri"] == ["https://nomirasoft.com/api/auth/google/callback"] and q["scope"] == ["openid email profile"]
    cb = cliente.get(f"{A}/google/callback", params={"code": "c", "state": q["state"][0]}, follow_redirects=False)
    assert cb.status_code == 303
    frag = cb.headers["location"].split("#", 1)[1]
    clave, valor = frag.split("=", 1)
    return clave, unquote(valor)


def test_google_registro_y_entrada(cliente, google, db, org):
    assert cliente.get("/api/publico").json()["google"] is True
    # sin la cookie del inicio, el callback no acepta el estado (protección CSRF)
    r = cliente.get(f"{A}/google/inicio", follow_redirects=False)
    estado = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
    cliente.cookies.clear()
    cb = cliente.get(f"{A}/google/callback", params={"code": "c", "state": estado}, follow_redirects=False)
    assert "google_error=vencido" in cb.headers["location"]
    clave, token = _por_google(cliente, "registro")
    assert clave == "registro_google"
    assert cliente.post(f"{A}/registro/google", json={"token": token, "organizacion": "Bufete Google", "modulos": ["a", "b", "c", "d"], "acepto": True}).status_code == 422
    s = cliente.post(f"{A}/registro/google", json={"token": token, "organizacion": "Bufete Google", "modulos": ["escrituracion"], "acepto": True})
    assert s.status_code == 422  # el celular es obligatorio
    s = cliente.post(f"{A}/registro/google", json={"token": token, "organizacion": "Bufete Google", "telefono": "55 3333 4444", "modulos": ["escrituracion"], "acepto": True})
    assert s.status_code == 201, s.text
    from app.services import modulos
    assert sorted(s.json()["modulos"]) == sorted([*modulos.NUCLEO, "escrituracion"]) and s.json()["usuario"]["email"] == "pedro@gmail.test"
    # la cuenta de Google no tiene contraseña: con contraseña no entra
    assert cliente.post(f"{A}/login", json={"email": "pedro@gmail.test", "contrasena": "!google"}).status_code == 401
    clave, pase = _por_google(cliente)
    assert clave == "google"
    e = cliente.post(f"{A}/google/canjear", json={"pase": pase})
    assert e.status_code == 200 and e.json()["usuario"]["email"] == "pedro@gmail.test"
    # un usuario que ya existía con ese correo queda vinculado al entrar con Google
    google["email"], google["sub"] = "admin1@org1.test", "999"
    clave, pase = _por_google(cliente)
    assert clave == "google" and cliente.post(f"{A}/google/canjear", json={"pase": pase}).json()["usuario"]["email"] == "admin1@org1.test"
    assert db.query(m.Usuario).filter_by(email="admin1@org1.test").one().google_sub == "999"
    # otra cuenta de Google con el mismo correo no entra
    google["sub"] = "otro"
    assert _por_google(cliente)[0] == "google_error"


def test_registro_cerrado(cliente, plataforma, buzon, db):
    plataforma.c.get("/api/plataforma/comercial/catalogo", headers=plataforma.h)  # crea la configuración comercial
    c = db.query(m.CmConfig).one()
    c.registro_prueba = False
    db.commit()
    assert cliente.post(f"{A}/registro", json=DATOS).status_code == 403
    assert cliente.get("/api/publico").json()["permitir_registro"] is False


def test_registro_pide_celular_y_manda_codigo_por_whatsapp(cliente, buzon, db, monkeypatch):
    """Con el WhatsApp de Nomira conectado, el código llega por WhatsApp al celular (y no por correo)."""
    from app.services import whatsapp_nomira
    enviados = []
    monkeypatch.setattr(whatsapp_nomira, "configurado", lambda: True)
    monkeypatch.setattr(whatsapp_nomira, "enviar_codigo", lambda tel, c: enviados.append((whatsapp_nomira.destino(tel), c)) or "wamid.1")
    sin_tel = {**DATOS, "email": "wa@despacho-prueba.test", "telefono": ""}
    assert cliente.post(f"{A}/registro", json=sin_tel).status_code == 422
    assert cliente.post(f"{A}/registro", json={**sin_tel, "telefono": "123"}).status_code == 422
    r = cliente.post(f"{A}/registro", json={**sin_tel, "telefono": "55 1234 5678", "invitacion": None}).json()
    assert r["canal"] == "whatsapp" and enviados[-1][0] == "525512345678" and not buzon
    rr = cliente.post(f"{A}/registro/reenviar", json={"reto": r["reto"]}).json()
    assert rr["canal"] == "whatsapp" and len(enviados) == 2
    s = cliente.post(f"{A}/registro/verificar", json={"reto": rr["reto"], "codigo": enviados[-1][1]})
    assert s.status_code == 201, s.text
    assert db.query(m.Usuario).filter_by(email="wa@despacho-prueba.test").one()


def test_si_whatsapp_falla_usa_el_correo(cliente, buzon, monkeypatch):
    from app.services import whatsapp_nomira

    def falla(tel, c):
        raise whatsapp_nomira.WaNomiraError("sin plantilla")
    monkeypatch.setattr(whatsapp_nomira, "configurado", lambda: True)
    monkeypatch.setattr(whatsapp_nomira, "enviar_codigo", falla)
    r = cliente.post(f"{A}/registro", json={**DATOS, "email": "falla@despacho-prueba.test"}).json()
    assert r["canal"] == "correo" and buzon[-1]["para"] == ["falla@despacho-prueba.test"]
