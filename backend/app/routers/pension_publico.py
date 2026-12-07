"""Mi pensión ISSEMYM: servicio para pensionados (clientes finales, NO despachos).

El pensionado entra con un código que llega a su correo, sube sus talones, ve una vista previa gratis,
paga el informe completo y, si quiere, se suscribe para revisar cada talón nuevo. Al final puede pedir que
un abogado aliado lo contacte; solo se comparte su informe si lo autoriza expresamente.
La sesión viaja en el encabezado X-Sesion.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import ajustes
from ..db import get_db
from ..deps import ip_cliente
from ..freno import Ventana
from ..services import envios, plantillas_correo
from ..services.comercial import stripe as st
from ..services.evidencia import solicitudes as sol
from ..services.pension import acceso
from ..services.pension import base as pn

router = APIRouter(prefix="/api/mi-pension", tags=["Mi pensión ISSEMYM (pública)"])
_codigos_ip = Ventana(10, 3600)
_fallos_ip = Ventana(20, 3600)
_subidas_ip = Ventana(40, 3600)


def _freno(v: Ventana, request: Request) -> None:
    ip = ip_cliente(request) or "?"
    if v.excedida(ip):
        raise HTTPException(429, "Demasiadas solicitudes. Intente más tarde.")
    v.registrar(ip)


def _cuenta(db: Session, x_sesion: str | None) -> m.PnCuenta:
    c = acceso.cuenta_de_sesion(db, x_sesion)
    if not c:
        raise HTTPException(401, "Su sesión terminó. Vuelva a entrar con el código de su correo.")
    return c


def cuenta_actual(x_sesion: str | None = Header(None), db: Session = Depends(get_db)) -> m.PnCuenta:
    """Como dependencia: se revisa la sesión antes de validar el cuerpo (sin sesión siempre es 401)."""
    return _cuenta(db, x_sesion)


def _revision(db: Session, c: m.PnCuenta, rid: int) -> m.PnRevision:
    r = db.get(m.PnRevision, rid)
    if not r or r.cuenta_id != c.id:
        raise HTTPException(404, "No existe esa revisión.")
    return r


def _err(e: pn.ErrorPension) -> HTTPException:
    return HTTPException(422, str(e))


@router.get("/precios")
def precios():
    return {"informe": str(pn.precio_informe()), "mensual": str(pn.precio_mensual()), "iva_incluido": True,
            "max_talones": pn.MAX_TALONES, "dias_archivos": pn.DIAS_ARCHIVOS}


class PedirCodigo(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    acepto_privacidad: bool = False


@router.post("/codigo")
def pedir_codigo(d: PedirCodigo, request: Request, db: Session = Depends(get_db)):
    _freno(_codigos_ip, request)
    email = d.email.strip().lower()
    if not sol.email_valido(email):
        raise HTTPException(422, "Escriba un correo válido.")
    c = db.scalar(select(m.PnCuenta).where(func.lower(m.PnCuenta.email) == email))
    if not c:
        if not d.acepto_privacidad:
            raise HTTPException(422, "Para crear su cuenta debe aceptar el aviso de privacidad.")
        c = m.PnCuenta(email=email)
        db.add(c)
        db.flush()
    motivo = acceso.puede_pedir_codigo(c)
    if motivo:
        raise HTTPException(429, motivo)
    cod = acceso.nuevo_codigo(c)
    db.commit()
    asunto, html, texto = plantillas_correo.codigo_verificacion("Mi pensión · Nomira", cod, sol.CODIGO_MINUTOS, portal=True)
    r = envios.registrar_y_enviar(db, "pn_codigo", [email], asunto, html, texto)
    if r is not None and r.estado != "enviado":
        raise HTTPException(503, "No pudimos enviar el código en este momento. Intente en unos minutos.")
    return {"enviado": True, "email": sol.enmascarar(email), "minutos": sol.CODIGO_MINUTOS}


class Verificar(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    codigo: str = Field(min_length=4, max_length=12)


@router.post("/verificar")
def verificar(d: Verificar, request: Request, db: Session = Depends(get_db)):
    ip = ip_cliente(request) or "?"
    if _fallos_ip.excedida(ip):
        raise HTTPException(429, "Demasiados intentos. Espere una hora.")
    c = db.scalar(select(m.PnCuenta).where(func.lower(m.PnCuenta.email) == d.email.strip().lower()))
    if not c or c.borrada_en or not acceso.verificar_codigo(c, d.codigo):
        db.commit()
        _fallos_ip.registrar(ip)
        raise HTTPException(422, "El código no es correcto o ya venció.")
    db.commit()
    return {"sesion": acceso.crear_sesion(c)}


@router.get("/yo")
def yo(x_sesion: str | None = Header(None), db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)
    s = pn.suscripcion_activa(db, c.id)
    revs = db.scalars(select(m.PnRevision).where(m.PnRevision.cuenta_id == c.id).order_by(m.PnRevision.id.desc()).limit(30))
    return {"email": sol.enmascarar(c.email), "nombre": c.nombre,
            "suscripcion": {"estado": s.estado, "total_mensual": str(s.total_mensual), "cancelar_al_final": s.cancelar_al_final} if s else None,
            "puede_suscribirse": pn.tiene_informe_pagado(db, c.id) and not s,
            "revisiones": [{"id": r.id, "tipo": r.tipo, "estado": r.estado, "creado_en": r.creado_en.isoformat()} for r in revs],
            "precios": precios()}


@router.get("/historial")
def historial(c: m.PnCuenta = Depends(cuenta_actual), db: Session = Depends(get_db)):
    return pn.historial(db, c)


class NuevaRevision(BaseModel):
    tipo: str = "informe"


@router.post("/revisiones", status_code=201)
def crear_revision(d: NuevaRevision, c: m.PnCuenta = Depends(cuenta_actual), db: Session = Depends(get_db)):
    if d.tipo not in ("informe", "seguimiento"):
        raise HTTPException(422, "Tipo no válido.")
    abierta = db.scalar(select(m.PnRevision).where(m.PnRevision.cuenta_id == c.id, m.PnRevision.tipo == "informe",
                                                   m.PnRevision.estado.in_(("borrador", "pendiente_pago"))).order_by(m.PnRevision.id.desc()).limit(1))
    if d.tipo == "informe" and abierta:
        return pn.revision_dict(db, abierta)  # se continúa la que ya estaba empezada
    try:
        r = pn.nueva_revision(db, c, d.tipo)
    except pn.ErrorPension as e:
        raise _err(e)
    db.commit()
    return pn.revision_dict(db, r)


@router.get("/revisiones/{rid}")
def ver_revision(rid: int, x_sesion: str | None = Header(None), db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)
    return pn.revision_dict(db, _revision(db, c, rid))


@router.post("/revisiones/{rid}/talones", status_code=201)
async def subir_talon(rid: int, request: Request, archivo: UploadFile | None = File(None), x_sesion: str | None = Header(None),
                      db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)  # la sesión se revisa antes que cualquier otra cosa
    _freno(_subidas_ip, request)
    r = _revision(db, c, rid)
    if archivo is None:
        raise HTTPException(422, "Elija el archivo de su talón.")
    datos = await archivo.read(pn.MAX_BYTES + 1)
    try:
        pn.agregar_talon(db, r, archivo.filename or "talon", datos)
    except pn.ErrorPension as e:
        db.rollback()
        raise _err(e)
    db.commit()
    return pn.revision_dict(db, r)


@router.delete("/revisiones/{rid}/talones/{tid}")
def quitar_talon(rid: int, tid: int, x_sesion: str | None = Header(None), db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)
    r = _revision(db, c, rid)
    t = db.get(m.PnTalon, tid)
    if not t or t.revision_id != r.id:
        raise HTTPException(404, "No existe ese talón.")
    try:
        pn.quitar_talon(db, r, t)
    except pn.ErrorPension as e:
        raise _err(e)
    db.commit()
    return pn.revision_dict(db, r)


@router.post("/revisiones/{rid}/pagar")
def pagar(rid: int, x_sesion: str | None = Header(None), db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)
    r = _revision(db, c, rid)
    if r.tipo != "informe" or r.estado not in ("borrador", "pendiente_pago"):
        raise HTTPException(409, "Esta revisión no está pendiente de pago.")
    if not pn.analisis.vista_previa(pn.talones(db, r))["puede_pagar"]:
        raise HTTPException(422, "Primero suba al menos un talón que podamos leer. Solo se cobra si se pudo leer.")
    base = ajustes().url_publica.rstrip("/")
    try:
        s = st.crear_checkout(nombre="Informe de mi pensión ISSEMYM (Nomira)", total=r.total, email=c.email,
                              url_exito=f"{base}/mi-pension/app?pago=ok&revision={r.id}", url_cancelar=f"{base}/mi-pension/app?pago=cancelado&revision={r.id}",
                              idempotencia=f"nomira-pn-{r.id}-{m.ahora().strftime('%Y%m%d%H%M')}", referencia=f"pn-{r.id}",
                              metadata={"tipo": "pension_informe", "revision": str(r.id)})
    except st.StripeError as e:
        raise HTTPException(502, str(e))
    r.stripe_sesion, r.estado = s["id"], "pendiente_pago"
    db.commit()
    return {"url": s["url"]}


@router.post("/suscripcion")
def suscribirse(x_sesion: str | None = Header(None), db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)
    if pn.suscripcion_activa(db, c.id):
        raise HTTPException(409, "Ya tiene la suscripción activa.")
    if not pn.tiene_informe_pagado(db, c.id):
        raise HTTPException(409, "La suscripción mensual se ofrece después del primer informe.")
    s = m.PnSuscripcion(cuenta_id=c.id, total_mensual=pn.precio_mensual())
    db.add(s)
    db.flush()
    base = ajustes().url_publica.rstrip("/")
    try:
        ses = st.crear_suscripcion(nombre="Mi pensión ISSEMYM: revisión de cada talón (Nomira)", total_mensual=s.total_mensual, email=c.email,
                                   url_exito=f"{base}/mi-pension/app?suscripcion=ok", url_cancelar=f"{base}/mi-pension/app?suscripcion=cancelada",
                                   idempotencia=f"nomira-pn-sus-{s.id}", referencia=f"pn-sus-{s.id}",
                                   metadata={"tipo": "pension_suscripcion", "suscripcion": str(s.id)})
    except st.StripeError as e:
        db.rollback()
        raise HTTPException(502, str(e))
    s.stripe_sesion = ses["id"]
    db.commit()
    return {"url": ses["url"]}


@router.post("/suscripcion/cancelar")
def cancelar_suscripcion(x_sesion: str | None = Header(None), db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)
    s = pn.suscripcion_activa(db, c.id)
    if not s or not s.stripe_suscripcion:
        raise HTTPException(404, "No tiene una suscripción activa.")
    try:
        st.cancelar_al_final(s.stripe_suscripcion)
    except st.StripeError as e:
        raise HTTPException(502, str(e))
    s.cancelar_al_final = True
    db.commit()
    return {"ok": True, "mensaje": "Su suscripción sigue hasta el fin del mes pagado y ya no se cobrará otra vez."}


class Abogado(BaseModel):
    nombre: str = Field(min_length=2, max_length=200)
    telefono: str | None = Field(None, max_length=20)
    mensaje: str | None = Field(None, max_length=2000)
    autorizo_compartir: bool = False


@router.post("/revisiones/{rid}/abogado", status_code=201)
def pedir_abogado(rid: int, d: Abogado, c: m.PnCuenta = Depends(cuenta_actual), db: Session = Depends(get_db)):
    r = _revision(db, c, rid)
    if r.estado not in ("pagada", "incluida"):
        raise HTTPException(409, "Primero obtenga su informe.")
    if not d.autorizo_compartir:
        raise HTTPException(422, "Para que un abogado lo contacte, necesitamos su autorización para compartirle su informe.")
    if db.scalar(select(func.count()).select_from(m.PnSolicitudAbogado).where(m.PnSolicitudAbogado.revision_id == r.id)):
        raise HTTPException(409, "Ya pidió que un abogado lo contacte sobre este informe.")
    s = m.PnSolicitudAbogado(cuenta_id=c.id, revision_id=r.id, nombre=d.nombre.strip(), telefono=(d.telefono or "").strip() or None,
                             mensaje=(d.mensaje or "").strip() or None)
    db.add(s)
    db.flush()
    c.nombre = c.nombre or s.nombre
    pn.asignar(db, s)  # despacho aliado o red de despachos del Estado de México; si no hay, el equipo de Nomira la asigna
    db.commit()
    return {"ok": True, "mensaje": "Listo. Un abogado aliado le escribirá o llamará. Sus honorarios se acuerdan directamente con él."}


@router.delete("/cuenta")
def borrar_cuenta(x_sesion: str | None = Header(None), db: Session = Depends(get_db)):
    c = _cuenta(db, x_sesion)
    s = pn.suscripcion_activa(db, c.id)
    if s and s.stripe_suscripcion and not s.cancelar_al_final:
        try:
            st.cancelar_al_final(s.stripe_suscripcion)
            s.cancelar_al_final = True
        except st.StripeError:
            raise HTTPException(502, "No pudimos cancelar su suscripción en este momento. Intente más tarde.")
    pn.borrar_cuenta(db, c)
    db.commit()
    return {"ok": True}
