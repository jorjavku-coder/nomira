"""Chat de ayuda del sitio: responde con el catálogo vigente, tiene respaldo sin IA, frena abusos y no guarda nada."""
from app.config import ajustes
from app.db import SessionLocal
from app.routers import chat_ventas
from app.services.comercial import base as cm


def publicar():
    with SessionLocal() as db:
        cm.asegurar_catalogo(db)
        cm.config(db).precios_publicos = "completos"
        db.commit()


def test_responde_con_catalogo_vigente(cliente, monkeypatch):
    publicar()
    monkeypatch.setattr(ajustes(), "ia_habilitada", True)
    visto = {}

    def falso(sistema, mensajes):
        visto["sistema"], visto["mensajes"] = sistema, mensajes
        return "Nomira cuesta desde $249 al mes."
    monkeypatch.setattr(chat_ventas, "_llamar", falso)
    r = cliente.post("/api/chat-ayuda", json={"mensajes": [
        {"rol": "asistente", "texto": "Hola, ¿en qué le ayudo?"},  # el saludo del widget se omite
        {"rol": "usuario", "texto": "¿Cuánto cuesta?"}]})
    assert r.status_code == 200 and r.json()["en_linea"] is True
    assert visto["mensajes"] == [{"role": "user", "content": "¿Cuánto cuesta?"}]
    assert "Plan Independiente Pensiones" in visto["sistema"] and "No des asesoría legal" in visto["sistema"]
    assert "prueba gratis de 2 días" in visto["sistema"] and "31 de marzo de 2027" in visto["sistema"]
    assert "Núcleo incluido en TODOS los planes" in visto["sistema"]


def test_respaldo_si_la_ia_esta_apagada(cliente, monkeypatch):
    monkeypatch.setattr(ajustes(), "ia_habilitada", False)
    r = cliente.post("/api/chat-ayuda", json={"mensajes": [{"rol": "usuario", "texto": "Hola"}]})
    assert r.status_code == 200 and r.json()["en_linea"] is False and "nomirasoft.com/precios" in r.json()["respuesta"]


def test_respaldo_si_falla_la_ia(cliente, monkeypatch):
    monkeypatch.setattr(ajustes(), "ia_habilitada", True)

    def falla(*a):
        raise RuntimeError("x")
    monkeypatch.setattr(chat_ventas, "_llamar", falla)
    r = cliente.post("/api/chat-ayuda", json={"mensajes": [{"rol": "usuario", "texto": "Hola"}]})
    assert r.json()["en_linea"] is False


def test_valida_y_frena(cliente, monkeypatch):
    monkeypatch.setattr(ajustes(), "ia_habilitada", False)
    assert cliente.post("/api/chat-ayuda", json={"mensajes": [{"rol": "asistente", "texto": "x"}]}).status_code == 422
    assert cliente.post("/api/chat-ayuda", json={"mensajes": [{"rol": "usuario", "texto": "x" * 801}]}).status_code == 422
    for _ in range(25):
        assert cliente.post("/api/chat-ayuda", json={"mensajes": [{"rol": "usuario", "texto": "hola"}]}).status_code == 200
    assert cliente.post("/api/chat-ayuda", json={"mensajes": [{"rol": "usuario", "texto": "hola"}]}).status_code == 429
