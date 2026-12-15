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


# ---------------------------------------------------------------- reporte de jornada por correo (y abogado, si lo pide)
import re as _re  # noqa: E402
from datetime import datetime as _dt, timedelta as _td, timezone as _tz  # noqa: E402

from fastapi import Depends  # noqa: E402
from sqlalchemy import func as _func, select as _select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from .. import models as m  # noqa: E402
from ..db import get_db  # noqa: E402
from ..deps import auditar  # noqa: E402
from ..services import correo as _correo, envios  # noqa: E402
from ..services.liquidacion import reporte_jornada  # noqa: E402

_reportes_ip = Ventana(10, 3600)
REPORTES_POR_DIA = 3  # por correo, para evitar abusos (la gente corrige y vuelve a calcular)
_HORA = _re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class TurnoIn(BaseModel):
    trabaja: bool = False
    entrada: str = Field("09:00", max_length=5)
    salida: str = Field("18:00", max_length=5)
    comida: int = Field(0, ge=0, le=600)


class ReporteJornadaIn(JornadaIn):
    perfil: Literal["empresa", "trabajador"]
    nombre: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=254)
    telefono: str | None = Field(None, max_length=30)
    acepta: bool = False  # aviso de privacidad: usar sus datos para mandarle el reporte
    turnos: list[TurnoIn] | None = Field(None, min_length=7, max_length=7)
    sale_a_comer: bool = True
    quiere_abogado: bool = False
    estado: str | None = Field(None, max_length=4)
    acepta_contacto: bool = False  # autoriza que un despacho de la red le contacte
    sitio_web: str | None = Field(None, max_length=200)  # campo trampa


@router.post("/jornada/reporte")
def reporte_por_correo(d: ReporteJornadaIn, request: Request, db: Session = Depends(get_db)):
    """Manda el reporte explicado (empresa o trabajador) al correo de la persona y lo devuelve para verlo en pantalla.
    El diagnóstico se recalcula aquí. Si lo pide y lo autoriza, un despacho de la red de Nomira de su estado le contacta."""
    ip = ip_cliente(request) or "?"
    if _reportes_ip.excedida(ip):
        raise HTTPException(429, "Demasiadas solicitudes seguidas. Intente más tarde.")
    _reportes_ip.registrar(ip)
    if d.sitio_web:  # robot: misma forma de respuesta, sin hacer nada
        return {"enviado": False, "reporte": None, "abogado": None}
    if not d.acepta:
        raise HTTPException(422, "Acepte el aviso de privacidad para recibir su reporte.")
    email = d.email.strip().lower()
    if not _re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(422, "El correo no parece válido.")
    nombre = " ".join(d.nombre.split())
    if d.turnos and any(t.trabaja and not (_HORA.match(t.entrada) and _HORA.match(t.salida)) for t in d.turnos):
        raise HTTPException(422, "Revise las horas de entrada y salida.")
    try:
        diag = motor.diagnostico_jornada(d.horas_dia, d.tipo_jornada, d.salario_diario, d.trabajadores)
    except motor.ErrorDatos as e:
        raise HTTPException(422, str(e))
    if not _correo.configurado():
        raise HTTPException(503, "Por ahora no podemos enviar correos. Puede imprimir el resultado desde esta página.")
    desde = _dt.now(_tz.utc) - _td(days=1)
    enviados = db.scalar(_select(_func.count(m.CorreoEnviado.id)).where(
        m.CorreoEnviado.tipo == "reporte_jornada", m.CorreoEnviado.destinatarios == email, m.CorreoEnviado.creado_en >= desde)) or 0
    if enviados >= REPORTES_POR_DIA:
        raise HTTPException(429, f"Ya enviamos {REPORTES_POR_DIA} reportes a este correo hoy. Intente mañana.")
    turnos = [t.model_dump() for t in d.turnos] if d.turnos else None
    rep = reporte_jornada.armar(diag, d.perfil, d.horas_dia, turnos, d.sale_a_comer)
    asunto, html, texto = reporte_jornada.correo(rep, nombre)
    r = envios.registrar_y_enviar(db, "reporte_jornada", [email], asunto, html, texto)
    abogado = None
    if d.quiere_abogado:
        from ..services.crecimiento import base as cb, red
        from ..services.leads import base as leads
        if not d.acepta_contacto:
            raise HTTPException(422, "Autorice que un despacho le contacte para pedir que un abogado revise su caso.")
        if d.estado not in red.ESTADOS_MX:
            raise HTTPException(422, "Elija su estado para buscar un abogado.")
        tel = leads.telefono(d.telefono) if d.telefono else None
        quien = "Empresa (patrón)" if d.perfil == "empresa" else "Persona trabajadora"
        resumen = (f"{quien}. Calculadora de jornada: {rep['total']:g} h a la semana, jornada {diag['tipo_jornada']}. "
                   + rep["veredicto"]["texto"] + (f" Personas con este horario: {d.trabajadores}." if d.trabajadores > 1 else ""))
        caso = red.entregar(db, estado=d.estado, nombre=nombre[:200], tel=tel, email=email,
                            mensaje="Quiere asesoría sobre jornada laboral y horas extra" + (" para su empresa." if d.perfil == "empresa" else "."),
                            resumen=resumen, origen="la calculadora de jornada de Nomira") if cb.config(db).casos_activos else None
        if caso:
            org = db.get(m.Organizacion, caso.organizacion_id)
            auditar(db, None, "caso_nomira_asignado", "cx_caso", caso.id, {"estado": d.estado, "origen": "jornada"}, request, organizacion_id=org.id)
            abogado = {"asignado": True, "despacho": org.nombre}
        else:
            abogado = {"asignado": False, "despacho": None}
        db.commit()
    return {"enviado": bool(r and r.estado == "enviado"), "reporte": rep, "abogado": abogado}


# ---------------------------------------------------------------- simulador de pensión IMSS (Ley 73 y Modalidad 40)
from ..services import pension_imss  # noqa: E402

_pension_ip = Ventana(60, 600)


class Modalidad40In(BaseModel):
    salario_diario: Decimal = Field(gt=0, le=100000)
    semanas: int = Field(ge=1, le=1040)
    inscrito_antes: bool = False  # ya estaba inscrito antes del 22 de octubre de 2026
    ultimo_sbc: Decimal | None = Field(None, gt=0, le=100000)


class PensionIn(BaseModel):
    semanas: int = Field(ge=0, le=3500)
    salario_promedio: Decimal = Field(gt=0, le=100000)  # diario, últimas 250 semanas
    edad: int = Field(ge=60, le=75)
    anio: int | None = Field(None, ge=2023, le=2100)
    esposa: bool = False
    hijos: int = Field(0, ge=0, le=15)
    padres: int = Field(0, ge=0, le=2)
    modalidad40: Modalidad40In | None = None


def calcular_pension_publica(d: PensionIn) -> dict:
    return pension_imss.simular(d.semanas, d.salario_promedio, d.edad, d.anio or _date.today().year, d.esposa, d.hijos, d.padres,
                                d.modalidad40.model_dump() if d.modalidad40 else None)


@router.post("/pension-imss")
def pension_imss_publica(d: PensionIn, request: Request):
    """Simulador público de pensión IMSS Ley 73, con o sin Modalidad 40. No se guarda nada."""
    ip = ip_cliente(request) or "?"
    if _pension_ip.excedida(ip):
        raise HTTPException(429, "Demasiados cálculos seguidos. Espere unos minutos.")
    _pension_ip.registrar(ip)
    try:
        return calcular_pension_publica(d)
    except pension_imss.ErrorDatos as e:
        raise HTTPException(422, str(e))
