"""Avisos que llegan de fuera de Nomira y se cotejan con los expedientes vigilados del despacho.

1. Correo de avisos: cada despacho tiene una dirección (clave@CORREO_ENTRANTE_DOMINIO). El abogado pone una regla en su
   correo para reenviar ahí las notificaciones electrónicas del tribunal. Nomira busca en el correo (y en sus PDF) los
   expedientes que vigila y avisa. Solo se aceptan correos de usuarios del despacho o de dominios .gob.mx.
2. «Enviar a Nomira» (extensión de Chrome): el abogado entra a su portal judicial con SU firma y SU contraseña; con un
   clic la extensión manda el texto de la página que tiene en pantalla. Nomira nunca ve ni guarda sus contraseñas.

En ninguno de los dos casos se guarda el correo o la página completos: solo el fragmento donde aparece un expediente
vigilado (igual que el cotejo de la lista del día)."""
from __future__ import annotations

import hashlib
import html as html_lib
import logging
import re
import secrets
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...config import ajustes
from . import base, estrados as est

log = logging.getLogger("nomira.avisos_externos")

MAX_TEXTO = 2_000_000
MAX_PDF = 15 * 1024 * 1024
DOMINIOS_OFICIALES = (".gob.mx",)
_RE_CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


@dataclass
class Resultado:
    revisados: int = 0
    encontrados: int = 0
    nuevas: list = field(default_factory=list)
    repetidas: int = 0


def vigilancias(db: Session, org: int) -> list[m.AgVigilancia]:
    return list(db.scalars(select(m.AgVigilancia).join(m.AgAsunto, m.AgAsunto.id == m.AgVigilancia.asunto_id)
                           .where(m.AgVigilancia.organizacion_id == org, m.AgVigilancia.activa.is_(True), m.AgAsunto.estado == "activo")))


def cotejar(db: Session, org: int, texto: str, fecha: date, origen: str, sala: str | None = None,
            vig: list[m.AgVigilancia] | None = None, excepto: int | None = None) -> Resultado:
    """Coteja un texto contra los expedientes vigilados del despacho, guarda lo nuevo y avisa a los responsables."""
    vig = vigilancias(db, org) if vig is None else vig
    r = Resultado(revisados=len(vig))
    if not vig or not texto.strip():
        return r
    hallados = est.cotejar_texto(texto[:MAX_TEXTO], fecha, vig, sala)
    por_id = {v.id: v for v in vig}
    for vid, hs in hallados.items():
        g = est.guardar(db, por_id[vid], hs, origen)
        r.nuevas += g
        r.repetidas += len(hs) - len(g)
    r.encontrados = len(hallados)
    db.commit()
    est.avisar(db, r.nuevas, excepto=excepto)
    db.commit()
    return r


# ------------------------------------------------------------------ correo de avisos

def dominio() -> str:
    return (ajustes().correo_entrante_dominio or "").strip().lower().lstrip("@")


def disponible() -> bool:
    a = ajustes()
    return bool(dominio() and (a.correo_entrante_secreto or (a.resend_webhook_secreto and llave_recepcion())))


def llave_recepcion() -> str:
    a = ajustes()
    return a.resend_api_key_recepcion or a.resend_api_key


def _nueva_clave() -> str:
    return "avisos-" + secrets.token_hex(5)  # p. ej. avisos-3f9a1c07be: difícil de adivinar, fácil de copiar


def buzon(db: Session, org: int) -> m.AgBuzon:
    b = db.scalar(select(m.AgBuzon).where(m.AgBuzon.organizacion_id == org))
    if not b:
        b = m.AgBuzon(organizacion_id=org, clave=_nueva_clave())
        db.add(b)
        db.flush()
    return b


def cambiar_direccion(db: Session, org: int) -> m.AgBuzon:
    """La dirección anterior deja de funcionar (por si se compartió con quien no debía)."""
    b = buzon(db, org)
    b.clave = _nueva_clave()
    return b


def direccion(b: m.AgBuzon) -> str | None:
    return f"{b.clave}@{dominio()}" if disponible() else None


def _correo_de(valor: str | None) -> str:
    x = _RE_CORREO.search(valor or "")
    return x.group(0).lower() if x else ""


def remitente_permitido(db: Session, org: int, remitente: str) -> bool:
    """Usuarios activos del despacho (reenvío manual) o el propio tribunal (dominio oficial .gob.mx)."""
    if not remitente:
        return False
    dom = remitente.rsplit("@", 1)[-1]
    if any(dom == d.lstrip(".") or dom.endswith(d) for d in DOMINIOS_OFICIALES):
        return True
    return bool(db.scalar(select(m.Usuario.id).where(m.Usuario.organizacion_id == org, func.lower(m.Usuario.email) == remitente,
                                                     m.Usuario.activo.is_(True), m.Usuario.eliminado_en.is_(None))))


def texto_de_html(h: str) -> str:
    h = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", h or "")
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h\d)>", "\n", h)
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", h))


def _claves_destino(destinatarios: list[str]) -> list[str]:
    dom = dominio()
    claves = []
    for d in destinatarios:
        c = _correo_de(d)
        if c and c.endswith("@" + dom):
            claves.append(c.split("@", 1)[0].split("+", 1)[0])
    return claves


def procesar_correo(db: Session, destinatarios: list[str], remitente: str, asunto: str, texto: str, html: str,
                    pdfs: list[bytes]) -> dict:
    """Un correo reenviado al buzón de un despacho. Devuelve un resumen (sin datos del correo)."""
    claves = _claves_destino(destinatarios)
    b = db.scalar(select(m.AgBuzon).where(m.AgBuzon.clave.in_(claves), m.AgBuzon.activo.is_(True))) if claves else None
    if not b:
        return {"estado": "sin_buzon"}
    org = db.get(m.Organizacion, b.organizacion_id)
    if not org or org.estado != "activa":
        return {"estado": "sin_buzon"}
    de = _correo_de(remitente)
    b.ultimo_en = m.ahora()
    if not remitente_permitido(db, b.organizacion_id, de):
        b.rechazados += 1
        db.commit()
        log.info("Correo de avisos: remitente no permitido para el buzón %s", b.id)
        return {"estado": "remitente_no_permitido"}
    b.recibidos += 1
    partes = [asunto or "", texto or "", texto_de_html(html) if (html and not texto) else ""]
    for contenido in pdfs[:5]:
        if contenido[:4] == b"%PDF" and len(contenido) <= MAX_PDF:
            try:
                partes.append(est.texto_de_pdf(contenido))
            except Exception:  # un PDF dañado no detiene el resto del correo
                log.info("Correo de avisos: no se pudo leer un PDF adjunto")
    r = cotejar(db, b.organizacion_id, "\n".join(partes), base.hoy(), "correo")
    return {"estado": "ok", "encontrados": r.encontrados, "nuevas": len(r.nuevas)}


# ------------------------------------------------------------------ extensión «Enviar a Nomira»

def _huella(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def crear_token(db: Session, u: m.Usuario, nombre: str) -> tuple[m.AgTokenExtension, str]:
    token = "nmx_ext_" + secrets.token_urlsafe(32)
    t = m.AgTokenExtension(organizacion_id=u.organizacion_id, usuario_id=u.id, token_hash=_huella(token), nombre=nombre[:80])
    db.add(t)
    db.flush()
    return t, token


def usuario_de_token(db: Session, token: str) -> tuple[m.AgTokenExtension, m.Usuario] | None:
    if not token or not token.startswith("nmx_ext_"):
        return None
    t = db.scalar(select(m.AgTokenExtension).where(m.AgTokenExtension.token_hash == _huella(token), m.AgTokenExtension.revocado_en.is_(None)))
    if not t:
        return None
    u = db.get(m.Usuario, t.usuario_id)
    org = db.get(m.Organizacion, t.organizacion_id)
    if not u or not u.activo or u.eliminado_en or u.organizacion_id != t.organizacion_id or not org or org.estado != "activa":
        return None
    if u.rol not in ("administrador", "analista"):
        return None
    return t, u
