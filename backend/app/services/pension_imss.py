"""Simulador de pensión IMSS por cesantía en edad avanzada o vejez, régimen de la Ley del Seguro Social de 1973
(«Ley 73»), con o sin Modalidad 40 (continuación voluntaria en el régimen obligatorio).

Es una ESTIMACIÓN orientativa: el monto real lo determina el IMSS con el historial oficial de semanas y salarios.

Reglas usadas (revisadas el 15 de diciembre de 2026):
- Cuantía básica e incrementos: tabla del art. 167 LSS 1973, según el salario promedio de las últimas 250 semanas
  expresado en veces el salario mínimo general vigente al pensionarse. Un incremento por cada 52 semanas cotizadas
  después de las primeras 500; un resto de 13 a 26 semanas vale medio incremento y más de 26, uno completo.
- Asignaciones familiares (art. 164): 15 % por esposa(o) o concubina(o) y 10 % por cada hijo con derecho; si no hay
  esposa ni hijos, 10 % por cada padre que dependa del pensionado; sin ninguno, ayuda asistencial del 15 % (art. 166).
- Tope: con asignaciones, hasta el 100 % del salario promedio, salvo que la cuantía sola ya lo pase (art. 169).
- Cesantía (art. 171): 75 % a los 60 años, 80 % a los 61, 85 % a los 62, 90 % a los 63, 95 % a los 64; vejez: 100 %
  a los 65.
- Pensión mínima: un salario mínimo general mensual (art. 168). Por encima de ella se suma el 11 % del decreto
  publicado en el DOF el 5 de enero de 2004.
- Salario promedio topado a 25 UMA, como lo aplica el IMSS (hay jurisprudencia de la Segunda Sala, 2a./J. 164/2019,
  que sostiene un tope de 10 veces el salario mínimo: se avisa).
- Modalidad 40: cuota anual escalonada (14.438 % en 2026, 15.528 % en 2027, … 18.8 % desde 2030). Desde el 22 de
  octubre de 2026 (acuerdo ACDO.AS2.HCT.101026/302.P.DG, DOF 21/10/2026, medida temporal) quien se inscribe o
  reinscribe solo puede cotizar hasta su último salario base de cotización más una UMA, sin pagos retroactivos; quien ya
  estaba inscrito conserva sus condiciones hasta terminar su periodo.
"""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .liquidacion import motor

CENT = Decimal("0.01")
DIAS_ANIO_MES = Decimal(365) / Decimal(12)  # días por mes para pasar de diario a mensual
DIAS_MES_M40 = Decimal("30.4")
SEMANAS_MINIMAS = 500
VENTANA = 250  # semanas del salario promedio
NUEVAS_REGLAS_M40 = date(2026, 10, 22)

# (hasta veces el salario mínimo, cuantía básica %, incremento anual %). Art. 167 LSS 1973.
TABLA_167: list[tuple[Decimal | None, Decimal, Decimal]] = [
    (Decimal(a) if a else None, Decimal(b), Decimal(c)) for a, b, c in [
        ("1.00", "80.00", "0.563"), ("1.25", "77.11", "0.814"), ("1.50", "58.18", "1.178"), ("1.75", "49.23", "1.430"),
        ("2.00", "42.67", "1.615"), ("2.25", "37.65", "1.756"), ("2.50", "33.68", "1.868"), ("2.75", "30.48", "1.958"),
        ("3.00", "27.83", "2.033"), ("3.25", "25.60", "2.096"), ("3.50", "23.70", "2.149"), ("3.75", "22.07", "2.195"),
        ("4.00", "20.65", "2.235"), ("4.25", "19.39", "2.271"), ("4.50", "18.29", "2.302"), ("4.75", "17.30", "2.330"),
        ("5.00", "16.41", "2.355"), ("5.25", "15.61", "2.377"), ("5.50", "14.88", "2.398"), ("5.75", "14.22", "2.416"),
        ("6.00", "13.62", "2.433"), (None, "13.00", "2.450")]]
FACTOR_EDAD = {60: Decimal("0.75"), 61: Decimal("0.80"), 62: Decimal("0.85"), 63: Decimal("0.90"), 64: Decimal("0.95"), 65: Decimal("1")}
# Cuota de Modalidad 40 por año (% del salario elegido), escalonada por la reforma de 2020 hasta 2030.
CUOTA_M40 = {2023: Decimal("11.166"), 2024: Decimal("12.256"), 2025: Decimal("13.347"), 2026: Decimal("14.438"),
             2027: Decimal("15.528"), 2028: Decimal("16.619"), 2029: Decimal("17.709"), 2030: Decimal("18.800")}
FUNDAMENTO = ("Arts. 164, 166, 167, 168, 169 y 171 de la Ley del Seguro Social de 1973 (régimen del 3o. transitorio de la LSS vigente); "
              "decreto DOF 05/01/2004 (11 %); art. 218 LSS (Modalidad 40) y acuerdo ACDO.AS2.HCT.101026/302.P.DG (DOF 21/10/2026).")


class ErrorDatos(ValueError):
    pass



def _num(x: Decimal) -> str:
    """Número sin ceros sobrantes y sin notación científica (80, no 8E+1)."""
    return format(x.normalize(), "f")

def r2(v: Decimal) -> Decimal:
    return v.quantize(CENT, rounding=ROUND_HALF_UP)


def s(v: Decimal) -> str:
    return str(r2(v))


def cuota_m40(anio: int) -> Decimal:
    if anio <= min(CUOTA_M40):
        return CUOTA_M40[min(CUOTA_M40)]
    return CUOTA_M40.get(anio, CUOTA_M40[max(CUOTA_M40)])


def uma_vigente(dia: date) -> tuple[Decimal, str]:
    desde, v = [x for x in motor.UMAS if x[0] <= dia][-1]
    return Decimal(v), desde.isoformat()


def renglon_167(veces: Decimal) -> tuple[str, Decimal, Decimal]:
    previo = Decimal("0")
    for tope, cb, inc in TABLA_167:
        if tope is None or veces <= tope:
            rango = f"hasta {tope}" if previo == 0 else (f"{previo + Decimal('0.01')} a {tope}" if tope else "6.01 o más")
            return rango, cb, inc
        previo = tope
    raise AssertionError


def incrementos(semanas: int) -> Decimal:
    """Incrementos anuales después de 500 semanas: cada 52 semanas uno; resto de 13 a 26, medio; más de 26, uno."""
    extra = max(0, semanas - SEMANAS_MINIMAS)
    anios, resto = divmod(extra, 52)
    return Decimal(anios) + (Decimal("1") if resto > 26 else Decimal("0.5") if resto >= 13 else Decimal("0"))


def asignaciones(esposa: bool, hijos: int, padres: int) -> tuple[Decimal, list[str]]:
    if esposa or hijos:
        det = (["esposa(o) o concubina(o) 15 %"] if esposa else []) + ([f"{hijos} hijo(s) × 10 %"] if hijos else [])
        return Decimal("15") * esposa + Decimal("10") * hijos, det
    if padres:
        return Decimal("10") * padres, [f"{padres} padre(s) que dependen de usted × 10 %"]
    return Decimal("15"), ["ayuda asistencial 15 % (sin esposa, hijos ni padres que dependan de usted)"]


def calcular_pension(semanas: int, salario_promedio: Decimal, edad: int, anio: int, esposa: bool, hijos: int, padres: int) -> dict:
    """Pensión mensual estimada para un escenario."""
    sm, sm_anio = motor.salario_minimo(anio, "general")
    uma, uma_desde = uma_vigente(date(anio, 2, 1) if anio > date.today().year else date.today())
    tope = uma * 25
    salario = min(salario_promedio, tope)
    edad_ef = min(max(edad, 60), 65)
    res = {"semanas": semanas, "salario_promedio_capturado": s(salario_promedio), "salario_promedio": s(salario),
           "topado": salario < salario_promedio, "tope_25_uma": s(tope), "salario_minimo": s(sm), "salario_minimo_anio": sm_anio,
           "uma": s(uma), "edad": edad, "anio": anio, "tiene_derecho": semanas >= SEMANAS_MINIMAS,
           "faltan_semanas": max(0, SEMANAS_MINIMAS - semanas)}
    if not res["tiene_derecho"]:
        return {**res, "pension_mensual": "0.00", "pasos": []}
    veces = salario / sm
    rango, cb, inc = renglon_167(veces)
    n_inc = incrementos(semanas)
    pct = cb + inc * n_inc
    cuantia = salario * pct / 100
    pct_asig, det_asig = asignaciones(esposa, hijos, padres)
    con_asig = cuantia * (1 + pct_asig / 100)
    limite = max(salario, cuantia)
    if con_asig > limite:
        con_asig = limite
    factor = FACTOR_EDAD[edad_ef]
    diaria = con_asig * factor
    mensual = diaria * DIAS_ANIO_MES
    minima = sm * DIAS_ANIO_MES
    if mensual < minima:
        final, aplica_minima, con_11 = minima, True, False
    else:
        final, aplica_minima, con_11 = mensual * Decimal("1.11"), False, True
    tipo = "vejez" if edad_ef >= 65 else "cesantía en edad avanzada"
    pasos = [
        {"concepto": "Salario promedio diario (últimas 250 semanas)", "valor": f"${r2(salario):,.2f}",
         "detalle": f"topado a 25 UMA (${r2(tope):,.2f})" if res["topado"] else "sin tope"},
        {"concepto": "Veces el salario mínimo", "valor": f"{veces.quantize(Decimal('0.01'))}",
         "detalle": f"${r2(salario):,.2f} ÷ ${r2(sm):,.2f} (salario mínimo {sm_anio}) → renglón «{rango}»"},
        {"concepto": "Cuantía básica + incrementos", "valor": f"{pct.quantize(Decimal('0.001'))} %",
         "detalle": f"{cb} % + {inc} % × {_num(n_inc)} incremento(s) por {max(0, semanas - SEMANAS_MINIMAS)} semanas después de las 500"},
        {"concepto": "Cuantía diaria", "valor": f"${r2(cuantia):,.2f}", "detalle": f"${r2(salario):,.2f} × {pct.quantize(Decimal('0.001'))} %"},
        {"concepto": "Asignaciones familiares o ayuda asistencial", "valor": f"+{_num(pct_asig)} %",
         "detalle": "; ".join(det_asig) + (" (topado al 100 % del salario promedio)" if con_asig == limite and cuantia * (1 + pct_asig / 100) > limite else "")},
        {"concepto": f"Porcentaje por edad ({edad_ef} años, {tipo})", "valor": f"{_num(factor * 100)} %", "detalle": f"${r2(con_asig):,.2f} × {_num(factor * 100)} %"},
        {"concepto": "Pensión mensual antes del 11 %", "valor": f"${r2(mensual):,.2f}", "detalle": f"${r2(diaria):,.2f} diarios × 365 ÷ 12"},
        {"concepto": "Pensión mínima o aumento del 11 %", "valor": f"${r2(final):,.2f}",
         "detalle": f"se eleva a la pensión mínima de un salario mínimo (${r2(minima):,.2f})" if aplica_minima else f"${r2(mensual):,.2f} × 1.11"},
    ]
    return {**res, "veces_salario_minimo": str(veces.quantize(Decimal("0.01"))), "renglon": rango, "cuantia_basica_pct": str(cb),
            "incremento_pct": str(inc), "incrementos": str(_num(n_inc)), "porcentaje": str(pct.quantize(Decimal("0.001"))),
            "asignaciones_pct": str(_num(pct_asig)), "factor_edad": str(_num(factor * 100)), "tipo": tipo,
            "pension_mensual": s(final), "pension_minima": aplica_minima, "con_11": con_11, "pasos": pasos}


def simular(semanas: int, salario_promedio: Decimal, edad: int, anio: int, esposa: bool = False, hijos: int = 0, padres: int = 0,
            m40: dict | None = None, hoy: date | None = None) -> dict:
    """Escenario actual, por edad (60 a 65) y, si se pide, con Modalidad 40.

    m40 = {salario_diario, semanas, inscrito_antes (bool), ultimo_sbc (Decimal | None)}."""
    hoy = hoy or date.today()
    if not (0 <= semanas <= 3500):
        raise ErrorDatos("Las semanas cotizadas deben estar entre 0 y 3,500.")
    if not (Decimal("1") <= salario_promedio <= Decimal("100000")):
        raise ErrorDatos("Escriba un salario promedio diario válido.")
    if not (60 <= edad <= 75):
        raise ErrorDatos("La edad para pensionarse por Ley 73 debe ser de 60 años o más.")
    if not (2023 <= anio <= hoy.year + 40):
        raise ErrorDatos("Revise el año en que se pensiona.")
    if not (0 <= hijos <= 15 and 0 <= padres <= 2):
        raise ErrorDatos("Revise el número de hijos o padres.")
    avisos: list[str] = []
    base = calcular_pension(semanas, salario_promedio, edad, anio, esposa, hijos, padres)
    por_edad = []
    for e in range(60, 66):
        x = calcular_pension(semanas, salario_promedio, e, anio, esposa, hijos, padres)
        por_edad.append({"edad": e, "pension_mensual": x["pension_mensual"], "factor": str(_num(FACTOR_EDAD[e] * 100))})
    out = {"actual": base, "por_edad": por_edad, "modalidad40": None}
    if base["topado"]:
        avisos.append("Su salario promedio pasa de 25 UMA: se usó el tope. El IMSS aplica 25 UMA, pero la Segunda Sala de la SCJN "
                      "(jurisprudencia 2a./J. 164/2019) sostiene un tope de 10 veces el salario mínimo; revíselo con un abogado.")
    if base["salario_minimo_anio"] != anio:
        avisos.append(f"Aún no se publica el salario mínimo de {anio}: se usó el de {base['salario_minimo_anio']}.")

    if m40:
        sal = Decimal(str(m40.get("salario_diario") or 0))
        sem = int(m40.get("semanas") or 0)
        if not (1 <= sem <= 1040):
            raise ErrorDatos("Las semanas en Modalidad 40 deben estar entre 1 y 1,040.")
        sm_hoy, _ = motor.salario_minimo(hoy.year, "general")
        uma_hoy, _ = uma_vigente(hoy)
        tope = uma_hoy * 25
        limite_txt = "25 UMA"
        if not m40.get("inscrito_antes"):
            ult = m40.get("ultimo_sbc")
            if ult is None:
                raise ErrorDatos("Escriba su último salario base de cotización: desde el 22 de octubre de 2026 la Modalidad 40 solo permite "
                                 "cotizar hasta ese salario más una UMA.")
            ult = Decimal(str(ult))
            if ult + uma_hoy < tope:
                tope = ult + uma_hoy
                limite_txt = "su último salario base de cotización más una UMA"
        if sal < sm_hoy:
            raise ErrorDatos(f"En Modalidad 40 se cotiza con al menos un salario mínimo (${r2(sm_hoy):,.2f} diarios).")
        ajustado = sal > tope
        sal = min(sal, tope)
        if ajustado:
            avisos.append(f"El salario de Modalidad 40 se ajustó al máximo permitido: ${r2(sal):,.2f} diarios ({limite_txt}).")
        en_ventana = min(sem, VENTANA)
        nuevo_prom = (sal * en_ventana + salario_promedio * (VENTANA - en_ventana)) / VENTANA
        con = calcular_pension(semanas + sem, nuevo_prom, edad, anio, esposa, hijos, padres)
        # costo mes a mes con la cuota de cada año
        meses = int((Decimal(sem) * 7 / DIAS_MES_M40).to_integral_value(rounding=ROUND_HALF_UP)) or 1
        costo, desglose = Decimal("0"), {}
        a, mes = hoy.year, hoy.month
        for _ in range(meses):
            c = sal * DIAS_MES_M40 * cuota_m40(a) / 100
            costo += c
            d = desglose.setdefault(a, {"anio": a, "meses": 0, "cuota_pct": str(cuota_m40(a)), "pago_mensual": s(c), "subtotal": Decimal("0")})
            d["meses"] += 1
            d["subtotal"] += c
            mes += 1
            if mes > 12:
                a, mes = a + 1, 1
        gana = Decimal(con["pension_mensual"]) - Decimal(base["pension_mensual"])
        recupera = int((costo / gana).to_integral_value(rounding=ROUND_HALF_UP)) if gana > 0 else None
        out["modalidad40"] = {
            "salario_diario": s(sal), "salario_ajustado": ajustado, "limite": limite_txt, "semanas": sem, "meses": meses,
            "salario_promedio_nuevo": s(nuevo_prom), "resultado": con, "aumento_mensual": s(gana),
            "costo_total": s(costo), "costo_por_anio": [{**x, "subtotal": s(x["subtotal"])} for x in desglose.values()],
            "meses_para_recuperar": recupera,
        }
        if not m40.get("inscrito_antes"):
            avisos.append("Reglas temporales de Modalidad 40 desde el 22 de octubre de 2026 (DOF 21/10/2026): tope de su último salario "
                          "más una UMA, sin pagos retroactivos e inscripción solo en línea. Quien ya estaba inscrito conserva sus condiciones "
                          "hasta terminar su periodo. El IMSS puede cambiarlas en 2027.")
        avisos.append("Para entrar a Modalidad 40 se piden al menos 52 semanas cotizadas en los últimos 5 años y solicitarla dentro de los "
                      "5 años siguientes a la baja (art. 218 LSS).")
        avisos.append("El costo usa la cuota de cada año (14.438 % en 2026, 15.528 % en 2027 y así hasta 18.8 % en 2030) con el salario "
                      "elegido fijo; el salario en UMA se actualiza cada febrero.")
    if not base["tiene_derecho"]:
        avisos.insert(0, f"Con {semanas} semanas aún no tiene derecho: la Ley 73 pide al menos 500. Le faltan {base['faltan_semanas']}.")
    avisos.append("Para pensionarse con la Ley 73 debe haber cotizado al IMSS antes del 1 de julio de 1997 y conservar sus derechos "
                  "(si dejó de cotizar hace mucho, revise su periodo de conservación de derechos).")
    out.update({"avisos": avisos, "fundamento": FUNDAMENTO,
                "nota": "Estimación orientativa. El IMSS calcula la pensión con su historial oficial de semanas y salarios."})
    return out
