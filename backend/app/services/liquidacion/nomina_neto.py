"""Sueldo bruto ↔ neto y aguinaldo (calculadoras públicas del sitio).

Estimaciones para trabajadores del apartado A (LFT) con un solo patrón:
- ISR: tarifa mensual del art. 96 LISR (Anexo 8 RMF) y subsidio para el empleo (decreto del DOF del 31-dic-2025).
- IMSS: cuotas obreras de la LSS sobre el salario base de cotización (SBC).
- Aguinaldo: art. 87 LFT (mínimo 15 días) y exención de 30 UMA (art. 93 fr. XIV LISR).

Las cifras de 2027 que aún no se publican (UMA, decreto del subsidio) usan las de 2026 y lo avisan."""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from . import motor

CERO = Decimal("0")
D = Decimal
DIAS_MES = D("30.4")

# Subsidio para el empleo: (% de la UMA mensual, límite de ingresos mensuales). Ene-2026 usa 15.59 % de la UMA 2025.
SUBSIDIO: dict[int, tuple[Decimal, Decimal]] = {2026: (D("15.02"), D("11492.66"))}
SUBSIDIO_ENERO: dict[int, Decimal] = {2026: D("15.59")}

# Cuotas obreras IMSS (% del SBC). La de enfermedades y maternidad se cobra solo sobre lo que excede 3 UMA.
CUOTAS_IMSS = [
    ("Enfermedades y maternidad: excedente de 3 UMA", D("0.40"), "Art. 106 fr. II LSS", True),
    ("Enfermedades y maternidad: prestaciones en dinero", D("0.25"), "Art. 107 LSS", False),
    ("Gastos médicos de pensionados", D("0.375"), "Art. 25 LSS", False),
    ("Invalidez y vida", D("0.625"), "Art. 147 LSS", False),
    ("Cesantía en edad avanzada y vejez", D("1.125"), "Art. 168 fr. II LSS", False),
]
PERIODOS = {"diario": D("1"), "semanal": D("7"), "quincenal": D("15.2"), "mensual": DIAS_MES}
# Para prestaciones de la LFT (aguinaldo) el salario diario se saca como en el finiquito: mes ÷ 30, quincena ÷ 15.
DIVISOR_LFT = {"diario": D("1"), "semanal": D("7"), "quincenal": D("15"), "mensual": D("30")}


def r2(v: Decimal) -> Decimal:
    return v.quantize(D("0.01"), ROUND_HALF_UP)


def _uma(anio: int, mes: int, avisos: list[str]) -> Decimal:
    u = motor.uma(date(anio, mes, 1))
    ult = motor.UMAS[-1][0]
    if date(anio, mes, 1) >= date(ult.year + 1, 2, 1):
        avisos.append(f"La UMA de {anio} aún no se publica (sale en enero); se usó la vigente: {motor.pesos(u)} diarios.")
    return u


def subsidio(base_mensual: Decimal, isr: Decimal, anio: int, mes: int, uma_diaria: Decimal, avisos: list[str]) -> Decimal:
    """Subsidio para el empleo: un porcentaje de la UMA mensual si el ingreso no pasa del límite; nunca más que el ISR."""
    if anio not in SUBSIDIO:
        ult = max(SUBSIDIO)
        avisos.append(f"El decreto del subsidio para el empleo de {anio} aún no se publica; se usó el de {ult} "
                      f"({SUBSIDIO[ult][0]} % de la UMA, hasta {motor.pesos(SUBSIDIO[ult][1])} al mes).")
        pct, limite = SUBSIDIO[ult]
    else:
        pct, limite = SUBSIDIO[anio]
        if mes == 1 and anio in SUBSIDIO_ENERO:
            pct = SUBSIDIO_ENERO[anio]
    if base_mensual > limite:
        return CERO
    return min(isr, r2(uma_diaria * DIAS_MES * pct / 100))


def sbc(salario_diario: Decimal, anios_servicio: int, aguinaldo_dias: Decimal, prima_vac_pct: Decimal, al: date,
        uma_diaria: Decimal, sm: Decimal) -> tuple[Decimal, Decimal]:
    """(factor de integración, SBC diario con tope de 25 UMA y piso del salario mínimo)."""
    vac = D(motor.dias_vacaciones(max(1, anios_servicio), al))
    factor = (1 + (aguinaldo_dias + vac * prima_vac_pct / 100) / 365).quantize(D("0.0001"), ROUND_HALF_UP)
    return factor, r2(min(max(salario_diario * factor, sm), uma_diaria * 25))


def neto(salario: Decimal, periodo: str = "mensual", anio: int = 2026, mes: int = 1, zona: str = "general",
         anios_servicio: int = 1, aguinaldo_dias: Decimal = D("15"), prima_vac_pct: Decimal = D("25")) -> dict:
    """Del sueldo bruto al neto: ISR (art. 96 LISR) − subsidio para el empleo y cuotas obreras del IMSS."""
    if periodo not in PERIODOS:
        raise motor.ErrorDatos("Periodo no válido.")
    if salario <= 0:
        raise motor.ErrorDatos("Capture un sueldo mayor que cero.")
    avisos: list[str] = []
    mensual = r2(salario * DIAS_MES / PERIODOS[periodo])  # sin redondear el diario primero: 25,000 al mes son 25,000.00
    diario = r2(mensual / DIAS_MES)
    u = _uma(anio, mes, avisos)
    sm, anio_sm = motor.salario_minimo(anio, zona)
    if anio_sm != anio:
        avisos.append(f"Se usó el salario mínimo de {anio_sm}.")
    if diario < sm:
        avisos.append(f"El sueldo es menor que el salario mínimo de {anio} ({motor.pesos(sm)} diarios). Por una jornada completa, la ley no permite pagar menos.")
    if anio > max(motor.TARIFAS_ISR):
        avisos.append(f"Se usó la tarifa del ISR de {max(motor.TARIFAS_ISR)}: sigue vigente mientras el SAT no publique otra.")
    al = date(anio, mes, 1)
    solo_minimo = diario <= sm
    # ISR
    isr = motor.isr_mensual(mensual, anio)
    sub = subsidio(mensual, isr, anio, mes, u, avisos)
    isr_ret = CERO if solo_minimo else r2(isr - sub)
    # IMSS
    factor, sbc_d = sbc(diario, anios_servicio, aguinaldo_dias, prima_vac_pct, al, u, sm)
    lineas_imss = []
    imss = CERO
    for nombre, pct, fund, excedente in CUOTAS_IMSS:
        base = max(CERO, sbc_d - 3 * u) if excedente else sbc_d
        imp = r2(base * DIAS_MES * pct / 100)
        if imp:
            lineas_imss.append({"concepto": nombre, "porcentaje": str(pct), "importe": str(imp), "fundamento": fund})
        imss += imp
    if solo_minimo:
        avisos.append("Con salario mínimo no se retiene ISR (art. 96 LISR) y las cuotas obreras del IMSS las paga el patrón (art. 36 LSS).")
        imss = CERO
    neto_mes = r2(mensual - isr_ret - imss)
    f = PERIODOS[periodo] / DIAS_MES
    por = lambda v: str(r2(v * f))  # noqa: E731
    return {
        "anio": anio, "periodo": periodo, "zona": zona,
        "bruto": {"periodo": por(mensual), "mensual": str(mensual), "diario": str(diario)},
        "isr": {"tarifa": str(isr), "subsidio": str(sub), "retencion": str(isr_ret), "retencion_periodo": por(isr_ret),
                "fundamento": "Art. 96 LISR; Anexo 8 RMF; decreto del subsidio para el empleo"},
        "imss": {"total": str(r2(imss)), "total_periodo": por(imss), "sbc": str(sbc_d), "factor": str(factor), "detalle": [] if solo_minimo else lineas_imss},
        "neto": {"periodo": por(neto_mes), "mensual": str(neto_mes), "anual_aprox": str(r2(neto_mes * 12))},
        "tasa_efectiva": str(r2((mensual - neto_mes) / mensual * 100)) if mensual else "0",
        "parametros": {"uma": str(u), "salario_minimo": str(sm), "tope_sbc": str(r2(u * 25))},
        "avisos": avisos,
        "nota": "Estimación con un solo patrón y sin otras percepciones (vales, horas extra, bonos) ni deducciones (Infonavit, Fonacot, pensión alimenticia). El ajuste anual puede cambiar el ISR.",
    }


def bruto_desde_neto(neto_deseado: Decimal, periodo: str = "mensual", **kw) -> dict:
    """Qué sueldo bruto da un neto: búsqueda binaria sobre el cálculo de neto()."""
    if neto_deseado <= 0:
        raise motor.ErrorDatos("Capture un neto mayor que cero.")
    bajo, alto = neto_deseado, neto_deseado * 2 + 1000
    r = None
    for _ in range(60):
        medio = (bajo + alto) / 2
        r = neto(r2(medio), periodo, **kw)
        if D(r["neto"]["periodo"]) < neto_deseado:
            bajo = medio
        else:
            alto = medio
        if alto - bajo < D("0.005"):
            break
    return neto(r2(alto), periodo, **kw)


def aguinaldo(salario: Decimal, periodo: str = "mensual", anio: int = 2026, dias_aguinaldo: Decimal = D("15"),
              fecha_ingreso: date | None = None, dias_trabajados: int | None = None, zona: str = "general") -> dict:
    """Aguinaldo (art. 87 LFT) proporcional a los días trabajados del año, con ISR estimado de dos formas."""
    if periodo not in PERIODOS:
        raise motor.ErrorDatos("Periodo no válido.")
    if salario <= 0:
        raise motor.ErrorDatos("Capture un sueldo mayor que cero.")
    avisos: list[str] = []
    if dias_aguinaldo < 15:
        dias_aguinaldo = D("15")
        avisos.append("La ley da por lo menos 15 días de aguinaldo (art. 87 LFT); se usaron 15.")
    diario = r2(salario / DIVISOR_LFT[periodo])
    inicio, fin = date(anio, 1, 1), date(anio, 12, 31)
    dias_anio = (fin - inicio).days + 1
    if dias_trabajados is None:
        desde = max(inicio, fecha_ingreso) if fecha_ingreso else inicio
        if desde > fin:
            raise motor.ErrorDatos("La fecha de ingreso es posterior al año del cálculo.")
        dias_trabajados = (fin - desde).days + 1
    dias_trabajados = max(0, min(dias_trabajados, dias_anio))
    dias_pagar = (dias_aguinaldo * dias_trabajados / dias_anio).quantize(D("0.0001"), ROUND_HALF_UP)
    bruto = r2(diario * dias_pagar)
    u = _uma(anio, 12, avisos)
    exento = min(bruto, r2(u * 30))
    gravado = r2(bruto - exento)
    sueldo_mes = r2(diario * DIAS_MES)
    sm, _ = motor.salario_minimo(anio, zona)
    # Forma 1 (art. 96 LISR): el gravado se suma al sueldo del mes.
    isr96 = r2(max(CERO, motor.isr_mensual(sueldo_mes + gravado, anio) - motor.isr_mensual(sueldo_mes, anio))) if gravado else CERO
    # Forma 2 (art. 174 RLISR): tasa sobre la parte mensual del aguinaldo gravado.
    isr174 = CERO
    if gravado:
        mensualizado = r2(gravado / 365 * DIAS_MES)
        dif = motor.isr_mensual(sueldo_mes + mensualizado, anio) - motor.isr_mensual(sueldo_mes, anio)
        isr174 = r2(gravado * dif / mensualizado) if mensualizado else CERO
    retencion = min(isr96, isr174)
    if anio > max(motor.TARIFAS_ISR):
        avisos.append(f"Se usó la tarifa del ISR de {max(motor.TARIFAS_ISR)}: sigue vigente mientras el SAT no publique otra.")
    if diario < sm:
        avisos.append(f"El sueldo es menor que el salario mínimo de {anio} ({motor.pesos(sm)} diarios).")
    pago = f"a más tardar el 19 de diciembre de {anio}"  # «antes del día 20 de diciembre» (art. 87 LFT)
    return {
        "anio": anio, "salario_diario": str(diario), "dias_aguinaldo": str(dias_aguinaldo), "dias_trabajados": dias_trabajados,
        "dias_anio": dias_anio, "dias_a_pagar": str(dias_pagar.quantize(D("0.01"))), "bruto": str(bruto),
        "operacion": f"{motor.pesos(diario)} × {dias_aguinaldo} días × {dias_trabajados}/{dias_anio} días trabajados",
        "exento": str(exento), "gravado": str(gravado), "uma": str(u),
        "isr": {"art96": str(isr96), "art174": str(isr174), "retencion": str(retencion)},
        "neto": str(r2(bruto - retencion)), "fecha_limite": pago,
        "fundamento": "Art. 87 LFT; art. 93 fr. XIV y 96 LISR; art. 174 RLISR",
        "avisos": avisos,
        "nota": "El patrón elige cómo retener el ISR del aguinaldo; aquí se muestra la forma que retiene menos. El ajuste anual puede cambiar el resultado.",
    }
