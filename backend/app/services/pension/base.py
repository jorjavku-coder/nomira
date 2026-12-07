"""Revisiones, talones, pagos, suscripción, solicitudes de abogado y borrado de datos de Mi pensión ISSEMYM."""
from __future__ import annotations

import hashlib
import logging
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pymupdf
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...config import ajustes
from . import analisis

log = logging.getLogger("nomira.pension")

MAX_TALONES = 6
MAX_BYTES = 8 * 1024 * 1024
DIAS_ARCHIVOS = 90  # los talones (archivos) se borran 90 días después del informe; la lectura se conserva
DIAS_BORRADOR = 30  # una revisión que nunca se pagó se borra completa a los 30 días
SEGUIMIENTOS_POR_MES = 4


class ErrorPension(Exception):
    pass


def precio_informe() -> Decimal:
    return Decimal(ajustes().pension_precio_informe)


def precio_mensual() -> Decimal:
    return Decimal(ajustes().pension_precio_mensual)


def carpeta(cuenta_id: int) -> Path:
    p = Path(ajustes().storage_dir) / "pensionados" / str(cuenta_id)
    p.mkdir(parents=True, exist_ok=True)
    return p


def suscripcion_activa(db: Session, cuenta_id: int) -> m.PnSuscripcion | None:
    return db.scalar(select(m.PnSuscripcion).where(m.PnSuscripcion.cuenta_id == cuenta_id, m.PnSuscripcion.estado.in_(("activa", "pago_fallido")))
                     .order_by(m.PnSuscripcion.id.desc()).limit(1))


def tiene_informe_pagado(db: Session, cuenta_id: int) -> bool:
    return bool(db.scalar(select(func.count()).select_from(m.PnRevision).where(m.PnRevision.cuenta_id == cuenta_id,
                                                                               m.PnRevision.estado == "pagada")))


def nueva_revision(db: Session, c: m.PnCuenta, tipo: str) -> m.PnRevision:
    if tipo == "seguimiento":
        if not suscripcion_activa(db, c.id):
            raise ErrorPension("Las revisiones de seguimiento son parte de la suscripción mensual.")
        hace_un_mes = m.ahora() - timedelta(days=30)
        n = db.scalar(select(func.count()).select_from(m.PnRevision).where(m.PnRevision.cuenta_id == c.id, m.PnRevision.tipo == "seguimiento",
                                                                           m.PnRevision.creado_en >= hace_un_mes))
        if n >= SEGUIMIENTOS_POR_MES:
            raise ErrorPension(f"La suscripción incluye {SEGUIMIENTOS_POR_MES} revisiones al mes.")
        r = m.PnRevision(cuenta_id=c.id, tipo="seguimiento", estado="incluida")
    else:
        r = m.PnRevision(cuenta_id=c.id, tipo="informe", estado="borrador", total=precio_informe())
    db.add(r)
    db.flush()
    return r


def _a_pdf(datos: bytes) -> bytes:
    """Acepta PDF o foto (JPG/PNG). Una foto se convierte a PDF para leerla con el mismo lector."""
    if datos[:4] == b"%PDF":
        return datos
    if datos[:3] == b"\xff\xd8\xff" or datos[:8] == b"\x89PNG\r\n\x1a\n":
        with pymupdf.open(stream=datos) as img:
            return img.convert_to_pdf()
    raise ErrorPension("Suba su talón en PDF o como foto (JPG o PNG).")


def agregar_talon(db: Session, r: m.PnRevision, nombre: str, datos: bytes) -> m.PnTalon:
    if r.estado not in ("borrador", "incluida"):
        raise ErrorPension("Esta revisión ya no acepta talones.")
    if len(datos) > MAX_BYTES:
        raise ErrorPension("El archivo pesa más de 8 MB.")
    n = db.scalar(select(func.count()).select_from(m.PnTalon).where(m.PnTalon.revision_id == r.id))
    if n >= MAX_TALONES:
        raise ErrorPension(f"Puede subir hasta {MAX_TALONES} talones por revisión.")
    pdf = _a_pdf(datos)
    sha = hashlib.sha256(pdf).hexdigest()
    ruta = carpeta(r.cuenta_id) / f"{r.id}-{sha[:24]}.pdf"  # el nombre en disco nunca viene del usuario
    ruta.write_bytes(pdf)
    try:
        recibos = analisis.leer_archivo(str(ruta))
    except Exception:
        log.warning("No se pudo leer un talón de la revisión %s.", r.id)
        recibos = []
    t = m.PnTalon(revision_id=r.id, nombre=(nombre or "talon.pdf")[:200], sha256=sha, ruta=str(ruta),
                  estado="leido" if recibos else "no_leido", lectura={"recibos": recibos})
    db.add(t)
    db.flush()
    return t


def quitar_talon(db: Session, r: m.PnRevision, t: m.PnTalon) -> None:
    if r.estado not in ("borrador", "incluida"):
        raise ErrorPension("Esta revisión ya no se puede cambiar.")
    if t.ruta:
        Path(t.ruta).unlink(missing_ok=True)
    db.delete(t)


def talones(db: Session, r: m.PnRevision) -> list[m.PnTalon]:
    return list(db.scalars(select(m.PnTalon).where(m.PnTalon.revision_id == r.id).order_by(m.PnTalon.id)))


def revision_dict(db: Session, r: m.PnRevision) -> dict:
    ts = talones(db, r)
    abierta = r.estado in ("pagada", "incluida")
    d = {"id": r.id, "tipo": r.tipo, "estado": r.estado, "total": str(r.total) if r.total is not None else None,
         "creado_en": r.creado_en.isoformat(), "pagada_en": r.pagada_en.isoformat() if r.pagada_en else None,
         "talones": [{"id": t.id, "nombre": t.nombre, "estado": t.estado} for t in ts],
         "vista_previa": analisis.vista_previa(ts), "organizados": analisis.organizar(ts),
         "abogado_solicitado": bool(db.scalar(select(func.count()).select_from(m.PnSolicitudAbogado)
                                              .where(m.PnSolicitudAbogado.revision_id == r.id)))}
    if abierta:
        d["informe"] = analisis.informe(ts)
    return d


def historial(db: Session, c: m.PnCuenta) -> dict:
    """Todos los talones de la cuenta, de todas sus revisiones, acomodados por periodo."""
    ts = list(db.scalars(select(m.PnTalon).join(m.PnRevision, m.PnRevision.id == m.PnTalon.revision_id)
                         .where(m.PnRevision.cuenta_id == c.id).order_by(m.PnTalon.id)))
    return analisis.organizar(ts)


def confirmar_pago(db: Session, obj: dict, real: bool) -> None:
    """checkout.session.completed / async_payment_succeeded del informe: se abre solo con el importe exacto."""
    from ..comercial import stripe as st

    r = db.scalar(select(m.PnRevision).where(m.PnRevision.stripe_sesion == obj.get("id")))
    if not r or r.estado == "pagada":
        return
    if obj.get("amount_total") != st.centavos(r.total) or (obj.get("currency") or "").lower() != "mxn":
        log.warning("Pago de Mi pensión con importe o moneda distintos (revisión %s): no se aplicó.", r.id)
        return
    r.estado, r.pagada_en = "pagada", m.ahora()
    r.referencia_pago = str(obj.get("payment_intent") or obj.get("id"))[:120]
    db.add(m.Auditoria(organizacion_id=None, usuario_id=None, accion="pension_informe_pagado", entidad="pn_revision", entidad_id=r.id,
                       detalle={"total": str(r.total), "modo": "real" if real else "prueba"}))


def confirmar_suscripcion(db: Session, obj: dict, real: bool) -> None:
    s = db.scalar(select(m.PnSuscripcion).where(m.PnSuscripcion.stripe_sesion == obj.get("id")))
    if not s or s.estado == "activa":
        return
    from ..comercial import stripe as st
    if obj.get("amount_total") not in (None, st.centavos(s.total_mensual)) or (obj.get("currency") or "mxn").lower() != "mxn":
        log.warning("Suscripción de Mi pensión con importe distinto (%s): no se activó.", s.id)
        return
    s.estado, s.activada_en = "activa", m.ahora()
    s.stripe_suscripcion = str(obj.get("subscription") or "")[:120] or None
    db.add(m.Auditoria(organizacion_id=None, usuario_id=None, accion="pension_suscripcion_activa", entidad="pn_suscripcion", entidad_id=s.id,
                       detalle={"modo": "real" if real else "prueba"}))


def evento_suscripcion(db: Session, tipo: str, obj: dict) -> None:
    sid = obj.get("subscription") if tipo.startswith("invoice.") else obj.get("id")
    if not sid:
        return
    s = db.scalar(select(m.PnSuscripcion).where(m.PnSuscripcion.stripe_suscripcion == str(sid)).order_by(m.PnSuscripcion.id.desc()).limit(1))
    if not s or s.estado == "cancelada":
        return
    if tipo == "invoice.payment_failed":
        s.estado = "pago_fallido"
    elif tipo == "invoice.paid" and s.estado == "pago_fallido":
        s.estado = "activa"
    elif tipo == "customer.subscription.deleted":
        s.estado, s.cancelada_en = "cancelada", m.ahora()


def resumen_para_abogado(db: Session, r: m.PnRevision) -> str:
    inf = analisis.informe(talones(db, r))
    lineas = [f"- {h['titulo']}" for h in inf["hallazgos"]]
    return ("Pensionado del ISSEMYM que pidió contacto desde «Mi pensión» de Nomira y autorizó compartir su informe.\n"
            f"ISR retenido en los talones revisados: ${inf['isr_total']}.\n" + "\n".join(lineas))[:3900]


def enviar_a_despacho(db: Session, s: m.PnSolicitudAbogado, org_id: int) -> None:
    """Crea el prospecto en el módulo de Prospectos del despacho aliado, con el consentimiento que dio el pensionado."""
    from .. import modulos
    from ..leads import base as ld

    if "leads" not in modulos.activos(db, org_id):
        raise ErrorPension("Ese despacho no tiene activo el módulo de Prospectos.")
    c = db.get(m.PnCuenta, s.cuenta_id)
    r = db.get(m.PnRevision, s.revision_id)
    texto = (s.mensaje or "").strip()
    p, _ = ld.alta_externa(db, org_id, nombre=s.nombre, tel=ld.telefono(s.telefono), email=c.email if c and not c.borrada_en else None,
                           materia="Pensiones ISSEMYM", descripcion=(texto + "\n\n" if texto else "") + resumen_para_abogado(db, r),
                           canal="otro", entrada="integracion", origen={"fuente": "mi_pension_nomira"},
                           consentimiento=["llamada", "whatsapp", "correo"], medio="formulario_web")
    s.organizacion_id, s.prospecto_id, s.estado, s.enviada_en = org_id, p.id, "enviada", m.ahora()


def asignar(db: Session, s: m.PnSolicitudAbogado) -> None:
    """Primero el despacho aliado configurado; si no, la red de despachos de Nomira en el Estado de México."""
    from ..crecimiento import red
    from ..leads import base as ld

    aliado = ajustes().pension_despacho_aliado_id
    if aliado:
        try:
            enviar_a_despacho(db, s, aliado)
            return
        except ErrorPension:
            log.warning("El despacho aliado %s no pudo recibir la solicitud %s.", aliado, s.id)
    if not red.disponible(db, "MEX"):
        return
    c = db.get(m.PnCuenta, s.cuenta_id)
    caso = red.entregar(db, estado="MEX", nombre=s.nombre, tel=ld.telefono(s.telefono) if s.telefono else None,
                        email=c.email if c and not c.borrada_en else None, mensaje=s.mensaje,
                        resumen=resumen_para_abogado(db, db.get(m.PnRevision, s.revision_id)),
                        origen="Mi pensión ISSEMYM de Nomira", materia="Pensiones ISSEMYM")
    if caso:
        s.organizacion_id, s.prospecto_id, s.estado, s.enviada_en = caso.organizacion_id, caso.prospecto_id, "enviada", m.ahora()


def borrar_archivos(db: Session, r: m.PnRevision) -> None:
    for t in talones(db, r):
        if t.ruta:
            Path(t.ruta).unlink(missing_ok=True)
            t.ruta = None
    r.archivos_borrados_en = m.ahora()


def borrar_cuenta(db: Session, c: m.PnCuenta) -> None:
    """El pensionado borra sus datos: talones, lecturas y solicitudes. Del pago solo queda el registro contable."""
    for r in db.scalars(select(m.PnRevision).where(m.PnRevision.cuenta_id == c.id)):
        borrar_archivos(db, r)
        for t in talones(db, r):
            db.delete(t)
    for s in db.scalars(select(m.PnSolicitudAbogado).where(m.PnSolicitudAbogado.cuenta_id == c.id)):
        db.delete(s)
    c.email, c.nombre, c.codigo_hash = f"borrada-{c.id}@cuentas.nomira.invalid", None, None
    c.borrada_en, c.sesion_version = m.ahora(), c.sesion_version + 1


def limpiar(db: Session) -> dict:
    """Plazos de conservación: archivos 90 días después del informe; revisiones nunca pagadas, 30 días."""
    ahora = m.ahora()
    archivos = borradores = 0
    for r in db.scalars(select(m.PnRevision).where(m.PnRevision.estado.in_(("pagada", "incluida")), m.PnRevision.archivos_borrados_en.is_(None),
                                                    func.coalesce(m.PnRevision.pagada_en, m.PnRevision.creado_en) < ahora - timedelta(days=DIAS_ARCHIVOS))):
        borrar_archivos(db, r)
        archivos += 1
    for r in db.scalars(select(m.PnRevision).where(m.PnRevision.estado.in_(("borrador", "pendiente_pago")),
                                                    m.PnRevision.creado_en < ahora - timedelta(days=DIAS_BORRADOR))):
        borrar_archivos(db, r)
        db.delete(r)
        borradores += 1
    return {"archivos": archivos, "borradores": borradores}
