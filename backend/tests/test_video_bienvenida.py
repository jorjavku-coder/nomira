"""Video de bienvenida: solo enlaces reconocidos; vacío = no se muestra nada."""
import pytest

from app.services import video_bienvenida as vb


def test_embed_reconoce_y_rechaza():
    assert vb.embed(None) is None and vb.embed("") is None
    assert vb.embed("https://www.youtube.com/watch?v=dQw4w9WgXcQ")["src"] == "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0"
    assert vb.embed("https://youtu.be/dQw4w9WgXcQ")["tipo"] == "iframe"
    assert vb.embed("https://vimeo.com/123456789")["src"] == "https://player.vimeo.com/video/123456789"
    assert vb.embed("https://www.loom.com/share/abcdef1234567890")["src"] == "https://www.loom.com/embed/abcdef1234567890"
    assert vb.embed("https://cdn.ejemplo.mx/bienvenida.mp4")["tipo"] == "video"
    for malo in ("http://youtu.be/dQw4w9WgXcQ", "https://ejemplo.mx/pagina", "javascript:alert(1)", "https://youtube.com/watch?v=<x>"):
        with pytest.raises(ValueError):
            vb.embed(malo)


def test_endpoint_y_configuracion(cliente, plataforma):
    assert cliente.get("/api/publico/video-bienvenida").json() == {"video": None}
    c = plataforma.c.get("/api/plataforma/comercial/catalogo", headers=plataforma.h).json()["config"]
    r = plataforma.c.put("/api/plataforma/comercial/config", headers=plataforma.h, json={**c, "video_bienvenida_url": "https://ejemplo.mx/x"})
    assert r.status_code == 422
    r = plataforma.c.put("/api/plataforma/comercial/config", headers=plataforma.h, json={**c, "video_bienvenida_url": "https://youtu.be/dQw4w9WgXcQ"})
    assert r.status_code == 200, r.text
    assert cliente.get("/api/publico/video-bienvenida").json()["video"]["tipo"] == "iframe"
