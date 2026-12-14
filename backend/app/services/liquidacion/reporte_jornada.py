"""Reporte explicado del diagnóstico de jornada (calculadora pública «¿Cumple mi empresa con las 46 horas?»).

Dos versiones en palabras sencillas: para la empresa y para el trabajador. Se arma con el MISMO diagnóstico del motor
(motor.diagnostico_jornada) y con el horario capturado; nada se inventa ni se guarda. Orientativo: no es asesoría legal.
"""
from __future__ import annotations

import math
from decimal import Decimal
from html import escape

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def _n(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def horas(v: float) -> str:
    r = round(v, 2)
    t = f"{r:,.2f}".rstrip("0").rstrip(".")
    return f"{t} {'hora' if r == 1 else 'horas'}"


def sobran(v: float) -> str:
    return f"{'sobra' if round(v, 2) == 1 else 'sobran'} {horas(v)}"


def pesos(v) -> str:
    return f"${_n(v):,.2f}"


def _hora12(t: str) -> str:
    a, b = (int(x) for x in t.split(":")[:2])
    return f"{(a + 11) % 12 + 1}:{b:02d} {'p. m.' if a >= 12 else 'a. m.'}"


def minutos_turno(t: dict) -> int:
    if not t.get("trabaja") or not t.get("entrada") or not t.get("salida"):
        return 0
    a = [int(x) for x in t["entrada"].split(":")[:2]]
    b = [int(x) for x in t["salida"].split(":")[:2]]
    d = (b[0] * 60 + b[1]) - (a[0] * 60 + a[1])
    return d + 1440 if d <= 0 else d


def resumen_horario(turnos: list[dict]) -> list[str]:
    """«Lunes a viernes: de 9:00 a. m. a 6:00 p. m. (60 min de comida)», agrupando días seguidos iguales."""
    grupos: list[list] = []
    for i, t in enumerate(turnos):
        if not t.get("trabaja"):
            continue
        g = grupos[-1] if grupos else None
        clave = (t["entrada"], t["salida"], int(_n(t.get("comida"))))
        if g and g[1] == i - 1 and g[2] == clave:
            g[1] = i
        else:
            grupos.append([i, i, clave])
    out = []
    for de, a, (ent, sal, com) in grupos:
        dias = DIAS[de] if de == a else (f"{DIAS[de]} y {DIAS[a].lower()}" if a == de + 1 else f"{DIAS[de]} a {DIAS[a].lower()}")
        comida = f" ({com} min de comida)" if com else " (sin tiempo de comida)"
        out.append(f"{dias}: de {_hora12(ent)} a {_hora12(sal)}{comida}")
    return out


def armar(diag: dict, perfil: str, horas_dia: list[Decimal], turnos: list[dict] | None, sale_a_comer: bool) -> dict:
    """{perfil, veredicto: {tono, texto}, horario: [str], total, bueno: [str], atender: [str], hacer: [{titulo, texto}],
    fundamento, valor_hora}. `perfil`: «empresa» o «trabajador»."""
    anios = diag["anios"]
    total = _n(diag["horas_semana"])
    falla = next((f for f in anios if not f["cumple"]), None)
    ultimo = anios[-1]
    extra_final = _n(ultimo["horas_extra"])
    dias = sum(1 for h in horas_dia if h > 0)
    comida_sem = (sum(_n(t.get("comida")) for t in turnos if t.get("trabaja")) / 60) if turnos and not sale_a_comer else 0.0
    sabado = float(horas_dia[5])
    por_dia = math.ceil(extra_final * 60 / dias) if dias else 0
    triples = any(_n(f["triples"]) > 0 for f in anios)
    personas = int(diag.get("trabajadores") or 1)

    if not falla:
        veredicto = {"tono": "bien", "texto": f"Su horario de {horas(total)} a la semana cumple con la jornada máxima en todos los años, hasta 2030."}
    elif falla["anio"] == anios[0]["anio"]:
        veredicto = {"tono": "mal", "texto": f"Hoy su horario de {horas(total)} a la semana ya pasa del máximo legal de {falla['jornada_maxima']} horas. "
                                             "Las horas de más son horas extra y deben pagarse."}
    else:
        veredicto = {"tono": "atencion", "texto": f"Hoy cumple, pero desde {falla['anio']} su horario de {horas(total)} a la semana pasa del máximo "
                                                  f"({falla['jornada_maxima']} horas). Para 2030 {sobran(extra_final)} cada semana."}

    bueno: list[str] = []
    atender: list[str] = []
    cumple = [str(f["anio"]) for f in anios if f["cumple"]]
    if cumple:
        bueno.append(f"Cumple en {', '.join(cumple)}.")
    if dias <= 6:
        bueno.append("Tiene al menos un día de descanso a la semana.")
    if turnos and sale_a_comer and any(t.get("trabaja") and _n(t.get("comida")) > 0 for t in turnos):
        bueno.append("La comida no cuenta como trabajo porque la persona puede salir a comer.")
    if comida_sem > 0:
        atender.append(f"La persona no puede salir a comer, así que esas {horas(comida_sem)} a la semana cuentan como tiempo trabajado.")
    for f in anios:
        if not f["cumple"]:
            extra = f", {horas(_n(f['triples']))} de ellas al triple" if _n(f["triples"]) else ""
            atender.append(f"En {f['anio']} el máximo es {f['jornada_maxima']} horas: {sobran(_n(f['horas_extra']))} por semana{extra}.")
    atender += [a for a in diag.get("avisos", []) if "menores de 18" not in a and "registrar electrónicamente" not in a]

    hacer: list[dict] = []
    if perfil == "empresa":
        if extra_final > 0:
            ej = f" Por ejemplo, salir unos {por_dia} minutos antes (o entrar más tarde) cada día que se trabaja" if dias else ""
            if sabado > 0 and sabado >= extra_final:
                ej += ", o dejar de trabajar el sábado"
            hacer.append({"titulo": f"Ajuste el horario antes de {falla['anio']}.",
                          "texto": f"Para llegar a {ultimo['jornada_maxima']} horas en 2030 hay que quitar {horas(extra_final)} por semana.{ej}. "
                                   "Puede hacerlo poco a poco, al ritmo de cada año."})
        if comida_sem > 0:
            hacer.append({"titulo": "Deje salir a comer.",
                          "texto": f"Si la persona puede salir del centro de trabajo, la comida no cuenta como trabajo y el total baja a {horas(total - comida_sem)} a la semana."})
        if extra_final > 0:
            costo = ultimo["costo_anual_total"] if personas > 1 else ultimo["costo_anual"]
            hacer.append({"titulo": "Si mantiene el horario, pague las horas extra.",
                          "texto": f"Se pagan al doble{' y, las que pasan del límite semanal, al triple' if triples else ''}. En {ultimo['anio']} costarían "
                                   f"{pesos(ultimo['costo_semanal'])} a la semana por persona ({pesos(costo)} al año{' por todas' if personas > 1 else ''}). "
                                   "No pagarlas puede terminar en una demanda."})
        hacer += [{"titulo": "Registre la entrada y salida de cada persona", "texto": "en un sistema electrónico: es obligatorio desde el 1 de enero de 2027."},
                  {"titulo": "Ponga el horario por escrito", "texto": "en el contrato o el reglamento interior, con los días de descanso."},
                  {"titulo": "Sin horas extra para menores.", "texto": "Las personas menores de 18 años no pueden trabajar tiempo extraordinario."},
                  {"titulo": "Revíselo con su abogado laboral", "texto": "antes de cambiar horarios o sueldos."}]
    else:
        if falla:
            hacer.append({"titulo": "Las horas de más son horas extra y se las deben pagar",
                          "texto": f"al doble{' (y al triple las que pasan del límite semanal)' if triples else ''}. Con su sueldo, en {falla['anio']} serían "
                                   f"{pesos(falla['costo_semanal'])} a la semana."})
        else:
            hacer.append({"titulo": "Su horario está dentro de la ley.", "texto": "Si un día le piden quedarse más tiempo, esas horas son extra y se pagan aparte."})
        if comida_sem > 0:
            hacer.append({"titulo": "Si no lo dejan salir a comer, ese tiempo cuenta como trabajado", "texto": f"({horas(comida_sem)} a la semana en su caso)."})
        hacer += [{"titulo": "Guarde pruebas de su horario:", "texto": "anote cada día a qué hora entra y sale, y conserve mensajes, correos o fotos del checador. "
                                                                       "Desde 2027 su patrón debe llevar un registro electrónico; puede pedirle una copia."},
                  {"titulo": "Hable primero con su patrón o con Recursos Humanos", "texto": "y pida por escrito su horario y el pago de las horas extra."},
                  {"titulo": "No deje pasar el tiempo:", "texto": "por regla general, el pago de horas extra se puede reclamar hasta un año después de que se trabajaron."},
                  {"titulo": "Pida orientación", "texto": "a un abogado laboral o a la Procuraduría de la Defensa del Trabajo, que es gratuita."}]
    return {"perfil": perfil, "veredicto": veredicto, "horario": resumen_horario(turnos) if turnos else
            [" · ".join(f"{DIAS[i]}: {horas(float(h))}" for i, h in enumerate(horas_dia) if h > 0)],
            "total": total, "tipo_jornada": diag["tipo_jornada"], "trabajadores": personas, "bueno": bueno, "atender": atender, "hacer": hacer,
            "anios": anios, "valor_hora": diag["valor_hora"], "fundamento": diag["fundamento"]}


def correo(r: dict, nombre: str) -> tuple[str, str, str]:
    """(asunto, html, texto) del reporte para mandarlo por correo."""
    from ..plantillas_correo import MARINO, _base, _boton, _lista, _url

    para = "la empresa" if r["perfil"] == "empresa" else "el trabajador"
    asunto = f"Su reporte de jornada laboral 2026-2030 ({'empresa' if r['perfil'] == 'empresa' else 'trabajador'})"
    color = {"bien": "#065F46", "mal": "#991B1B", "atencion": "#92400E"}[r["veredicto"]["tono"]]
    fondo = {"bien": "#ECFDF5", "mal": "#FEF2F2", "atencion": "#FFFBEB"}[r["veredicto"]["tono"]]
    filas = "".join(f'<tr><td style="padding:6px 8px;border-top:1px solid #eee"><b>{f["anio"]}</b></td><td style="padding:6px 8px;border-top:1px solid #eee">{f["jornada_maxima"]} h</td>'
                    f'<td style="padding:6px 8px;border-top:1px solid #eee">{"Cumple" if f["cumple"] else horas(_n(f["horas_extra"])) + " extra"}</td>'
                    f'<td style="padding:6px 8px;border-top:1px solid #eee;text-align:right">{"—" if f["cumple"] else pesos(f["costo_anual_total"] if r["trabajadores"] > 1 else f["costo_anual"])}</td></tr>'
                    for f in r["anios"])
    hacer = "".join(f'<li style="margin:0 0 8px"><b>{escape(x["titulo"])}</b> {escape(x["texto"])}</li>' for x in r["hacer"])
    h2 = f'style="margin:22px 0 6px;font-size:17px;color:{MARINO}"'
    contenido = f"""
<h1 style="margin:0 0 8px;font-size:22px;color:{MARINO}">Hola, {escape(nombre.split()[0])}: este es su reporte de jornada</h1>
<p style="margin:0 0 14px;color:#64748b;font-size:14px">Reporte para {para} · jornada de 2026 a 2030</p>
<p style="margin:0 0 16px;padding:12px 14px;border-radius:12px;background:{fondo};color:{color};font-weight:700">{escape(r["veredicto"]["texto"])}</p>
<h2 {h2}>El horario revisado</h2>{_lista(r["horario"])}
<p style="margin:6px 0 0">Total: <b>{horas(r["total"])} a la semana</b>, jornada {escape(r["tipo_jornada"])}.</p>
<h2 {h2}>Año por año</h2>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:14px"><tr style="color:#64748b">
<td style="padding:6px 8px">Año</td><td style="padding:6px 8px">Máximo legal</td><td style="padding:6px 8px">Horas extra por semana</td><td style="padding:6px 8px;text-align:right">Costo extra al año</td></tr>{filas}</table>
<h2 {h2}>Lo que está bien</h2>{_lista(r["bueno"] or ["—"])}
<h2 {h2}>Lo que hay que atender</h2>{_lista(r["atender"] or ["Nada por ahora."])}
<h2 {h2}>{"Qué hacer" if r["perfil"] == "empresa" else "Qué puede hacer usted"}</h2><ol style="padding-left:20px;font-size:15px">{hacer}</ol>
{_boton("Volver a la calculadora", _url("/calculadora-jornada"))}
<p style="margin:0;font-size:12px;color:#64748b">Reporte orientativo con los datos que usted capturó; no es asesoría legal: confírmelo con un abogado.
Valor de la hora usado: {pesos(r["valor_hora"])}. Fundamento: {escape(r["fundamento"])}</p>"""
    lineas = [f"Hola, {nombre.split()[0]}: este es su reporte de jornada (para {para}).", "", r["veredicto"]["texto"], "", "El horario revisado:",
              *[f"- {x}" for x in r["horario"]], f"Total: {horas(r['total'])} a la semana.", "", "Año por año:",
              *[f"- {f['anio']}: máximo {f['jornada_maxima']} h; " + ("cumple" if f["cumple"] else f"{horas(_n(f['horas_extra']))} extra") for f in r["anios"]],
              "", "Lo que está bien:", *[f"- {x}" for x in r["bueno"] or ["—"]], "", "Lo que hay que atender:", *[f"- {x}" for x in r["atender"] or ["Nada por ahora."]],
              "", "Qué hacer:", *[f"{i + 1}. {x['titulo']} {x['texto']}" for i, x in enumerate(r["hacer"])], "",
              "Reporte orientativo; no es asesoría legal.", _url("/calculadora-jornada")]
    pie = "Recibe este correo porque pidió su reporte en la calculadora de jornada de Nomira. No le enviaremos publicidad."
    return asunto, _base(r["veredicto"]["texto"], contenido, pie), "\n".join(lineas) + "\n"
