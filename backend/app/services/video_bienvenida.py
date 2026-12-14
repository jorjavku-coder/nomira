"""Video de bienvenida: Nomira pega en su panel el enlace de un video (YouTube, Vimeo, Loom o un .mp4) y los despachos
lo ven al registrarse. Sin enlace no se muestra nada: no se inventa un video."""
from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

_ID = r"[A-Za-z0-9_-]{6,64}"


def embed(url: str | None) -> dict | None:
    """{"tipo": "iframe"|"video", "src": ...} para un enlace válido; None si está vacío. ValueError si no se reconoce."""
    if not url:
        return None
    u = urlparse(url.strip())
    if u.scheme != "https" or not u.netloc:
        raise ValueError("El enlace del video debe empezar con https://")
    host = u.netloc.lower().removeprefix("www.").removeprefix("m.")
    partes = [p for p in u.path.split("/") if p]
    vid = None
    if host == "youtu.be" and partes:
        vid = partes[0]
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if partes[:1] == ["watch"]:
            vid = (parse_qs(u.query).get("v") or [None])[0]
        elif len(partes) >= 2 and partes[0] in ("shorts", "embed", "live"):
            vid = partes[1]
    if vid:
        if not re.fullmatch(_ID, vid):
            raise ValueError("No se reconoce el enlace de YouTube.")
        return {"tipo": "iframe", "src": f"https://www.youtube-nocookie.com/embed/{vid}?rel=0"}
    if host == "vimeo.com" and partes and partes[-1].isdigit():
        return {"tipo": "iframe", "src": f"https://player.vimeo.com/video/{partes[-1]}"}
    if host == "player.vimeo.com" and len(partes) >= 2 and partes[1].isdigit():
        return {"tipo": "iframe", "src": f"https://player.vimeo.com/video/{partes[1]}"}
    if host == "loom.com" and len(partes) >= 2 and partes[0] in ("share", "embed") and re.fullmatch(r"[A-Za-z0-9]{10,64}", partes[1]):
        return {"tipo": "iframe", "src": f"https://www.loom.com/embed/{partes[1]}"}
    if u.path.lower().endswith(".mp4"):
        return {"tipo": "video", "src": url.strip()}
    raise ValueError("Use un enlace de YouTube, Vimeo, Loom o un archivo .mp4.")
