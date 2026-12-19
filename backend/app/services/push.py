"""Notificaciones en el celular o la computadora (Web Push, estándar de los navegadores).

- Funciona con la app de Nomira instalada (Android, iPhone 16.4+ con la app en la pantalla de inicio, computadora).
- La llave VAPID la genera Nomira la primera vez y la guarda en la base (o se toma de VAPID_PRIVADA si existe).
- Solo se envía a los servicios de notificaciones de los navegadores (Google, Mozilla, Apple, Microsoft): nunca a
  una dirección cualquiera que llegue del navegador.
- El mensaje va cifrado de punta a punta y lleva lo mínimo; por omisión no muestra nombres de asuntos ni clientes.
"""
from __future__ import annotations

import base64
import json
import logging
import os
import time
from urllib.parse import urlparse

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models as m

log = logging.getLogger("nomira.push")
CLAVE_VAPID = "vapid_privada"
CONTACTO = "mailto:soporte@nomirasoft.com"
SERVICIOS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", "push.services.mozilla.com", "web.push.apple.com",
             "notify.windows.com", "push.apple.com")
MAX_POR_USUARIO = 10


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _pem(db: Session) -> bytes:
    if os.environ.get("VAPID_PRIVADA"):
        return os.environ["VAPID_PRIVADA"].replace("\\n", "\n").encode()
    f = db.get(m.PlSecreto, CLAVE_VAPID)
    if f:
        return f.valor.encode()
    llave = ec.generate_private_key(ec.SECP256R1())
    pem = llave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    try:
        with db.begin_nested():
            db.add(m.PlSecreto(clave=CLAVE_VAPID, valor=pem))
        db.commit()
    except IntegrityError:  # otro proceso la creó al mismo tiempo: se usa esa
        db.rollback()
        return db.get(m.PlSecreto, CLAVE_VAPID).valor.encode()
    return pem.encode()


def _vapid(db: Session):
    from py_vapid import Vapid02
    return Vapid02.from_pem(_pem(db))


def clave_publica(db: Session) -> str:
    v = _vapid(db)
    return _b64(v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))


def servicio_valido(endpoint: str) -> bool:
    u = urlparse(endpoint)
    host = (u.hostname or "").lower()
    return u.scheme == "https" and any(host == s or host.endswith("." + s) for s in SERVICIOS)


def suscribir(db: Session, u: m.Usuario, endpoint: str, p256dh: str, auth: str, dispositivo: str | None) -> m.PushSuscripcion:
    if not servicio_valido(endpoint):
        raise HTTPException(422, "Este navegador no es compatible con las notificaciones de Nomira.")
    try:
        if len(_b64d(p256dh)) != 65 or len(_b64d(auth)) != 16:
            raise ValueError
    except Exception:
        raise HTTPException(422, "Datos de suscripción inválidos.")
    s = db.scalar(select(m.PushSuscripcion).where(m.PushSuscripcion.endpoint == endpoint))
    if s is None:
        n = db.scalar(select(m.PushSuscripcion.id).where(m.PushSuscripcion.usuario_id == u.id).order_by(m.PushSuscripcion.id)
                      .offset(MAX_POR_USUARIO - 1).limit(1))
        if n:  # demasiados dispositivos: se quita el más viejo
            db.execute(delete(m.PushSuscripcion).where(m.PushSuscripcion.id == db.scalar(
                select(m.PushSuscripcion.id).where(m.PushSuscripcion.usuario_id == u.id).order_by(m.PushSuscripcion.id).limit(1))))
        s = m.PushSuscripcion(endpoint=endpoint)
        db.add(s)
    s.usuario_id, s.organizacion_id, s.p256dh, s.auth = u.id, u.organizacion_id, p256dh, auth
    s.dispositivo = (dispositivo or "")[:120] or None
    db.flush()
    return s


def _cifrar(s: m.PushSuscripcion, datos: bytes) -> bytes:
    import http_ece
    local = ec.generate_private_key(ec.SECP256R1())
    return http_ece.encrypt(datos, salt=os.urandom(16), private_key=local, dh=_b64d(s.p256dh), auth_secret=_b64d(s.auth),
                            version="aes128gcm")


def _post(url: str, cuerpo: bytes, encabezados: dict) -> int:
    """Envía al servicio de notificaciones del navegador. Separado para poder simularlo en pruebas."""
    with httpx.Client(timeout=8) as c:
        return c.post(url, content=cuerpo, headers=encabezados).status_code


def enviar(db: Session, usuario_id: int, titulo: str, cuerpo: str, url: str = "/inicio", etiqueta: str | None = None) -> int:
    """Manda la notificación a todos los dispositivos de la persona. Devuelve cuántos la aceptaron.
    Los dispositivos que ya no existen (404/410) se quitan solos. Nunca lanza error: un aviso fallido no
    debe detener la revisión de la agenda."""
    subs = list(db.scalars(select(m.PushSuscripcion).where(m.PushSuscripcion.usuario_id == usuario_id)))
    if not subs:
        return 0
    try:
        v = _vapid(db)
    except Exception:
        log.exception("No hay llave de notificaciones.")
        return 0
    datos = json.dumps({"titulo": titulo[:80], "cuerpo": cuerpo[:180], "url": url if url.startswith("/") else "/inicio",
                        "etiqueta": (etiqueta or "")[:60]}).encode()
    ok = 0
    for s in subs:
        try:
            p = urlparse(s.endpoint)
            firma = v.sign({"aud": f"{p.scheme}://{p.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": CONTACTO})
            estado = _post(s.endpoint, _cifrar(s, datos), {**firma, "Content-Encoding": "aes128gcm", "TTL": "86400",
                                                          "Urgency": "high", "Content-Type": "application/octet-stream"})
        except Exception:
            log.warning("No se pudo enviar una notificación (dispositivo %s).", s.id)
            continue
        if estado in (404, 410):
            db.delete(s)
        elif 200 <= estado < 300:
            s.ultimo_envio = m.ahora()
            ok += 1
        else:
            log.warning("El servicio de notificaciones respondió %s (dispositivo %s).", estado, s.id)
    db.commit()
    return ok
