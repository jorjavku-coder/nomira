"""Contratos del despacho: redactar desde plantilla, enviar a firma, firmar y descargar el PDF con constancia."""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..deps import auditar, ip_cliente, obtener, puede_editar, usuario_actual
from ..services import correo
from ..services.contratos import base as cb, flujo
from ..services.contratos.plantillas import PLANTILLAS, POR_CLAVE, REVISADO
from ..services.evidencia import solicitudes as sol

router = APIRouter(prefix="/api/contratos", tags=["Contratos y firma electrónica"])


class Nuevo(BaseModel):
    plantilla: str = Field(max_length=60)
    cliente_id: int | None = None
    titulo: str | None = Field(None, max_length=250)


class FirmanteIn(BaseModel):
    rol: str = Field(pattern="^(despacho|cliente|otro)$")
    caracter: str | None = Field(None, max_length=120)
    nombre: str = Field(min_length=3, max_length=200)
    email: str | None = Field(None, max_length=254)
    telefono: str | None = Field(None, max_length=20)
    usuario_id: int | None = None
    verificacion: str = Field("correo", pattern="^(correo|despacho)$")


class Cambio(BaseModel):
    titulo: str | None = Field(None, min_length=3, max_length=250)
    cuerpo: str | None = Field(None, max_length=cb.MAX_TEXTO)
    valores: dict[str, str] | None = None
    cliente_id: int | None = None
    quitar_cliente: bool = False
    mensaje: str | None = Field(None, max_length=2000)
    firmantes: list[FirmanteIn] | None = Field(None, max_length=8)


class Firma(BaseModel):
    nombre_escrito: str = Field(max_length=200)
    firma_png: str = Field(max_length=600_000)
    acepto: bool
    sha256: str = Field(max_length=64)


class PlantillaIn(BaseModel):
    nombre: str = Field(min_length=3, max_length=200)
    materia: str | None = Field(None, max_length=40)
    cuerpo: str = Field(min_length=20, max_length=cb.MAX_TEXTO)


class Motivo(BaseModel):
    motivo: str | None = Field(None, max_length=1000)


def _plantilla_dict(p: dict) -> dict:
    return {"clave": p["clave"], "nombre": p["nombre"], "materia": p.get("materia"), "descripcion": p.get("descripcion"),
            "propia": p.get("propia", False), "campos": [{"clave": k, "etiqueta": cb.etiqueta(k)} for k in cb.campos(p["cuerpo"])]}


def _propias(db: Session, oid: int) -> list[m.CtPlantilla]:
    return list(db.scalars(select(m.CtPlantilla).where(m.CtPlantilla.organizacion_id == oid).order_by(m.CtPlantilla.nombre)))


def _firmante(f: m.CtFirmante) -> dict:
    iso = lambda d: d.isoformat() if d else None  # noqa: E731
    return {"id": f.id, "rol": f.rol, "caracter": f.caracter, "nombre": f.nombre, "email": f.email, "telefono": f.telefono,
            "usuario_id": f.usuario_id, "verificacion": f.verificacion, "estado": f.estado, "abierto_en": iso(f.abierto_en),
            "verificado_en": iso(f.verificado_en), "firmado_en": iso(f.firmado_en), "nombre_escrito": f.nombre_escrito,
            "motivo_rechazo": f.motivo_rechazo, "enlace_activo": bool(f.token_hash)}


def _resumen(c: m.CtContrato, clientes: dict[int, str]) -> dict:
    vencido = c.estado == "en_firma" and c.vence_en and sol._aware(c.vence_en) <= m.ahora()
    return {"id": c.id, "folio": cb.folio(c), "titulo": c.titulo, "estado": c.estado, "estado_texto": cb.ESTADOS[c.estado],
            "vencido": bool(vencido), "cliente_id": c.cliente_id, "cliente": clientes.get(c.cliente_id),
            "firmados": sum(f.estado == "firmado" for f in c.firmantes), "firmantes": len(c.firmantes),
            "pendientes": [f.nombre for f in c.firmantes if f.estado == "pendiente"],
            "creado_en": c.creado_en.isoformat(), "enviado_en": c.enviado_en.isoformat() if c.enviado_en else None,
            "firmado_en": c.firmado_en.isoformat() if c.firmado_en else None}


def _detalle(db: Session, c: m.CtContrato) -> dict:
    cliente = db.get(m.CrCliente, c.cliente_id) if c.cliente_id else None
    d = _resumen(c, {c.cliente_id: cliente.nombre} if cliente else {})
    v = c.valores or {}
    eventos = db.scalars(select(m.CtEvento).where(m.CtEvento.contrato_id == c.id).order_by(m.CtEvento.creado_en, m.CtEvento.id))
    return d | {
        "cuerpo": c.cuerpo, "valores": v, "mensaje": c.mensaje, "plantilla": c.plantilla, "sha256": c.sha256,
        "campos": [{"clave": k, "etiqueta": cb.etiqueta(k), "valor": v.get(k, "")} for k in cb.campos(c.cuerpo)],
        "faltantes": [cb.etiqueta(k) for k in cb.faltantes(c)] if c.estado == "borrador" else [],
        "vista": c.texto_final if c.texto_final else cb.render(c.cuerpo, v, marcar=True),
        "vence_en": c.vence_en.isoformat() if c.vence_en else None, "pdf_final": bool(c.pdf_final),
        "firmantes": [_firmante(f) for f in c.firmantes],
        "eventos": [{"en": e.creado_en.isoformat(), "detalle": e.detalle, "ip": e.ip} for e in eventos],
        "correo_configurado": correo.configurado(),
    }


def _contrato(db: Session, cid: int, u: m.Usuario) -> m.CtContrato:
    return obtener(db, m.CtContrato, cid, u)


def _borrador(c: m.CtContrato) -> None:
    if c.estado != "borrador":
        raise HTTPException(409, "El contrato ya se envió a firma y su texto no se puede cambiar. Duplíquelo para hacer otro.")


# ------------------------------------------------------------------ plantillas

@router.get("/plantillas")
def plantillas(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    propias = [_plantilla_dict({"clave": f"propia:{p.id}", "nombre": p.nombre, "materia": p.materia, "cuerpo": p.cuerpo,
                                "descripcion": "Plantilla de su despacho.", "propia": True}) | {"id": p.id}
               for p in _propias(db, u.organizacion_id)]
    return {"revisado": REVISADO, "nomira": [_plantilla_dict(p) for p in PLANTILLAS], "propias": propias}


@router.post("/plantillas", status_code=201)
def crear_plantilla(d: PlantillaIn, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    p = m.CtPlantilla(organizacion_id=u.organizacion_id, nombre=d.nombre.strip(), materia=d.materia, cuerpo=d.cuerpo,
                      creado_por_id=u.id)
    db.add(p)
    db.flush()
    auditar(db, u, "ct_plantilla_creada", "ct_plantilla", p.id, request=request)
    db.commit()
    return {"id": p.id, "clave": f"propia:{p.id}"}


@router.delete("/plantillas/{pid}")
def borrar_plantilla(pid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    p = obtener(db, m.CtPlantilla, pid, u)
    db.delete(p)
    auditar(db, u, "ct_plantilla_borrada", "ct_plantilla", pid, request=request)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ contratos

@router.get("")
def lista(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    cs = list(db.scalars(select(m.CtContrato).where(m.CtContrato.organizacion_id == u.organizacion_id)
                         .order_by(m.CtContrato.actualizado_en.desc()).limit(500)))
    ids = {c.cliente_id for c in cs if c.cliente_id}
    clientes = {x.id: x.nombre for x in db.scalars(select(m.CrCliente).where(m.CrCliente.id.in_(ids)))} if ids else {}
    return [_resumen(c, clientes) for c in cs]


@router.post("", status_code=201)
def nuevo(d: Nuevo, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    if d.plantilla.startswith("propia:"):
        try:
            p = obtener(db, m.CtPlantilla, int(d.plantilla.split(":", 1)[1]), u)
        except ValueError:
            raise HTTPException(404, "No existe esa plantilla.")
        base = {"titulo": p.nombre, "cuerpo": p.cuerpo}
    elif d.plantilla in POR_CLAVE:
        base = POR_CLAVE[d.plantilla]
    else:
        raise HTTPException(404, "No existe esa plantilla.")
    cliente = obtener(db, m.CrCliente, d.cliente_id, u) if d.cliente_id else None
    c = m.CtContrato(organizacion_id=u.organizacion_id, cliente_id=cliente.id if cliente else None,
                     titulo=(d.titulo or base["titulo"]).strip(), plantilla=d.plantilla, cuerpo=base["cuerpo"],
                     valores=cb.valores_iniciales(db, u, cliente), creado_por_id=u.id)
    c.firmantes.append(m.CtFirmante(organizacion_id=u.organizacion_id, orden=0, rol="despacho", caracter="El prestador",
                                    nombre=u.nombre or u.email, email=u.email, usuario_id=u.id, verificacion="sesion"))
    if cliente:
        c.firmantes.append(m.CtFirmante(organizacion_id=u.organizacion_id, orden=1, rol="cliente", caracter="El cliente",
                                        nombre=cliente.nombre, email=cliente.email, telefono=cliente.telefono,
                                        verificacion="correo" if cliente.email else "despacho"))
    db.add(c)
    db.flush()
    cb.evento(db, c, "creado", f"{u.nombre or u.email} creó el borrador.")
    auditar(db, u, "contrato_creado", "ct_contrato", c.id, {"plantilla": d.plantilla}, request)
    db.commit()
    return _detalle(db, c)


@router.get("/{cid}")
def ver(cid: int, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    return _detalle(db, _contrato(db, cid, u))


@router.patch("/{cid}")
def cambiar(cid: int, d: Cambio, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    _borrador(c)
    if d.titulo is not None:
        c.titulo = d.titulo.strip()
    if d.cuerpo is not None:
        c.cuerpo = d.cuerpo
    if d.valores is not None:
        c.valores = {k[:40]: str(v)[:2000] for k, v in d.valores.items()}
    if d.quitar_cliente:
        c.cliente_id = None
    elif d.cliente_id is not None:
        c.cliente_id = obtener(db, m.CrCliente, d.cliente_id, u).id
    if d.mensaje is not None:
        c.mensaje = d.mensaje.strip() or None
    if d.firmantes is not None:
        c.firmantes.clear()
        db.flush()
        for i, f in enumerate(d.firmantes):
            email = (f.email or "").strip().lower() or None
            if email and not sol.email_valido(email):
                raise HTTPException(422, f"El correo de {f.nombre} no es válido.")
            usuario = None
            if f.rol == "despacho":
                usuario = obtener(db, m.Usuario, f.usuario_id or u.id, u)
                email = usuario.email
            c.firmantes.append(m.CtFirmante(
                organizacion_id=u.organizacion_id, orden=i, rol=f.rol, caracter=(f.caracter or "").strip() or None,
                nombre=" ".join(f.nombre.split()), email=email, telefono=(f.telefono or "").strip() or None,
                usuario_id=usuario.id if usuario else None, verificacion="sesion" if usuario else f.verificacion))
    db.commit()
    return _detalle(db, c)


@router.delete("/{cid}")
def borrar(cid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    _borrador(c)
    db.delete(c)
    auditar(db, u, "contrato_borrado", "ct_contrato", cid, request=request)
    db.commit()
    return {"ok": True}


@router.post("/{cid}/duplicar", status_code=201)
def duplicar(cid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    o = _contrato(db, cid, u)
    c = m.CtContrato(organizacion_id=u.organizacion_id, cliente_id=o.cliente_id, titulo=o.titulo, plantilla=o.plantilla,
                     cuerpo=o.cuerpo, valores=dict(o.valores or {}), mensaje=o.mensaje, creado_por_id=u.id)
    for f in o.firmantes:
        c.firmantes.append(m.CtFirmante(organizacion_id=u.organizacion_id, orden=f.orden, rol=f.rol, caracter=f.caracter,
                                        nombre=f.nombre, email=f.email, telefono=f.telefono, usuario_id=f.usuario_id,
                                        verificacion=f.verificacion))
    db.add(c)
    db.flush()
    cb.evento(db, c, "creado", f"{u.nombre or u.email} creó el borrador como copia de {cb.folio(o)}.")
    auditar(db, u, "contrato_duplicado", "ct_contrato", c.id, {"de": o.id}, request)
    db.commit()
    return _detalle(db, c)


@router.post("/{cid}/enviar")
def enviar(cid: int, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    """Cierra el texto (huella SHA-256), genera el PDF para firma y crea un enlace por firmante externo."""
    c = _contrato(db, cid, u)
    _borrador(c)
    falta = cb.faltantes(c)
    if falta:
        raise HTTPException(422, "Faltan datos por llenar: " + ", ".join(cb.etiqueta(k) for k in falta) + ".")
    texto = cb.render(c.cuerpo, c.valores).strip()
    if len(texto) < 50:
        raise HTTPException(422, "El contrato está casi vacío. Escriba o pegue su texto.")
    if not c.firmantes:
        raise HTTPException(422, "Agregue al menos un firmante.")
    if not any(f.rol != "despacho" for f in c.firmantes):
        raise HTTPException(422, "Agregue al cliente (o a la otra parte) como firmante.")
    for f in c.firmantes:
        if f.rol != "despacho" and f.verificacion == "correo" and not f.email:
            raise HTTPException(422, f"{f.nombre} no tiene correo. Escriba su correo o elija «el despacho le dicta el código».")
    c.texto_final, c.sha256 = texto, cb.huella_texto(texto)
    c.estado, c.enviado_en = "en_firma", m.ahora()
    c.vence_en = m.ahora() + timedelta(days=cb.VIGENCIA_DIAS)
    c.pdf_original = cb.escribir(c, "contrato_para_firma.pdf", cb.pdf_original(c))
    cb.evento(db, c, "enviado", f"{u.nombre or u.email} cerró el texto (huella SHA-256 {c.sha256}) y lo envió a firma.",
              ip=ip_cliente(request))
    db.flush()
    enlaces = []
    for f in c.firmantes:
        if f.rol == "despacho":
            continue
        token = cb.nuevo_enlace(f)
        db.flush()
        enviado = flujo.enviar_invitacion(db, c, f, token, u.nombre or u.email)
        enlaces.append({"firmante_id": f.id, "nombre": f.nombre, "telefono": f.telefono, "enlace": cb.enlace(token),
                        "correo_enviado": enviado, "codigo": cb.codigo_despacho(f)})
    auditar(db, u, "contrato_enviado", "ct_contrato", c.id, {"firmantes": len(c.firmantes)}, request)
    db.commit()
    return {"contrato": _detalle(db, c), "enlaces": enlaces}


@router.post("/{cid}/firmantes/{fid}/enlace")
def enlace_nuevo(cid: int, fid: int, request: Request, enviar_correo: bool = False, u: m.Usuario = Depends(puede_editar),
                 db: Session = Depends(get_db)):
    """Genera un enlace nuevo para un firmante (el anterior deja de servir)."""
    c = _contrato(db, cid, u)
    if c.estado != "en_firma":
        raise HTTPException(409, "El contrato no está en firma.")
    f = next((x for x in c.firmantes if x.id == fid), None)
    if not f or f.rol == "despacho" or f.estado != "pendiente":
        raise HTTPException(404, "Ese firmante no tiene firma pendiente.")
    token = cb.nuevo_enlace(f)
    c.vence_en = max(sol._aware(c.vence_en), m.ahora() + timedelta(days=cb.VIGENCIA_DIAS))
    cb.evento(db, c, "enlace_nuevo", f"{u.nombre or u.email} generó un enlace nuevo para {f.nombre}.", f, ip_cliente(request))
    db.flush()
    enviado = flujo.enviar_invitacion(db, c, f, token, u.nombre or u.email) if enviar_correo else False
    auditar(db, u, "contrato_enlace", "ct_contrato", c.id, {"firmante": f.id}, request)
    db.commit()
    return {"firmante_id": f.id, "nombre": f.nombre, "telefono": f.telefono, "enlace": cb.enlace(token),
            "correo_enviado": enviado, "codigo": cb.codigo_despacho(f)}


@router.post("/{cid}/firmar")
def firmar_despacho(cid: int, d: Firma, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    f = next((x for x in c.firmantes if x.rol == "despacho" and x.usuario_id == u.id and x.estado == "pendiente"), None)
    if not f:
        raise HTTPException(403, "Usted no tiene una firma pendiente en este contrato.")
    f.verificado_en = f.abierto_en = m.ahora()
    flujo.firmar(db, c, f, d.nombre_escrito, d.firma_png, d.acepto, d.sha256, ip_cliente(request),
                 request.headers.get("user-agent"))
    auditar(db, u, "contrato_firmado_despacho", "ct_contrato", c.id, request=request)
    db.commit()
    return _detalle(db, c)


@router.post("/{cid}/cancelar")
def cancelar(cid: int, d: Motivo, request: Request, u: m.Usuario = Depends(puede_editar), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if c.estado != "en_firma":
        raise HTTPException(409, "Solo se cancela un contrato que está en firma.")
    c.estado = "cancelado"
    for f in c.firmantes:
        f.token_hash = f.sesion_hash = None
    cb.evento(db, c, "cancelado", f"{u.nombre or u.email} canceló la firma." + (f" Motivo: {d.motivo}" if d.motivo else ""),
              ip=ip_cliente(request))
    auditar(db, u, "contrato_cancelado", "ct_contrato", c.id, request=request)
    db.commit()
    return _detalle(db, c)


@router.get("/{cid}/pdf")
def pdf(cid: int, tipo: str = "final", u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    c = _contrato(db, cid, u)
    if tipo == "borrador":
        if c.estado != "borrador":
            raise HTTPException(409, "Use el PDF para firma o el firmado.")
        c.texto_final = cb.render(c.cuerpo, c.valores, marcar=True)
        datos = cb.pdf_original(c)
        db.rollback()
    else:
        datos = cb.leer(c.pdf_final if tipo == "final" else c.pdf_original)
    if not datos:
        raise HTTPException(404, "Ese PDF todavía no existe.")
    nombre = f"{cb.folio(c)}{'' if tipo == 'final' else '-' + tipo}.pdf"
    return Response(datos, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{nombre}"'})
