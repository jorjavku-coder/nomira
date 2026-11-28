"""SMS con la API de Twilio (solo códigos de verificación). Apagado mientras falten TWILIO_ACCOUNT_SID,
TWILIO_AUTH_TOKEN y TWILIO_FROM. Los registros nunca llevan el teléfono ni el texto del mensaje."""
from __future__ import annotations

import httpx

from ..config import ajustes
from . import whatsapp_nomira


class SmsError(Exception):
    pass


def configurado() -> bool:
    a = ajustes()
    return bool(a.twilio_account_sid and a.twilio_auth_token and a.twilio_from)


def faltantes() -> list[str]:
    a = ajustes()
    return [n for n, v in (("TWILIO_ACCOUNT_SID", a.twilio_account_sid), ("TWILIO_AUTH_TOKEN", a.twilio_auth_token),
                           ("TWILIO_FROM", a.twilio_from)) if not v]


def enviar(tel: str, texto: str) -> str:
    """Manda un SMS y devuelve el identificador del mensaje (SM…) o lanza SmsError."""
    if not configurado():
        raise SmsError("El SMS no está configurado.")
    destino = whatsapp_nomira.destino(tel)
    if not destino:
        raise SmsError("Teléfono inválido.")
    a = ajustes()
    datos = {"To": "+" + destino, "Body": texto}
    datos["MessagingServiceSid" if a.twilio_from.startswith("MG") else "From"] = a.twilio_from
    try:
        r = httpx.post(f"https://api.twilio.com/2010-04-01/Accounts/{a.twilio_account_sid}/Messages.json", data=datos,
                       auth=(a.twilio_account_sid, a.twilio_auth_token), timeout=20)
    except httpx.HTTPError as e:
        raise SmsError(f"Sin conexión con Twilio ({type(e).__name__}).") from e
    try:
        j = r.json()
    except ValueError:
        j = {}
    if r.status_code >= 300:
        raise SmsError(f"Twilio rechazó el SMS ({r.status_code}, código {j.get('code')}).")
    return j.get("sid") or ""


def codigo(tel: str, cod: str, minutos: int) -> str:
    return enviar(tel, f"Nomira: su código para activar su prueba es {cod}. Vence en {minutos} minutos. No lo comparta con nadie.")
