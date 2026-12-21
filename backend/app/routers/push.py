"""Notificaciones en el celular o la computadora: suscribir, quitar y probar."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..deps import usuario_actual
from ..freno import Ventana
from ..services import push

router = APIRouter(prefix="/api/push", tags=["Notificaciones en el celular"])
_pruebas = Ventana(5, 600)


class Llaves(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class SuscripcionIn(BaseModel):
    endpoint: str = Field(max_length=600)
    keys: Llaves
    dispositivo: str | None = Field(None, max_length=120)


class QuitarIn(BaseModel):
    endpoint: str = Field(max_length=600)


def _estado(db: Session, u: m.Usuario) -> dict:
    n = db.scalar(select(func.count()).select_from(m.PushSuscripcion).where(m.PushSuscripcion.usuario_id == u.id)) or 0
    return {"dispositivos": n}


@router.get("/clave")
def clave(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    """Llave pública que el navegador necesita para suscribirse."""
    return {"clave": push.clave_publica(db), **_estado(db, u)}


@router.post("/suscripcion")
def suscribir(d: SuscripcionIn, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    push.suscribir(db, u, d.endpoint, d.keys.p256dh, d.keys.auth, d.dispositivo)
    db.commit()
    return _estado(db, u)


@router.delete("/suscripcion")
def quitar(d: QuitarIn, u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    db.execute(delete(m.PushSuscripcion).where(m.PushSuscripcion.usuario_id == u.id, m.PushSuscripcion.endpoint == d.endpoint))
    db.commit()
    return _estado(db, u)


@router.post("/prueba")
def prueba(u: m.Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if _pruebas.excedida(f"push:{u.id}"):
        raise HTTPException(429, "Espere unos minutos para enviar otra prueba.")
    _pruebas.registrar(f"push:{u.id}")
    n = push.enviar(db, u.id, "Nomira", "Así le llegarán los avisos de sus plazos y del SISE.", "/agenda/configuracion", "prueba")
    if not n:
        raise HTTPException(409, "No hay un dispositivo activo. Active las notificaciones en este celular o computadora.")
    return {"enviadas": n}
