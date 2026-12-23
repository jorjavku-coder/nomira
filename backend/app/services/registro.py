"""Registro en línea con prueba gratis (días en Panel → Comercial → Configuración; 0 = sin prueba), inicio de sesión con Google y recuperación de contraseña.

- Registro con correo: se confirma con un código de 6 dígitos que llega al correo. Nada se guarda en la base
  hasta confirmar: los datos viajan en un «reto» firmado (con «aud», así nunca sirve como sesión) y el código
  se compara con un HMAC que solo el servidor puede calcular.
- Con Google: el correo ya viene verificado por Google (flujo de código de autorización en el servidor).
- La organización elige hasta 3 especialidades de interés (dato comercial: entra a Ventas como lead).
- Con prueba (dic 2026: 2 días) la cuenta usa el núcleo y las especialidades elegidas hasta su fin; después queda
  sin plan (bloqueada, con sus datos) hasta contratar en /precios. Con 0 días la cuenta nace sin plan.
"""
from __future__ import annotations

import logging
import re

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import ajustes
from . import correo, envios, modulos, plantillas_correo
from . import suscripciones as sus
from .ventas import base as ventas

AUD = "nomira-registro"
MAX_MODULOS = 3
MINUTOS_CODIGO = 15
SIN_CONTRASENA = "!google"  # nunca coincide con un hash válido: la cuenta entra solo con Google hasta que elija contraseña


def _firmar(datos: dict, minutos: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutos)
    return jwt.encode({**datos, "aud": AUD, "exp": exp, "jti": secrets.token_hex(8)}, ajustes().jwt_secreto, algorithm="HS256")


def leer(token: str, tipo: str) -> dict | None:
    try:
        d = jwt.decode(token, ajustes().jwt_secreto, algorithms=["HS256"], audience=AUD, options={"require": ["aud", "exp"]})
    except jwt.PyJWTError:
        return None
    return d if d.get("t") == tipo else None


def _hmac(codigo: str, jti: str) -> str:
    return hmac.new(ajustes().jwt_secreto.encode(), f"{jti}:{codigo}".encode(), hashlib.sha256).hexdigest()


def reto_con_codigo(tipo: str, datos: dict) -> tuple[str, str]:
    """Devuelve (reto, código). El código no viaja en el reto: solo su HMAC con la llave del servidor."""
    codigo = f"{secrets.randbelow(1_000_000):06d}"
    sal = secrets.token_hex(8)
    return _firmar({**datos, "t": tipo, "sal": sal, "h": _hmac(codigo, sal)}, MINUTOS_CODIGO), codigo


def codigo_valido(d: dict, codigo: str) -> bool:
    codigo = "".join(ch for ch in (codigo or "") if ch.isdigit())
    return len(codigo) == 6 and hmac.compare_digest(d.get("h", ""), _hmac(codigo, d.get("sal", "")))


def token_google(datos: dict) -> str:
    """Correo verificado por Google que aún no tiene cuenta: completa su registro en 30 minutos."""
    return _firmar({**datos, "t": "google_registro"}, 30)


def canje_google(usuario_id: int, version: int) -> str:
    """Pase de un solo uso (2 minutos) que el navegador cambia por la sesión. No es una sesión: lleva «aud»."""
    return _firmar({"t": "google_entrar", "sub": str(usuario_id), "ver": version}, 2)


def registro_abierto(db: Session) -> bool:
    c = db.scalar(select(m.CmConfig))
    return c.registro_prueba if c else True


def validar_modulos(lista: list[str], db: Session | None = None, tipo: str = "despacho") -> list[str]:
    if tipo == "empresa":  # la empresa no elige materias: se le dan sus módulos en crear_cuenta
        return []
    elegidos = [x for x in dict.fromkeys(lista or []) if x]
    if not elegidos:
        raise HTTPException(422, "Elija al menos una especialidad que le interese.")
    if len(elegidos) > MAX_MODULOS:
        raise HTTPException(422, f"Puede elegir hasta {MAX_MODULOS} especialidades.")
    for x in elegidos:
        if x not in modulos.en_venta(db):  # con db manda el Administrador de módulos
            raise HTTPException(422, "Módulo desconocido.")
    return elegidos


def enviar_codigo(db: Session, email: str, nombre: str, codigo: str, para: str) -> None:
    if not correo.configurado():
        raise HTTPException(503, "El envío de correos no está disponible en este momento. Entre con Google o escríbanos para darle de alta.")
    asunto, html, texto = plantillas_correo.codigo_cuenta(nombre, codigo, MINUTOS_CODIGO, para)
    r = envios.registrar_y_enviar(db, f"codigo_{para}", [email], asunto, html, texto)
    if r is not None and r.estado != "enviado":
        raise HTTPException(502, "No pudimos enviar el correo. Revise la dirección o intente más tarde.")


def telefono_valido(tel: str | None) -> str:
    """Teléfono obligatorio para la prueba: celular de México (10 dígitos) o internacional con lada."""
    from . import whatsapp_nomira
    t = (tel or "").strip()
    if not t or not re.fullmatch(r"[\d\s+()\-]{7,40}", t) or not whatsapp_nomira.destino(t):
        raise HTTPException(422, "Escriba su celular a 10 dígitos (o con lada internacional).")
    return t


def enviar_codigo_registro(db: Session, email: str, nombre: str, tel: str | None, codigo: str) -> str:
    """Manda el código de alta por WhatsApp al celular si el WhatsApp de Nomira está conectado; si no (o si falla),
    por correo. Devuelve el canal usado: «whatsapp» o «correo»."""
    from . import whatsapp_nomira
    if tel and whatsapp_nomira.configurado():
        try:
            whatsapp_nomira.enviar_codigo(tel, codigo)
            return "whatsapp"
        except whatsapp_nomira.WaNomiraError as e:
            logging.getLogger("nomira.registro").warning("Código por WhatsApp no enviado (%s); se usa el correo.", type(e).__name__)
    enviar_codigo(db, email, nombre, codigo, "registro")
    return "correo"


def crear_cuenta(db: Session, *, organizacion: str, nombre: str, email: str, hash_contrasena: str, elegidos: list[str],
                 telefono: str | None, via: str, google_sub: str | None = None, ip: str | None = None,
                 acepta_whatsapp: bool = False, invitacion: str | None = None, tipo: str = "despacho") -> m.Usuario:
    """Organización + primer administrador + especialidades elegidas + prueba gratis (si está configurada) + lead en Ventas. No hace commit."""
    if db.scalar(select(m.Usuario.id).where(m.Usuario.email == email)):
        raise HTTPException(409, "Ese correo ya tiene cuenta. Inicie sesión o recupere su contraseña.")
    tipo = "empresa" if tipo == "empresa" else "despacho"
    if tipo == "empresa":  # una empresa prueba lo suyo: Recursos humanos (Asistencias y Calendario), Contratos y Finiquitos
        from .comercial.base import MODULOS_EMPRESA
        elegidos = [x for x in MODULOS_EMPRESA if x in modulos.MODULOS]
    org = m.Organizacion(nombre=organizacion, origen="registro", modulos_prueba=elegidos, tipo=tipo)
    db.add(org)
    db.flush()
    u = m.Usuario(organizacion_id=org.id, email=email, nombre=nombre, hash_contrasena=hash_contrasena, rol="administrador",
                  google_sub=google_sub)
    db.add(u)
    db.flush()
    for clave in modulos.MODULOS:  # nada contratado hasta que pague (el núcleo se activa solo con su plan)
        if clave not in modulos.NUCLEO:
            modulos.fijar(db, org.id, clave, contratado=False)
    if tipo == "empresa":  # herramientas de despacho (prospectos, portal del cliente, Academia): apagadas en una empresa
        from .comercial.base import NUCLEO_EMPRESA
        for clave in modulos.NUCLEO:
            if clave not in NUCLEO_EMPRESA:
                modulos.fijar(db, org.id, clave, activo=False)
    dias = sus.dias_prueba(db)
    fin = None
    if dias > 0:  # las especialidades elegidas se usan mientras dure (modulos.en_prueba); nada queda contratado
        inicio = sus.hoy()
        fin = sus.calcular_fin("prueba", inicio, dias)
        db.add(m.PeriodoSuscripcion(organizacion_id=org.id, plan="prueba", inicio=inicio, fin=fin, pagado=False,
                                    nota=f"Prueba en línea de {dias} {'día' if dias == 1 else 'días'} ({'Google' if via == 'google' else 'correo'})"))
    from .crecimiento import base as crecimiento
    invitado = crecimiento.registrar_referido(db, org.id, invitacion)
    nombres = [modulos.MODULOS[x]["nombre"] for x in elegidos]
    estado_txt = f"con prueba gratis hasta el {fin.isoformat()}" if fin else "aún no contrata"
    sol = m.Solicitud(tipo="prueba" if fin else "registro", nombre=nombre, empresa=organizacion, email=email, telefono=telefono,
                      acepta_whatsapp=bool(telefono and acepta_whatsapp), ip=(ip or "")[:60] or None,
                      mensaje=f"Creó su cuenta en línea ({'con Google' if via == 'google' else 'con su correo'}); {estado_txt}. "
                              f"Le interesan: {', '.join(nombres) or '—'}."
                              + (" Llegó con la invitación de otro despacho." if invitado else "")
                              + (" Es una EMPRESA (Nomira Empresas)." if tipo == "empresa" else ""))
    db.add(sol)
    db.flush()
    ventas.desde_solicitud(db, sol)
    if correo.configurado():
        if fin:
            asunto, html, texto = plantillas_correo.bienvenida_prueba(nombre, organizacion, fin, nombres)
            tipo = "bienvenida_prueba"
        else:
            asunto, html, texto = plantillas_correo.bienvenida_registro(nombre, organizacion, nombres)
            tipo = "bienvenida_registro"
        try:
            envios.registrar_y_enviar(db, tipo, [email], asunto, html, texto, organizacion_id=org.id, llave=f"{tipo}:{org.id}")
        except Exception:  # el correo de bienvenida no impide crear la cuenta
            pass
    if fin:  # la plantilla de WhatsApp «bienvenida» habla del fin de la prueba: solo aplica con prueba
        try:  # solo si lo autorizó y si el WhatsApp de Nomira está conectado
            from . import whatsapp_nomira
            whatsapp_nomira.aviso(db, "bienvenida", org.id, [email], [nombre, organizacion, fin.strftime("%d/%m/%Y")], f"bienvenida:{org.id}")
        except Exception:
            pass
    return u


def estado_prueba(db: Session, org: m.Organizacion) -> dict | None:
    """Solo para cuentas de registro: {estado, bloqueada, dias_restantes, fin, modulos}."""
    if org.origen != "registro":
        return None
    ps = list(db.scalars(select(m.PeriodoSuscripcion).where(m.PeriodoSuscripcion.organizacion_id == org.id)))
    e = sus.estado(ps)
    return {"estado": e["estado"], "bloqueada": e["estado"] in ("vencida", "sin_plan"), "dias_restantes": e.get("dias_restantes"),
            "fin": e.get("fin"), "plan": e.get("plan"), "modulos": org.modulos_prueba or []}
