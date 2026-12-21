"""Correo de avisos y extensión «Enviar a Nomira» (vea services/agenda/avisos_externos.py)."""
from __future__ import annotations

import asyncio
import base64
import binascii
import hmac

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import ajustes
from ..db import get_db
from ..deps import auditar, ip_cliente, puede_editar, solo_admin, usuario_actual
from ..freno import Ventana
from ..services import modulos
from ..services.agenda import avisos_externos as ax, base
from .agenda_estrados import _nombres, _pub_dict

router = APIRouter(prefix="/api/agenda", tags=["Asuntos y plazos · Avisos externos"])
publico = APIRouter(prefix="/api", tags=["Correo entrante y extensión"])
_por_token = Ventana(60, 3600)  # 60 envíos por hora por llave de extensión
_por_ip = Ventana(120, 600)


def _token_dict(t: m.AgTokenExtension) -> dict:
    return {"id": t.id, "nombre": t.nombre, "usos": t.usos, "creado_en": t.creado_en.isoformat(),
            "ultimo_uso_en": t.ultimo_uso_en.isoformat() if t.ultimo_uso_en else None}


@router.get("/avisos-externos")
def estado(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    b = ax.buzon(db, u.organizacion_id)
    db.commit()
    tokens = db.scalars(select(m.AgTokenExtension).where(m.AgTokenExtension.usuario_id == u.id, m.AgTokenExtension.revocado_en.is_(None))
                        .order_by(m.AgTokenExtension.id.desc())).all()
    return {"correo": {"disponible": ax.disponible(), "direccion": ax.direccion(b), "recibidos": b.recibidos, "rechazados": b.rechazados,
                       "ultimo_en": b.ultimo_en.isoformat() if b.ultimo_en else None},
            "extension": {"tokens": [_token_dict(t) for t in tokens], "descarga": "/extension/enviar-a-nomira.zip"},
            "puede_editar": u.rol in ("administrador", "analista"), "es_admin": u.rol == "administrador"}


@router.post("/avisos-externos/correo/cambiar")
def cambiar_correo(request: Request, u: m.Usuario = Depends(solo_admin), db: Session = Depends(get_db)):
    b = ax.cambiar_direccion(db, u.organizacion_id)
    auditar(db, u, "ag_correo_avisos_cambiado", "ag_buzon", b.id, None, request)
    db.commit()
    return {"direccion": ax.direccion(b)}


class TokenIn(BaseModel):
    nombre: str = Field("Chrome", min_length=1, max_length=80)


@router.post("/extension/tokens", status_code=201)
def crear_token(d: TokenIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    vivos = db.scalar(select(m.AgTokenExtension.id).where(m.AgTokenExtension.usuario_id == u.id, m.AgTokenExtension.revocado_en.is_(None))
                      .offset(4).limit(1))
    if vivos:
        raise HTTPException(409, "Ya tiene 5 llaves activas. Revoque alguna que no use.")
    t, token = ax.crear_token(db, u, d.nombre.strip())
    auditar(db, u, "ag_extension_llave_creada", "ag_token_extension", t.id, None, request)
    db.commit()
    return {**_token_dict(t), "token": token}  # la llave solo se muestra esta vez


@router.delete("/extension/tokens/{tid}")
def revocar_token(tid: int, request: Request, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    t = db.get(m.AgTokenExtension, tid)
    if not t or t.organizacion_id != u.organizacion_id or (t.usuario_id != u.id and u.rol != "administrador"):
        raise HTTPException(404, "No encontrado.")
    if not t.revocado_en:
        t.revocado_en = m.ahora()
        auditar(db, u, "ag_extension_llave_revocada", "ag_token_extension", t.id, None, request)
        db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ extensión: enviar la página que el abogado ve

class PaginaIn(BaseModel):
    texto: str = Field(min_length=5, max_length=ax.MAX_TEXTO)
    url: str | None = Field(None, max_length=2000)
    titulo: str | None = Field(None, max_length=300)
    # Lista de acuerdos del PJF (SISE): la extensión manda el órgano y la fecha que el abogado eligió en la consulta
    organo: str | None = Field(None, max_length=10, pattern=r"^\d{1,10}$")
    fecha: str | None = Field(None, max_length=10)


def _fecha_lista(t: str | None):
    """Fecha de la lista elegida en la consulta (dd/mm/aaaa o aaaa-mm-dd), solo si es de los últimos 60 días."""
    import re
    from datetime import date, timedelta
    if not t:
        return None
    m_ = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", t.strip()) or None
    try:
        f = date(int(m_[3]), int(m_[2]), int(m_[1])) if m_ else date.fromisoformat(t.strip())
    except ValueError:
        return None
    hoy = base.hoy()
    return f if hoy - timedelta(days=60) <= f <= hoy else None


@publico.post("/extension/enviar")
def enviar_pagina(d: PaginaIn, request: Request, db: Session = Depends(get_db)):
    auth = request.headers.get("authorization", "")
    par = ax.usuario_de_token(db, auth.removeprefix("Bearer ").strip())
    if not par:
        raise HTTPException(401, "Llave inválida o revocada. Genere una nueva en Nomira → Asuntos y plazos → Estrados.")
    t, u = par
    if _por_token.excedida(str(t.id)):
        raise HTTPException(429, "Demasiados envíos seguidos. Espere unos minutos.")
    _por_token.registrar(str(t.id))
    if "agenda" not in modulos.activos(db, u.organizacion_id):
        raise HTTPException(403, "Su despacho no tiene activo «Asuntos y plazos».")
    vig = ax.vigilancias(db, u.organizacion_id)
    fecha = base.hoy()
    if d.organo:  # SISE: solo los expedientes vigilados de ESE juzgado (el mismo número puede existir en otro)
        vig = [v for v in vig if v.fuente == "pjf" and v.id_sala == d.organo]
        if not vig:
            raise HTTPException(409, "No vigila expedientes de ese juzgado o tribunal. Revise que el órgano coincida con el de su asunto en Nomira.")
        fecha = _fecha_lista(d.fecha) or fecha
    if not vig:
        raise HTTPException(409, "Aún no vigila ningún expediente. En Nomira abra un asunto y active «Vigilar en estrados».")
    r = ax.cotejar(db, u.organizacion_id, d.texto, fecha, "extension", vig=vig, excepto=u.id)
    t.usos += 1
    t.ultimo_uso_en = m.ahora()
    sitio = (d.url or "").split("/")[2][:120] if (d.url or "").startswith("http") and (d.url or "").count("/") >= 2 else None
    auditar(db, u, "ag_extension_envio", "ag_vigilancia", None, {"encontrados": r.encontrados, "sitio": sitio}, request)
    db.commit()
    nombres = _nombres(db, u.organizacion_id)
    return {"revisados": r.revisados, "encontrados": r.encontrados, "ya_registradas": r.repetidas,
            "nuevas": [_pub_dict(db, p, nombres) for p in r.nuevas]}


# ------------------------------------------------------------------ correo entrante (webhook del proveedor)

def _lista(v) -> list[str]:
    if not v:
        return []
    if isinstance(v, str):
        return [x.strip() for x in v.split(",") if x.strip()]
    if isinstance(v, list):
        r = []
        for x in v:
            r += _lista(x.get("Email") or x.get("email") or x.get("address")) if isinstance(x, dict) else _lista(x)
        return r
    return []


def _pdfs(adjuntos) -> list[bytes]:
    r = []
    for a in (adjuntos or [])[:10]:
        if not isinstance(a, dict):
            continue
        nombre = (a.get("Name") or a.get("filename") or "").lower()
        tipo = (a.get("ContentType") or a.get("content_type") or "").lower()
        if "pdf" not in tipo and not nombre.endswith(".pdf"):
            continue
        try:
            r.append(base64.b64decode(a.get("Content") or a.get("content") or "", validate=False))
        except (binascii.Error, ValueError):
            continue
    return r


@publico.post("/correo-entrante")
async def correo_entrante(request: Request, db: Session = Depends(get_db)):
    """Recibe un correo ya interpretado por el proveedor (JSON). Acepta el formato de Postmark Inbound y uno genérico
    {to, from, subject, text, html, attachments:[{filename, content_type, content(base64)}]}."""
    secreto = ajustes().correo_entrante_secreto
    if not ax.disponible():
        raise HTTPException(503, "El correo de avisos no está configurado.")
    if not hmac.compare_digest(request.headers.get("x-nomira-secreto", ""), secreto):
        raise HTTPException(401, "No autorizado.")
    ip = ip_cliente(request) or "?"
    if _por_ip.excedida(ip):
        raise HTTPException(429, "Demasiados correos seguidos.")
    _por_ip.registrar(ip)
    if int(request.headers.get("content-length") or 0) > 25 * 1024 * 1024:
        raise HTTPException(413, "Correo demasiado grande.")
    try:
        j = await request.json()
    except ValueError:
        raise HTTPException(422, "Se esperaba JSON.")
    if not isinstance(j, dict):
        raise HTTPException(422, "Se esperaba un objeto JSON.")
    para = _lista(j.get("ToFull")) + _lista(j.get("To")) + _lista(j.get("to")) + _lista(j.get("OriginalRecipient")) + _lista(j.get("CcFull"))
    remitente = j.get("From") or j.get("from") or ""
    if isinstance(remitente, dict):
        remitente = remitente.get("Email") or remitente.get("email") or remitente.get("address") or ""
    r = await asyncio.to_thread(ax.procesar_correo, db, para, str(remitente), str(j.get("Subject") or j.get("subject") or ""),
                           str(j.get("TextBody") or j.get("text") or ""), str(j.get("HtmlBody") or j.get("html") or ""),
                           _pdfs(j.get("Attachments") or j.get("attachments")))
    return r


# ------------------------------------------------------------------ correo entrante por Resend (Receiving)

RESEND_API = "https://api.resend.com"
TOLERANCIA_SEG = 5 * 60


def firma_resend_valida(cuerpo: bytes, msg_id: str, marca: str, firmas: str, secreto: str, ahora: float | None = None) -> bool:
    """Firma Svix: HMAC-SHA256 (llave = base64 del secreto sin «whsec_») sobre «id.timestamp.cuerpo»; se acepta
    cualquiera de las firmas «v1,…» del encabezado. Se rechazan mensajes de hace más de 5 minutos."""
    import hashlib
    import time
    if not (msg_id and marca and firmas and secreto.startswith("whsec_")):
        return False
    try:
        if abs((ahora or time.time()) - int(marca)) > TOLERANCIA_SEG:
            return False
        llave = base64.b64decode(secreto.removeprefix("whsec_"))
    except (ValueError, binascii.Error):
        return False
    esperada = base64.b64encode(hmac.new(llave, f"{msg_id}.{marca}.".encode() + cuerpo, hashlib.sha256).digest()).decode()
    return any(hmac.compare_digest(esperada, f.split(",", 1)[1]) for f in firmas.split() if f.startswith("v1,"))


def _resend_get(ruta: str) -> dict:
    import httpx
    r = httpx.get(f"{RESEND_API}{ruta}", headers={"Authorization": f"Bearer {ax.llave_recepcion()}"}, timeout=20)
    r.raise_for_status()
    return r.json()


def _resend_correo(email_id: str) -> tuple[dict, list[bytes]]:
    """Contenido del correo y sus PDF (máximo 5, de 15 MB cada uno)."""
    import httpx
    correo = _resend_get(f"/emails/receiving/{email_id}")
    pdfs = []
    for a in (correo.get("attachments") or [])[:10]:
        nombre, tipo = (a.get("filename") or "").lower(), (a.get("content_type") or "").lower()
        if ("pdf" not in tipo and not nombre.endswith(".pdf")) or (a.get("size") or 0) > ax.MAX_PDF or len(pdfs) >= 5:
            continue
        url = _resend_get(f"/emails/receiving/{email_id}/attachments/{a['id']}").get("download_url")
        if url and url.startswith("https://"):
            r = httpx.get(url, timeout=60)
            if r.status_code == 200 and len(r.content) <= ax.MAX_PDF:
                pdfs.append(r.content)
    return correo, pdfs


@publico.post("/correo-entrante/resend")
async def correo_entrante_resend(request: Request, db: Session = Depends(get_db)):
    """Webhook «email.received» de Resend: verifica la firma, lee el correo con la API de Resend y lo coteja."""
    a = ajustes()
    if not (ax.dominio() and a.resend_webhook_secreto and ax.llave_recepcion()):
        raise HTTPException(503, "El correo de avisos no está configurado.")
    cuerpo = await request.body()
    if len(cuerpo) > 1024 * 1024:
        raise HTTPException(413, "Evento demasiado grande.")
    h = request.headers
    if not firma_resend_valida(cuerpo, h.get("svix-id", ""), h.get("svix-timestamp", ""), h.get("svix-signature", ""), a.resend_webhook_secreto):
        raise HTTPException(401, "Firma inválida.")
    import json
    try:
        evento = json.loads(cuerpo)
    except ValueError:
        raise HTTPException(422, "Se esperaba JSON.")
    datos = evento.get("data") or {}
    if evento.get("type") != "email.received" or not datos.get("email_id"):
        return {"estado": "ignorado"}
    try:
        correo, pdfs = await asyncio.to_thread(_resend_correo, str(datos["email_id"]))
    except Exception:
        import logging
        logging.getLogger("nomira.avisos_externos").warning("Correo de avisos: no se pudo leer el correo en Resend")
        raise HTTPException(502, "No se pudo leer el correo en Resend.")  # Resend reintenta
    para = _lista(datos.get("to")) + _lista(correo.get("to")) + _lista(datos.get("received_for"))
    return await asyncio.to_thread(ax.procesar_correo, db, para, str(correo.get("from") or datos.get("from") or ""),
                                   str(correo.get("subject") or ""), str(correo.get("text") or ""), str(correo.get("html") or ""), pdfs)
