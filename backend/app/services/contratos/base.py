"""Contratos con firma electrónica simple.

Qué garantiza Nomira (y qué NO):
- Integridad: el texto se cierra antes de firmar y se guarda su huella SHA-256; cada firmante firma esa huella.
- Atribución: cada firmante entra por su propio enlace y comprueba su identidad con un código (enviado a su correo,
  o dictado por el despacho por teléfono, lo que queda anotado), y queda registro de fecha, hora, IP y navegador.
- NO es firma electrónica avanzada (e.firma del SAT) ni constancia de conservación NOM-151: no sirve para actos que
  la ley exige ante notario o con firma autógrafa ratificada.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ... import models as m
from ...config import ajustes
from .. import almacenamiento as almacen
from ..evidencia import solicitudes as sol
from .plantillas import ETIQUETAS

ZONA = ZoneInfo("America/Mexico_City")
VIGENCIA_DIAS = 30
CODIGO_MINUTOS = 10
SESION_MINUTOS = 60
MAX_INTENTOS = 5
MAX_CODIGOS = 8
MAX_FIRMA_BYTES = 400_000
MAX_TEXTO = 120_000
ROLES = {"despacho": "Despacho", "cliente": "Cliente", "otro": "Otra parte"}
VERIFICACIONES = {"correo": "Código enviado a su correo", "despacho": "Código entregado por el despacho (teléfono o en persona)",
                  "sesion": "Sesión iniciada en Nomira"}
ESTADOS = {"borrador": "Borrador", "en_firma": "En firma", "firmado": "Firmado", "rechazado": "Rechazado", "cancelado": "Cancelado"}
_RE_CAMPO = re.compile(r"\{\{\s*([a-z0-9_]{1,40})\s*\}\}")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def local(d: datetime | None) -> datetime | None:
    return sol._aware(d).astimezone(ZONA) if d else None


def fecha_larga(d) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def fecha_hora(d: datetime | None) -> str:
    x = local(d)
    return f"{fecha_larga(x)}, {x:%H:%M:%S} (hora del centro de México)" if x else ""


def folio(c: m.CtContrato) -> str:
    return f"CT-{c.organizacion_id}-{c.id:05d}"


# ------------------------------------------------------------------ campos y texto

def campos(cuerpo: str) -> list[str]:
    vistos: list[str] = []
    for k in _RE_CAMPO.findall(cuerpo or ""):
        if k not in vistos:
            vistos.append(k)
    return vistos


def etiqueta(clave: str) -> str:
    return ETIQUETAS.get(clave) or clave.replace("_", " ").capitalize()


def faltantes(c: m.CtContrato) -> list[str]:
    v = c.valores or {}
    return [k for k in campos(c.cuerpo) if not str(v.get(k) or "").strip()]


def render(cuerpo: str, valores: dict | None, marcar: bool = False) -> str:
    v = valores or {}

    def poner(mt: re.Match) -> str:
        x = str(v.get(mt.group(1)) or "").strip()
        return x if x else (f"[{etiqueta(mt.group(1))}]" if marcar else mt.group(0))
    return _RE_CAMPO.sub(poner, cuerpo or "")


def huella_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def valores_iniciales(db: Session, u: m.Usuario, cliente: m.CrCliente | None) -> dict:
    org = db.get(m.Organizacion, u.organizacion_id)
    hoy = local(m.ahora())
    v = {"despacho_nombre": org.nombre if org else "", "abogado_nombre": u.nombre or "", "fecha": fecha_larga(hoy)}
    if cliente:
        v |= {"cliente_nombre": cliente.nombre or "", "cliente_rfc": cliente.rfc or "",
              "cliente_domicilio": cliente.domicilio or "", "cliente_email": cliente.email or "",
              "cliente_representante": cliente.contacto or ""}
    return {k: x for k, x in v.items() if x}


# ------------------------------------------------------------------ enlaces y códigos

def enlace(token: str) -> str:
    return ajustes().url_publica.rstrip("/") + "/firmar#" + token


def nuevo_enlace(f: m.CtFirmante) -> str:
    token = sol.nuevo_token()
    f.token_hash, f.token_pista = sol.huella(token), token[:6]
    f.sesion_hash = f.sesion_expira_en = f.codigo_hash = f.codigo_expira_en = None
    f.codigo_intentos = 0
    return token


def codigo_despacho(f: m.CtFirmante) -> str | None:
    """Código fijo para el firmante sin correo: el despacho se lo dicta por teléfono. Cambia si se cambia el enlace."""
    if f.verificacion != "despacho" or not f.token_hash:
        return None
    n = int(hmac.new(ajustes().jwt_secreto.encode(), f"ct-despacho:{f.id}:{f.token_hash}".encode(), hashlib.sha256).hexdigest(), 16)
    return f"{n % 1_000_000:06d}"


def huella_codigo(f: m.CtFirmante, codigo: str) -> str:
    return hmac.new(ajustes().jwt_secreto.encode(), f"ct:{f.id}:{codigo}".encode(), hashlib.sha256).hexdigest()


def nuevo_codigo(f: m.CtFirmante) -> str:
    if f.codigos_enviados >= MAX_CODIGOS:
        raise HTTPException(429, "Ya se enviaron demasiados códigos. Pida al despacho un enlace nuevo.")
    codigo = sol.nuevo_codigo()
    f.codigo_hash, f.codigo_expira_en = huella_codigo(f, codigo), m.ahora() + timedelta(minutes=CODIGO_MINUTOS)
    f.codigo_intentos = 0
    f.codigos_enviados += 1
    return codigo


def verificar_codigo(f: m.CtFirmante, codigo: str) -> bool:
    codigo = re.sub(r"\D", "", codigo or "")
    if f.codigo_intentos >= MAX_INTENTOS:
        raise HTTPException(429, "Demasiados intentos. Pida un código nuevo.")
    f.codigo_intentos += 1
    if f.verificacion == "despacho":
        esperado = codigo_despacho(f)
        return bool(esperado) and hmac.compare_digest(esperado, codigo)
    if not f.codigo_hash or not f.codigo_expira_en or sol._aware(f.codigo_expira_en) <= m.ahora():
        return False
    return hmac.compare_digest(f.codigo_hash, huella_codigo(f, codigo))


def abrir_sesion(f: m.CtFirmante) -> str:
    s = secrets.token_urlsafe(32)
    f.sesion_hash, f.sesion_expira_en = sol.huella(s), m.ahora() + timedelta(minutes=SESION_MINUTOS)
    f.codigo_hash = f.codigo_expira_en = None
    f.codigo_intentos = 0
    f.verificado_en = f.verificado_en or m.ahora()
    return s


def sesion_valida(f: m.CtFirmante, s: str | None) -> bool:
    return bool(s and f.sesion_hash and f.sesion_expira_en and sol._aware(f.sesion_expira_en) > m.ahora()
                and hmac.compare_digest(f.sesion_hash, sol.huella(s)))


# ------------------------------------------------------------------ archivos

def _ruta(c: m.CtContrato, nombre: str) -> Path:
    return Path(str(c.organizacion_id), "contratos", str(c.id), nombre)


def escribir(c: m.CtContrato, nombre: str, datos: bytes) -> str:
    rel = _ruta(c, nombre)
    destino = Path(ajustes().storage_dir, rel)
    destino.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    destino.write_bytes(datos)
    os.chmod(destino, 0o600)
    almacen.olvidar(c.organizacion_id)
    return str(rel)


def leer(rel: str | None) -> bytes | None:
    if not rel:
        return None
    p = Path(ajustes().storage_dir, rel)
    return p.read_bytes() if p.exists() else None


def guardar_trazo(c: m.CtContrato, f: m.CtFirmante, data_url: str) -> str:
    """Valida que sea un PNG real, no vacío y de tamaño razonable; lo vuelve a codificar (descarta metadatos)."""
    from PIL import Image
    if not isinstance(data_url, str) or not data_url.startswith("data:image/png;base64,"):
        raise HTTPException(422, "Dibuje su firma en el recuadro.")
    try:
        crudo = base64.b64decode(data_url.split(",", 1)[1], validate=True)
    except Exception:
        raise HTTPException(422, "La firma no se pudo leer. Dibújela de nuevo.")
    if len(crudo) > MAX_FIRMA_BYTES or not crudo.startswith(b"\x89PNG"):
        raise HTTPException(422, "La firma no se pudo leer. Dibújela de nuevo.")
    try:
        img = Image.open(io.BytesIO(crudo))
        if img.width > 2000 or img.height > 1000:
            raise ValueError
        img = img.convert("RGBA")
    except Exception:
        raise HTTPException(422, "La firma no se pudo leer. Dibújela de nuevo.")
    alfa = img.getchannel("A").point(lambda a: 255 if a > 40 else 0)
    if sum(alfa.histogram()[255:]) < 150:  # casi nada dibujado
        raise HTTPException(422, "La firma está casi vacía. Dibújela completa en el recuadro.")
    caja = img.getbbox()
    if caja:
        img = img.crop(caja)
    salida = io.BytesIO()
    img.save(salida, "PNG", optimize=True)
    return escribir(c, f"firma_{f.id}_{uuid.uuid4().hex[:8]}.png", salida.getvalue())


# ------------------------------------------------------------------ PDF

def _estilos():
    from reportlab.lib.colors import HexColor
    from reportlab.lib.styles import ParagraphStyle
    marino = HexColor("#13294b")
    return {
        "titulo": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=15, leading=19, alignment=1, spaceAfter=14, textColor=marino),
        "subtitulo": ParagraphStyle("s", fontName="Helvetica-Bold", fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=6, textColor=marino),
        "cuerpo": ParagraphStyle("c", fontName="Helvetica", fontSize=10.5, leading=15, alignment=4, spaceAfter=8),
        "seccion": ParagraphStyle("x", fontName="Helvetica-Bold", fontSize=10.5, leading=15, alignment=1, spaceBefore=6, spaceAfter=8),
        "chico": ParagraphStyle("p", fontName="Helvetica", fontSize=8.5, leading=11.5, spaceAfter=3),
        "chico_b": ParagraphStyle("pb", fontName="Helvetica-Bold", fontSize=8.5, leading=11.5),
    }


def _parrafos(texto: str, e: dict) -> list:
    from reportlab.platypus import Paragraph
    salida = []
    for bloque in re.split(r"\n\s*\n", texto.strip()):
        b = bloque.strip()
        if not b:
            continue
        html = escape(b).replace("\n", "<br/>")
        if b.isupper() and len(b) < 60:
            salida.append(Paragraph(html, e["seccion"]))
            continue
        mt = re.match(r"^([A-ZÁÉÍÓÚÑ]+\.(?: [A-ZÁÉÍÓÚÑ ,]+\.)?)", b)  # «PRIMERA. OBJETO.» en negritas
        if mt:
            html = f"<b>{escape(mt.group(1))}</b>" + escape(b[len(mt.group(1)):]).replace("\n", "<br/>")
        salida.append(Paragraph(html, e["cuerpo"]))
    return salida


def _documento(c: m.CtContrato, historias: list, pie_extra: str) -> bytes:
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate
    buf = io.BytesIO()
    fol, huella = folio(c), (c.sha256 or "")

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillGray(0.4)
        canvas.drawString(2.2 * cm, 1.3 * cm, f"Folio {fol} · Huella SHA-256 del texto: {huella[:16]}…{huella[-8:]} · {pie_extra}")
        canvas.drawRightString(LETTER[0] - 2.2 * cm, 1.3 * cm, f"Página {doc.page}")
        canvas.restoreState()
    doc = SimpleDocTemplate(buf, pagesize=LETTER, leftMargin=2.4 * cm, rightMargin=2.4 * cm, topMargin=2.2 * cm,
                            bottomMargin=2.2 * cm, title=c.titulo, author="Nomira", subject=fol)
    doc.build(historias, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()


def pdf_original(c: m.CtContrato) -> bytes:
    from reportlab.platypus import Paragraph
    e = _estilos()
    return _documento(c, [Paragraph(escape(c.titulo), e["titulo"]), *_parrafos(c.texto_final or "", e)], "Documento para firma")


def pdf_final(db: Session, c: m.CtContrato) -> bytes:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import cm
    from reportlab.platypus import Image as RLImage, KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle
    e = _estilos()
    org = db.get(m.Organizacion, c.organizacion_id)
    h = [Paragraph(escape(c.titulo), e["titulo"]), *_parrafos(c.texto_final or "", e), Spacer(1, 10),
         Paragraph("FIRMAS", e["seccion"])]
    celdas = []
    for f in c.firmantes:
        img = leer(f.firma_png)
        trazo = Spacer(1, 2.2 * cm)
        if img:
            from PIL import Image
            ancho, alto = Image.open(io.BytesIO(img)).size
            esc = min(6 * cm / ancho, 2.2 * cm / alto)
            trazo = RLImage(io.BytesIO(img), width=ancho * esc, height=alto * esc)
        celdas.append([trazo, Paragraph("_" * 38, e["chico"]), Paragraph(f"<b>{escape(f.nombre_escrito or f.nombre)}</b>", e["chico"]),
                       Paragraph(escape(f.caracter or ROLES.get(f.rol, "")), e["chico"]),
                       Paragraph(f"Firmó el {escape(fecha_hora(f.firmado_en))}", e["chico"])])
    filas = [celdas[i:i + 2] for i in range(0, len(celdas), 2)]
    for fila in filas:
        if len(fila) == 1:
            fila.append("")
        t = Table([fila], colWidths=[8 * cm, 8 * cm])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        h.append(KeepTogether([t, Spacer(1, 14)]))

    # Constancia
    h += [PageBreak(), Paragraph("Constancia de firma electrónica", e["titulo"])]
    gris = HexColor("#f1f0ea")
    datos = [
        ["Folio", folio(c)], ["Documento", c.titulo], ["Emitido por", (org.nombre if org else "")],
        ["Huella SHA-256 del texto firmado", c.sha256 or ""],
        ["Enviado a firma", fecha_hora(c.enviado_en)], ["Última firma", fecha_hora(c.firmado_en)],
    ]
    t = Table([[Paragraph(f"<b>{escape(a)}</b>", e["chico"]), Paragraph(escape(b), e["chico"])] for a, b in datos],
              colWidths=[5.2 * cm, 11 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), gris), ("GRID", (0, 0), (-1, -1), 0.3, HexColor("#cfcac0")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    h += [t, Spacer(1, 12), Paragraph("Firmantes", e["subtitulo"])]
    for f in c.firmantes:
        filas_f = [["Nombre", f.nombre_escrito or f.nombre], ["Carácter", f.caracter or ROLES.get(f.rol, "")],
                   ["Correo", f.email or "—"], ["Identidad comprobada con", VERIFICACIONES.get(f.verificacion, f.verificacion)],
                   ["Abrió el documento", fecha_hora(f.abierto_en) or "—"], ["Comprobó su identidad", fecha_hora(f.verificado_en) or "—"],
                   ["Firmó", fecha_hora(f.firmado_en)], ["IP", f.ip or "—"], ["Navegador", (f.agente or "—")[:160]]]
        tf = Table([[Paragraph(f"<b>{escape(a)}</b>", e["chico"]), Paragraph(escape(b), e["chico"])] for a, b in filas_f],
                   colWidths=[5.2 * cm, 11 * cm])
        tf.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), gris), ("GRID", (0, 0), (-1, -1), 0.3, HexColor("#cfcac0")),
                                ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        h += [KeepTogether([tf]), Spacer(1, 8)]
    h.append(Paragraph("Bitácora", e["subtitulo"]))
    for ev in sorted(db.query(m.CtEvento).filter(m.CtEvento.contrato_id == c.id), key=lambda x: (x.creado_en, x.id)):
        h.append(Paragraph(f"{escape(fecha_hora(ev.creado_en))} — {escape(ev.detalle or ev.tipo)}"
                           + (f" (IP {escape(ev.ip)})" if ev.ip else ""), e["chico"]))
    h += [Spacer(1, 10), Paragraph(
        "Cada firmante revisó el texto identificado con la huella SHA-256 indicada, comprobó su identidad con el medio señalado "
        "y expresó su consentimiento por medios electrónicos (artículos 1803 y 1834 bis del Código Civil Federal y sus "
        "correlativos locales; artículos 89 y siguientes del Código de Comercio). Se trata de firma electrónica simple: no es "
        "firma electrónica avanzada (e.firma) ni constancia de conservación NOM-151. Cualquier cambio en el texto produce una "
        "huella distinta. Documento generado por Nomira.", e["chico"])]
    return _documento(c, h, "Documento firmado")


def evento(db: Session, c: m.CtContrato, tipo: str, detalle: str, f: m.CtFirmante | None = None, ip: str | None = None) -> None:
    db.add(m.CtEvento(organizacion_id=c.organizacion_id, contrato_id=c.id, firmante_id=f.id if f else None, tipo=tipo,
                      detalle=detalle[:500], ip=(ip or None) and ip[:64]))
