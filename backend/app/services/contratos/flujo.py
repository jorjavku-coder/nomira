"""Pasos del contrato que comparten el despacho y la página pública de firma."""
from __future__ import annotations

import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ... import models as m
from ...config import ajustes
from .. import correo, envios, plantillas_correo as pc
from . import base as cb

log = logging.getLogger(__name__)


def firmar(db: Session, c: m.CtContrato, f: m.CtFirmante, nombre_escrito: str, firma_png: str, acepto: bool,
           sha256: str, ip: str | None, agente: str | None) -> None:
    if c.estado != "en_firma":
        raise HTTPException(409, "Este documento ya no está en firma.")
    if f.estado != "pendiente":
        raise HTTPException(409, "Usted ya respondió este documento.")
    if not acepto:
        raise HTTPException(422, "Marque la casilla para aceptar el contenido y firmar por medios electrónicos.")
    if (sha256 or "").lower() != c.sha256:
        raise HTTPException(409, "El documento cambió. Vuelva a cargar la página y revíselo antes de firmar.")
    nombre_escrito = " ".join((nombre_escrito or "").split())[:200]
    if len(nombre_escrito) < 5:
        raise HTTPException(422, "Escriba su nombre completo.")
    f.firma_png = cb.guardar_trazo(c, f, firma_png)
    f.nombre_escrito, f.estado, f.firmado_en = nombre_escrito, "firmado", m.ahora()
    f.ip, f.agente = (ip or None) and ip[:64], (agente or None) and agente[:300]
    f.sesion_hash = f.sesion_expira_en = None
    cb.evento(db, c, "firma", f"Firmó {nombre_escrito} ({f.caracter or cb.ROLES.get(f.rol, '')}) sobre la huella {c.sha256[:16]}…", f, ip)
    db.flush()
    if all(x.estado == "firmado" for x in c.firmantes):
        cerrar(db, c)


def cerrar(db: Session, c: m.CtContrato) -> None:
    c.estado, c.firmado_en = "firmado", max(x.firmado_en for x in c.firmantes)
    for x in c.firmantes:
        x.token_hash = None  # los enlaces dejan de servir; el PDF final llega por correo y lo guarda el despacho
    cb.evento(db, c, "completado", "Firmaron todas las partes. Se generó el documento final con esta constancia.")
    db.flush()
    pdf = cb.pdf_final(db, c)
    c.pdf_final = cb.escribir(c, "contrato_firmado.pdf", pdf)
    c.pdf_final_sha256 = __import__("hashlib").sha256(pdf).hexdigest()
    if c.cliente_id:  # copia en los documentos del cliente
        db.add(m.CrDocumento(organizacion_id=c.organizacion_id, cliente_id=c.cliente_id, tipo="contrato",
                             nombre=f"{c.titulo} (firmado)"[:200], archivo=cb.escribir(c, "copia_cliente.pdf", pdf),
                             tamano=len(pdf), mime="application/pdf", sha256=c.pdf_final_sha256, subido_por_id=c.creado_por_id))
    db.flush()
    destinatarios = sorted({x.email for x in c.firmantes if x.email})
    creador = db.get(m.Usuario, c.creado_por_id) if c.creado_por_id else None
    if creador and creador.email and creador.email not in destinatarios:
        destinatarios.append(creador.email)
    if destinatarios and correo.configurado():
        org = db.get(m.Organizacion, c.organizacion_id)
        asunto, html, texto = pc.contrato_firmado(org.nombre if org else "Nomira", c.titulo, cb.folio(c))
        for d in destinatarios:  # uno por uno: nadie ve el correo de los demás
            envios.registrar_y_enviar(db, "contrato_firmado", [d], asunto, html, texto, organizacion_id=c.organizacion_id,
                                      llave=f"contrato_firmado:{c.id}:{d}",
                                      adjuntos=[(f"{cb.folio(c)}.pdf", pdf, "application/pdf")])


def avisar_rechazo(db: Session, c: m.CtContrato, f: m.CtFirmante) -> None:
    creador = db.get(m.Usuario, c.creado_por_id) if c.creado_por_id else None
    if not (creador and creador.email and correo.configurado()):
        return
    asunto, html, texto = pc.contrato_rechazado(creador.nombre or "", f.nombre, c.titulo, f.motivo_rechazo,
                                                ajustes().url_publica.rstrip("/") + f"/contratos/{c.id}")
    envios.registrar_y_enviar(db, "contrato_rechazado", [creador.email], asunto, html, texto,
                              organizacion_id=c.organizacion_id, llave=f"contrato_rechazado:{c.id}:{f.id}")


def enviar_invitacion(db: Session, c: m.CtContrato, f: m.CtFirmante, token: str, abogado: str) -> bool:
    """Solo si el correo de Nomira está configurado y el firmante tiene correo. Devuelve si se envió."""
    if not (f.email and correo.configurado()):
        return False
    org = db.get(m.Organizacion, c.organizacion_id)
    asunto, html, texto = pc.contrato_para_firma(org.nombre if org else "", abogado, f.nombre, c.titulo, cb.enlace(token),
                                                 cb.local(c.vence_en).date(), c.mensaje)
    r = envios.registrar_y_enviar(db, "contrato_firma", [f.email], asunto, html, texto, organizacion_id=c.organizacion_id)
    ok = bool(r and r.estado == "enviado")
    if ok:
        cb.evento(db, c, "invitacion", f"Se envió el enlace de firma por correo a {f.nombre}.", f)
    return ok
