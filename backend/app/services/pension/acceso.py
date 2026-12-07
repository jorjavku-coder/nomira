"""Entrada del pensionado con un código a su correo (sin contraseña) y sesión firmada."""
from __future__ import annotations

import hmac
from datetime import datetime, timedelta, timezone

import jwt

from ... import models as m
from ...config import ajustes
from ..evidencia import solicitudes as sol

AUDIENCIA = "nomira-mi-pension"
DESFASE_CODIGO = 40_000_000  # separa las huellas de código de las de otros portales
SESION_HORAS = 12
CODIGOS_POR_DIA = 8
ESPERA_SEGUNDOS = 60


def puede_pedir_codigo(c: m.PnCuenta) -> str | None:
    """Motivo por el que todavía no se puede mandar otro código, o None."""
    ahora = m.ahora()
    if c.codigo_enviado_en and ahora - sol._aware(c.codigo_enviado_en) < timedelta(seconds=ESPERA_SEGUNDOS):
        return "Ya le enviamos un código. Espere un minuto antes de pedir otro."
    if c.codigo_enviado_en and sol._aware(c.codigo_enviado_en).date() == ahora.date() and c.codigos_hoy >= CODIGOS_POR_DIA:
        return "Pidió demasiados códigos hoy. Intente mañana."
    return None


def nuevo_codigo(c: m.PnCuenta) -> str:
    cod = sol.nuevo_codigo()
    ahora = m.ahora()
    mismo_dia = c.codigo_enviado_en and sol._aware(c.codigo_enviado_en).date() == ahora.date()
    c.codigos_hoy = (c.codigos_hoy if mismo_dia else 0) + 1
    c.codigo_hash = sol.huella_codigo(DESFASE_CODIGO + c.id, cod)
    c.codigo_expira_en, c.codigo_intentos, c.codigo_enviado_en = ahora + timedelta(minutes=sol.CODIGO_MINUTOS), 0, ahora
    return cod


def verificar_codigo(c: m.PnCuenta, codigo: str) -> bool:
    if not c.codigo_hash or c.codigo_intentos >= sol.CODIGO_INTENTOS:
        return False
    ok = bool(c.codigo_expira_en and sol._aware(c.codigo_expira_en) > m.ahora()
              and hmac.compare_digest(c.codigo_hash, sol.huella_codigo(DESFASE_CODIGO + c.id, codigo.strip())))
    if ok:
        c.codigo_hash, c.ultima_entrada_en = None, m.ahora()
    else:
        c.codigo_intentos += 1
        if c.codigo_intentos >= sol.CODIGO_INTENTOS:
            c.codigo_hash = None
    return ok


def crear_sesion(c: m.PnCuenta) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=SESION_HORAS)
    return jwt.encode({"sub": str(c.id), "aud": AUDIENCIA, "v": c.sesion_version, "exp": exp}, ajustes().jwt_secreto, algorithm="HS256")


def cuenta_de_sesion(db, token: str | None) -> m.PnCuenta | None:
    if not token:
        return None
    try:
        d = jwt.decode(token, ajustes().jwt_secreto, algorithms=["HS256"], audience=AUDIENCIA)
    except jwt.PyJWTError:
        return None
    c = db.get(m.PnCuenta, int(d.get("sub") or 0))
    if not c or c.borrada_en or d.get("v") != c.sesion_version:
        return None
    return c
