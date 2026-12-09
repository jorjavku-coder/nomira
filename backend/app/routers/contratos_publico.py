"""Firma pública de contratos (sin cuenta). El token del enlace viaja en X-Enlace; tras comprobar el código, la sesión
de firma en X-Sesion-Firma. Quien tiene el enlace ve el texto del contrato y los nombres de los firmantes, nada más."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..deps import ip_cliente
from ..freno import Ventana
from ..services import correo, envios, modulos, plantillas_correo as pc
from ..services.contratos import base as cb, flujo
from ..services.evidencia import solicitudes as sol

router = APIRouter(prefix="/api/firma", tags=["Contratos — firma pública"])
_fallos_ip = Ventana(30, 900)
_codigos_ip = Ventana(12, 3600)


class Codigo(BaseModel):
    codigo: str = Field(max_length=12)


class Firma(BaseModel):
    nombre_escrito: str = Field(max_length=200)
    firma_png: str = Field(max_length=600_000)
    acepto: bool
    sha256: str = Field(max_length=64)


class Rechazo(BaseModel):
    motivo: str | None = Field(None, max_length=1000)


def _acceso(db: Session, request: Request, token: str | None) -> tuple[m.CtFirmante, m.CtContrato, m.Organizacion]:
    ip = ip_cliente(request) or "?"
    if _fallos_ip.excedida(ip):
        raise HTTPException(429, "Demasiados intentos. Espere unos minutos.")
    f = db.scalar(select(m.CtFirmante).where(m.CtFirmante.token_hash == sol.huella(token))) if token and 20 <= len(token) <= 100 else None
    if f is None:
        _fallos_ip.registrar(ip)
        raise HTTPException(404, "El enlace no es válido o ya se usó. Si ya firmó, revise su correo; si no, pida uno nuevo al despacho.")
    c = f.contrato
    org = db.get(m.Organizacion, c.organizacion_id)
    if not org or org.estado != "activa" or "contratos" not in modulos.activos(db, c.organizacion_id):
        raise HTTPException(410, "Este enlace ya no está disponible.")
    if c.estado in ("cancelado", "rechazado"):
        raise HTTPException(410, "El despacho canceló esta firma o una de las partes la rechazó.")
    if c.estado == "en_firma" and sol._aware(c.vence_en) <= m.ahora():
        raise HTTPException(410, "Este enlace venció. Pida uno nuevo al despacho.")
    return f, c, org


def _sesion(f: m.CtFirmante, s: str | None) -> None:
    if not cb.sesion_valida(f, s):
        raise HTTPException(401, "Compruebe su identidad con el código para continuar.")


@router.post("/estado")
def estado(request: Request, x_enlace: str | None = Header(None), x_sesion_firma: str | None = Header(None),
           db: Session = Depends(get_db)):
    f, c, org = _acceso(db, request, x_enlace)
    if not f.abierto_en:
        f.abierto_en = m.ahora()
        cb.evento(db, c, "abierto", f"{f.nombre} abrió el documento.", f, ip_cliente(request))
        db.commit()
    return {"despacho": org.nombre, "titulo": c.titulo, "folio": cb.folio(c), "texto": c.texto_final, "sha256": c.sha256,
            "estado": c.estado, "mi_estado": f.estado, "nombre": f.nombre, "caracter": f.caracter,
            "verificacion": f.verificacion, "email": sol.enmascarar(f.email) if f.email else None,
            "verificado": cb.sesion_valida(f, x_sesion_firma), "vence_en": c.vence_en.isoformat() if c.vence_en else None,
            "firmantes": [{"nombre": x.nombre, "caracter": x.caracter, "firmado": x.estado == "firmado"} for x in c.firmantes]}


@router.post("/codigo")
def pedir_codigo(request: Request, x_enlace: str | None = Header(None), db: Session = Depends(get_db)):
    f, c, org = _acceso(db, request, x_enlace)
    if f.estado != "pendiente" or c.estado != "en_firma":
        raise HTTPException(409, "Este documento ya no está pendiente de su firma.")
    if f.verificacion == "despacho":
        return {"ok": True, "medio": "despacho"}
    ip = ip_cliente(request) or "?"
    if _codigos_ip.excedida(ip):
        raise HTTPException(429, "Demasiados códigos. Espere unos minutos.")
    if not (f.email and correo.configurado()):
        raise HTTPException(503, "Por ahora no podemos enviar el código por correo. Pida al despacho que le dicte su código.")
    _codigos_ip.registrar(ip)
    codigo = cb.nuevo_codigo(f)
    cb.evento(db, c, "codigo", f"Se envió un código de verificación al correo de {f.nombre}.", f, ip)
    db.commit()
    asunto, html, texto = pc.contrato_codigo(org.nombre, c.titulo, codigo, cb.CODIGO_MINUTOS)
    envios.registrar_y_enviar(db, "contrato_codigo", [f.email], asunto, html, texto, organizacion_id=c.organizacion_id)
    return {"ok": True, "medio": "correo", "email": sol.enmascarar(f.email)}


@router.post("/verificar")
def verificar(d: Codigo, request: Request, x_enlace: str | None = Header(None), db: Session = Depends(get_db)):
    f, c, _ = _acceso(db, request, x_enlace)
    if f.estado != "pendiente" or c.estado != "en_firma":
        raise HTTPException(409, "Este documento ya no está pendiente de su firma.")
    ok = cb.verificar_codigo(f, d.codigo)
    if not ok:
        db.commit()
        _fallos_ip.registrar(ip_cliente(request) or "?")
        raise HTTPException(422, "El código no es correcto o ya venció.")
    s = cb.abrir_sesion(f)
    medio = "el código enviado a su correo" if f.verificacion == "correo" else "el código que le dio el despacho"
    cb.evento(db, c, "verificado", f"{f.nombre} comprobó su identidad con {medio}.", f, ip_cliente(request))
    db.commit()
    return {"sesion": s}


@router.post("/firmar")
def firmar(d: Firma, request: Request, x_enlace: str | None = Header(None), x_sesion_firma: str | None = Header(None),
           db: Session = Depends(get_db)):
    f, c, _ = _acceso(db, request, x_enlace)
    _sesion(f, x_sesion_firma)
    flujo.firmar(db, c, f, d.nombre_escrito, d.firma_png, d.acepto, d.sha256, ip_cliente(request),
                 request.headers.get("user-agent"))
    db.commit()
    return {"ok": True, "completo": c.estado == "firmado", "pendientes": [x.nombre for x in c.firmantes if x.estado == "pendiente"],
            "correo": bool(f.email and correo.configurado())}


@router.post("/rechazar")
def rechazar(d: Rechazo, request: Request, x_enlace: str | None = Header(None), x_sesion_firma: str | None = Header(None),
             db: Session = Depends(get_db)):
    f, c, _ = _acceso(db, request, x_enlace)
    _sesion(f, x_sesion_firma)
    if f.estado != "pendiente" or c.estado != "en_firma":
        raise HTTPException(409, "Este documento ya no está pendiente de su firma.")
    f.estado, f.motivo_rechazo = "rechazado", (d.motivo or "").strip() or None
    c.estado = "rechazado"
    for x in c.firmantes:
        x.token_hash = x.sesion_hash = None
    cb.evento(db, c, "rechazado", f"{f.nombre} rechazó firmar." + (f" Motivo: {f.motivo_rechazo}" if f.motivo_rechazo else ""),
              f, ip_cliente(request))
    db.commit()
    flujo.avisar_rechazo(db, c, f)
    return {"ok": True}


@router.post("/pdf")
def pdf(request: Request, x_enlace: str | None = Header(None), x_sesion_firma: str | None = Header(None),
        db: Session = Depends(get_db)):
    """PDF del documento para firma (antes de firmar, para leerlo con calma o imprimirlo)."""
    f, c, _ = _acceso(db, request, x_enlace)
    datos = cb.leer(c.pdf_original)
    if not datos:
        raise HTTPException(404, "El PDF no está disponible.")
    return Response(datos, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{cb.folio(c)}-para-firma.pdf"'})
