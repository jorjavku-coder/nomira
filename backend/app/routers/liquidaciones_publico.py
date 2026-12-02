"""Calculadora pública de finiquito y liquidación (sitio web, sin sesión).

Herramienta gratuita para el sitio: no guarda nada, no pide datos personales y tiene límite por IP.
Usa el mismo motor que el módulo del despacho."""
from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..deps import ip_cliente
from ..freno import Ventana
from ..services.agenda.base import hoy
from ..services.liquidacion import motor
from .liquidaciones import DatosIn, _motor

router = APIRouter(prefix="/api/publico", tags=["Calculadora pública"])
_por_ip = Ventana(40, 600)


@router.post("/finiquito")
def finiquito(d: DatosIn, request: Request):
    ip = ip_cliente(request) or "?"
    if _por_ip.excedida(ip):
        raise HTTPException(429, "Demasiados cálculos seguidos. Espere unos minutos.")
    _por_ip.registrar(ip)
    if len(d.horas_extra) > 10 or d.otros:
        raise HTTPException(422, "La calculadora gratuita admite hasta 10 periodos de horas extra.")
    try:
        return motor.calcular(_motor(d), hoy())
    except motor.ErrorDatos as e:
        raise HTTPException(422, str(e))


class JornadaIn(BaseModel):
    horas_dia: list[Decimal] = Field(min_length=7, max_length=7)
    tipo_jornada: str = "diurna"
    salario_diario: Decimal = Field(gt=0, le=Decimal("100000"))
    trabajadores: int = Field(default=1, ge=1, le=100000)


@router.post("/jornada")
def jornada(d: JornadaIn, request: Request):
    """¿Cumple mi empresa con las 46 horas? Diagnóstico gratuito de jornada y horas extra de 2026 a 2030."""
    ip = ip_cliente(request) or "?"
    if _por_ip.excedida(ip):
        raise HTTPException(429, "Demasiados cálculos seguidos. Espere unos minutos.")
    _por_ip.registrar(ip)
    try:
        return motor.diagnostico_jornada(d.horas_dia, d.tipo_jornada, d.salario_diario, d.trabajadores)
    except motor.ErrorDatos as e:
        raise HTTPException(422, str(e))
