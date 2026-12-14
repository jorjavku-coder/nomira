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


# ---------------------------------------------------------------- sueldo neto y aguinaldo (calculadoras públicas)
from datetime import date as _date  # noqa: E402
from typing import Literal  # noqa: E402

from ..services.liquidacion import nomina_neto  # noqa: E402

Periodo = Literal["diario", "semanal", "quincenal", "mensual"]


class SueldoIn(BaseModel):
    monto: Decimal = Field(gt=0, le=Decimal("5000000"))
    sentido: Literal["bruto_a_neto", "neto_a_bruto"] = "bruto_a_neto"
    periodo: Periodo = "mensual"
    anio: int = Field(default=2026, ge=2026, le=2027)
    mes: int = Field(default=1, ge=1, le=12)
    zona: Literal["general", "frontera"] = "general"
    anios_servicio: int = Field(default=1, ge=1, le=60)
    aguinaldo_dias: Decimal = Field(default=Decimal("15"), ge=15, le=365)
    prima_vacacional_pct: Decimal = Field(default=Decimal("25"), ge=25, le=100)


@router.post("/sueldo-neto")
def sueldo_neto(d: SueldoIn, request: Request):
    """Sueldo bruto ↔ neto con ISR, subsidio para el empleo e IMSS (2026 y 2027)."""
    ip = ip_cliente(request) or "?"
    if _por_ip.excedida(ip):
        raise HTTPException(429, "Demasiados cálculos seguidos. Espere unos minutos.")
    _por_ip.registrar(ip)
    kw = dict(anio=d.anio, mes=d.mes, zona=d.zona, anios_servicio=d.anios_servicio, aguinaldo_dias=d.aguinaldo_dias,
              prima_vac_pct=d.prima_vacacional_pct)
    try:
        if d.sentido == "neto_a_bruto":
            return nomina_neto.bruto_desde_neto(d.monto, d.periodo, **kw)
        return nomina_neto.neto(d.monto, d.periodo, **kw)
    except motor.ErrorDatos as e:
        raise HTTPException(422, str(e))


class AguinaldoIn(BaseModel):
    salario: Decimal = Field(gt=0, le=Decimal("5000000"))
    periodo: Periodo = "mensual"
    anio: int = Field(default=2026, ge=2025, le=2027)
    dias_aguinaldo: Decimal = Field(default=Decimal("15"), ge=0, le=365)
    fecha_ingreso: _date | None = None
    dias_trabajados: int | None = Field(default=None, ge=0, le=366)
    zona: Literal["general", "frontera"] = "general"


@router.post("/aguinaldo")
def aguinaldo(d: AguinaldoIn, request: Request):
    """Aguinaldo proporcional (art. 87 LFT) con la parte exenta y el ISR estimado."""
    ip = ip_cliente(request) or "?"
    if _por_ip.excedida(ip):
        raise HTTPException(429, "Demasiados cálculos seguidos. Espere unos minutos.")
    _por_ip.registrar(ip)
    try:
        return nomina_neto.aguinaldo(d.salario, d.periodo, d.anio, d.dias_aguinaldo, d.fecha_ingreso, d.dias_trabajados, d.zona)
    except motor.ErrorDatos as e:
        raise HTTPException(422, str(e))
