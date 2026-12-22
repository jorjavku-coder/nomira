"""Calendario de cumplimiento de una empresa (módulo «rh»).

Qué es: un calendario de APOYO. Con unos cuantos datos de la empresa (cuántos trabajadores tiene, si es persona moral o
física, si presta servicios especializados) arma las fechas de sus obligaciones laborales y de seguridad social más
comunes, avisa antes de que venzan y guarda la evidencia de que se cumplieron.

Qué no es: asesoría jurídica ni contable, ni la lista completa de obligaciones de una empresa. Cada obligación trae su
fundamento para que el responsable lo revise; el resultado depende de los datos capturados.

Fuentes revisadas el 22 de diciembre de 2026 (solo leyes y normas vigentes a esa fecha):
- LFT art. 87 (aguinaldo antes del 20 de diciembre) y art. 122 (PTU dentro de los 60 días siguientes a la declaración
  anual: 30 de mayo personas morales, 29 de junio personas físicas, según el SAT).
- Reforma a la jornada: art. 123 constitucional (DOF 3-mar-2026) y LFT (DOF 1-may-2026): 46 h en 2027, 44 en 2028,
  42 en 2029 y 40 en 2030; registro electrónico de jornada (art. 132, fr. XXXIV) obligatorio desde el 1-ene-2027.
- LSS art. 74 y RACERF art. 32, fr. V: determinación anual de la prima de riesgo durante febrero (opcional con menos
  de 10 trabajadores, art. 72 LSS).
- LSS art. 15-A y Ley del Infonavit art. 29 Bis: ICSOE y SISUB a más tardar el día 17 de enero, mayo y septiembre;
  si vence en día inhábil se recorre al siguiente hábil (lineamientos del IMSS, regla 5.5).
- LFT art. 15: renovación del REPSE cada tres años, dentro de los tres meses previos al vencimiento.
- NOM-035-STPS-2018: política y difusión (todos); identificación de factores de riesgo con 16 o más trabajadores
  (Guía II de 16 a 50; Guía III con más de 50), al menos cada dos años.
- NOM-019-STPS-2011: constituir la comisión de seguridad e higiene (5.1) y recorridos de verificación al menos
  trimestrales (9.5).
- LFPDPPP (DOF 20-mar-2025) arts. 15 y 16: aviso de privacidad; art. 31: 20 días hábiles para responder derechos ARCO.
- «Ley Silla» (DOF 19-dic-2024, LFT arts. 132 fr. V y 423): asientos con respaldo y reglamento interior actualizado.
"""
from __future__ import annotations

import calendar as _cal
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ..agenda.dias import Calendario

REVISADO = "22 de diciembre de 2026"
VENTANA = 400  # días hacia adelante que se generan
REPETICIONES = {"unica": "Una sola vez", "mensual": "Cada mes", "trimestral": "Cada trimestre", "anual": "Cada año"}
UMBRALES = (15, 7, 1, 0)


@dataclass
class Perfil:
    trabajadores: int
    tipo_persona: str = "moral"
    servicios_especializados: bool = False
    repse_fecha: date | None = None
    nom035_ultima: date | None = None
    contados: bool = True  # el número de trabajadores salió de RH (no capturado a mano)


@dataclass
class Obligacion:
    clave: str
    titulo: str
    autoridad: str
    fundamento: str
    que_hacer: str
    evidencia: str
    tipo: str  # unica | anual | cuatrimestral_icsoe | trimestral | cada_anios | jornada
    aplica: Callable[[Perfil], bool]
    mes_dia: tuple[int, int] | None = None  # para «anual»
    habil: bool = False  # si vence en día inhábil, se recorre al siguiente hábil
    anios: int = 0  # para «cada_anios»
    vence_unica: date | None = None  # fecha fija de una obligación única; sin fecha: «ya exigible»


def _con_trab(p: Perfil) -> bool:
    return p.trabajadores > 0


CATALOGO: list[Obligacion] = [
    Obligacion("jornada", "Horarios dentro de la jornada máxima", "STPS",
               "Art. 123, apartado A, fr. IV constitucional (DOF 3-mar-2026) y transitorios de la reforma a la LFT (DOF 1-may-2026).",
               "Ajustar horarios, turnos y contratos a la nueva jornada máxima semanal sin bajar sueldos ni prestaciones.",
               "Horarios actualizados, contratos o convenios firmados y avisos al personal.",
               "jornada", _con_trab),
    Obligacion("registro_jornada", "Registro electrónico de jornada", "STPS",
               "LFT art. 132, fr. XXXIV (DOF 1-may-2026). Multa de 250 a 5,000 UMA (art. 994, fr. IV Bis).",
               "Registrar de forma electrónica la hora de entrada y salida de cada trabajador y tenerlo a disposición de la autoridad. Puede usar Recursos humanos → Asistencias: cada trabajador marca desde su portal y el Excel queda listo para la autoridad.",
               "Excel de Asistencias de una semana de prueba con todos los trabajadores.",
               "unica", _con_trab, vence_unica=date(2026, 12, 31)),
    Obligacion("aguinaldo", "Pago de aguinaldo", "STPS / PROFEDET",
               "LFT art. 87: antes del 20 de diciembre, mínimo 15 días de salario (proporcional si no trabajó el año completo).",
               "Calcular y pagar el aguinaldo de cada trabajador.",
               "Recibos o CFDI de nómina del aguinaldo.",
               "anual", _con_trab, mes_dia=(12, 19)),
    Obligacion("ptu", "Reparto de utilidades (PTU)", "STPS / SAT",
               "LFT art. 122: dentro de los 60 días siguientes a la fecha en que debe pagarse el impuesto anual.",
               "Si la declaración anual reporta utilidad a repartir, pagar la PTU a cada trabajador con derecho.",
               "Cálculo de la PTU, recibos o CFDI de nómina y copia de la declaración anual entregada a los trabajadores.",
               "anual", _con_trab),
    Obligacion("prima_riesgo", "Determinación anual de la prima de riesgo de trabajo", "IMSS",
               "LSS art. 74 y RACERF art. 32, fr. V: se presenta durante febrero. Con menos de 10 trabajadores es opcional (art. 72 LSS).",
               "Revisar la siniestralidad del año anterior y presentar la determinación (SUA / IDSE).",
               "Acuse de presentación del IMSS y archivo de la determinación.",
               "anual", lambda p: p.trabajadores >= 10, mes_dia=(2, 0), habil=True),
    Obligacion("icsoe", "Informativa de contratos especializados (ICSOE y SISUB)", "IMSS / Infonavit",
               "LSS art. 15-A y Ley del Infonavit art. 29 Bis: cada cuatrimestre, a más tardar el día 17 de enero, mayo y septiembre.",
               "Informar al IMSS (ICSOE) y al Infonavit (SISUB) los contratos de servicios u obras especializadas del cuatrimestre, aunque no haya habido contratos nuevos.",
               "Acuses del ICSOE y del SISUB.",
               "cuatrimestral_icsoe", lambda p: p.servicios_especializados, habil=True),
    Obligacion("repse", "Renovación del REPSE", "STPS",
               "LFT art. 15: el registro se renueva cada tres años; la solicitud se presenta dentro de los tres meses previos al vencimiento.",
               "Solicitar la renovación en repse.stps.gob.mx en cuanto se abra la ventana de tres meses.",
               "Acuse de la solicitud y nuevo aviso de registro.",
               "cada_anios", lambda p: p.servicios_especializados and p.repse_fecha is not None, anios=3),
    Obligacion("nom035_politica", "NOM-035: política de prevención de riesgos psicosociales", "STPS",
               "NOM-035-STPS-2018, numeral 5.1 y siguientes: aplica a todos los centros de trabajo, sin importar su tamaño.",
               "Tener por escrito la política de prevención de riesgos psicosociales, difundirla al personal e identificar a quien vivió acontecimientos traumáticos severos.",
               "Política firmada, constancia de difusión y registro de la identificación (Guía I o mecanismo propio).",
               "unica", _con_trab),
    Obligacion("nom035_evaluacion", "NOM-035: identificación de factores de riesgo psicosocial", "STPS",
               "NOM-035-STPS-2018: obligatoria con 16 o más trabajadores (Guía II de 16 a 50; Guía III con más de 50, que incluye el entorno organizacional). Se repite al menos cada dos años.",
               "Aplicar el cuestionario que corresponda, analizar resultados y poner en marcha las medidas de control.",
               "Cuestionarios aplicados, informe de resultados y programa de medidas.",
               "cada_anios", lambda p: p.trabajadores >= 16, anios=2),
    Obligacion("comision_constituir", "Comisión de seguridad e higiene constituida", "STPS",
               "LFT arts. 509 y 510; NOM-019-STPS-2011, numerales 5.1 y 5.4.",
               "Constituir la comisión con representantes del patrón y de los trabajadores, levantar su acta y su programa anual de recorridos (30 días después de constituirla).",
               "Acta de constitución y programa anual de recorridos.",
               "unica", _con_trab),
    Obligacion("comision_recorrido", "Recorrido de verificación de la comisión de seguridad e higiene", "STPS",
               "NOM-019-STPS-2011, numeral 9.5: los recorridos del programa anual se hacen al menos cada trimestre.",
               "Hacer el recorrido de verificación del trimestre y levantar el acta.",
               "Acta del recorrido con hallazgos y acciones.",
               "trimestral", _con_trab),
    Obligacion("aviso_privacidad", "Aviso de privacidad conforme a la ley de 2025", "Secretaría Anticorrupción y Buen Gobierno",
               "LFPDPPP (DOF 20-mar-2025) arts. 15 y 16. Las solicitudes de derechos ARCO se responden en 20 días hábiles (art. 31).",
               "Revisar que el aviso de privacidad (de clientes y de trabajadores) tenga todo lo que pide la ley nueva y que esté a la vista.",
               "Aviso de privacidad vigente y dónde se publica o entrega.",
               "unica", lambda p: True),
    Obligacion("ley_silla", "«Ley Silla»: asientos y reglamento interior", "STPS",
               "LFT art. 132, fr. V y art. 423 (DOF 19-dic-2024, vigente desde el 17-jun-2025).",
               "Dar asientos con respaldo a quien trabaja de pie y actualizar el reglamento interior de trabajo con las pausas.",
               "Fotos o inventario de asientos y reglamento interior actualizado.",
               "unica", _con_trab),
]
POR_CLAVE = {o.clave: o for o in CATALOGO}
# Únicas sin fecha propia: ya son obligatorias, así que se piden revisar (no «vencen hoy» ni generan avisos diarios)
REVISAR = {o.clave for o in CATALOGO if o.tipo == "unica" and o.vence_unica is None}
JORNADA = {2027: 46, 2028: 44, 2029: 42, 2030: 40}
CUATRI = {1: "3er cuatrimestre", 5: "1er cuatrimestre", 9: "2o cuatrimestre"}
TRIM = {3: 1, 6: 2, 9: 3, 12: 4}
ORDINAL = {1: "1er", 2: "2o", 3: "3er", 4: "4o"}


# ------------------------------------------------------------------ fechas

_CAL = Calendario()


def _habil(d: date) -> date:
    return d if _CAL.habil(d) else _CAL.siguiente_habil(d)


def _ultimo_dia(anio: int, mes: int) -> date:
    return date(anio, mes, _cal.monthrange(anio, mes)[1])


def _sumar_anios(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:  # 29 de febrero
        return d.replace(year=d.year + n, day=28)


def _sumar_meses(d: date, n: int) -> date:
    mes = d.month - 1 + n
    anio, mes = d.year + mes // 12, mes % 12 + 1
    return date(anio, mes, min(d.day, _cal.monthrange(anio, mes)[1]))


def fechas(o: Obligacion, p: Perfil, desde: date, hasta: date) -> list[tuple[str, date, str]]:
    """(periodo, vence, título) de las obligaciones de fecha fija entre `desde` y `hasta`."""
    res: list[tuple[str, date, str]] = []
    anios = range(desde.year, hasta.year + 1)
    if o.tipo == "jornada":
        for a, h in JORNADA.items():
            v = date(a - 1, 12, 31)  # lista a más tardar el día anterior a que entre en vigor
            if desde <= v <= hasta:
                res.append((str(a), v, f"Horarios de máximo {h} horas a la semana (desde el 1 de enero de {a})"))
    elif o.tipo == "anual":
        for a in anios:
            if o.clave == "ptu":
                v = date(a, 5, 30) if p.tipo_persona == "moral" else date(a, 6, 29)
            elif o.mes_dia and o.mes_dia[1] == 0:
                v = _ultimo_dia(a, o.mes_dia[0])
            else:
                v = date(a, *o.mes_dia)
            v = _habil(v) if o.habil else v
            if desde <= v <= hasta:
                res.append((str(a), v, f"{o.titulo} {a}"))
    elif o.tipo == "cuatrimestral_icsoe":
        for a in anios:
            for mes, nombre in CUATRI.items():
                v = _habil(date(a, mes, 17))
                if desde <= v <= hasta:
                    año_per = a - 1 if mes == 1 else a
                    res.append((f"{a}-{mes:02d}", v, f"ICSOE y SISUB: {nombre} de {año_per}"))
    elif o.tipo == "trimestral":
        for a in anios:
            for mes, t in TRIM.items():
                v = _ultimo_dia(a, mes)
                if desde <= v <= hasta:
                    res.append((f"{a}-T{t}", v, f"Recorrido de la comisión de seguridad e higiene: {ORDINAL[t]} trimestre de {a}"))
    return res


def _propia_fechas(x: m.CuPropia, desde: date, hasta: date) -> list[tuple[str, date]]:
    if x.repeticion == "unica":
        return [("unica", x.primera_fecha)]
    paso = {"mensual": 1, "trimestral": 3, "anual": 12}[x.repeticion]
    res, d, i = [], x.primera_fecha, 0
    while d <= hasta and i < 600:
        if d >= desde:
            res.append((d.isoformat(), d))
        i += 1
        d = _sumar_meses(x.primera_fecha, paso * i)
    return res


# ------------------------------------------------------------------ perfil y sincronización

def contar_trabajadores(db: Session, empresa_id: int) -> int:
    return db.scalar(select(func.count()).select_from(m.RhEmpleado).where(m.RhEmpleado.empresa_id == empresa_id,
                                                                         m.RhEmpleado.estado == "activo")) or 0


def perfil(db: Session, emp: m.RhEmpresa) -> tuple[Perfil, m.CuPerfil | None]:
    f = db.get(m.CuPerfil, emp.id)
    n = f.trabajadores if f and f.trabajadores is not None else contar_trabajadores(db, emp.id)
    return Perfil(trabajadores=n, tipo_persona=f.tipo_persona if f else "moral",
                  servicios_especializados=bool(f and f.servicios_especializados), repse_fecha=f.repse_fecha if f else None,
                  nom035_ultima=f.nom035_ultima if f else None, contados=not (f and f.trabajadores is not None)), f


def _intocable(db: Session, t: m.CuTarea) -> bool:
    """Una tarea con trabajo encima no se borra aunque cambie el perfil."""
    if t.estado != "pendiente" or t.nota or t.responsable_id:
        return True
    return bool(db.scalar(select(m.CuEvidencia.id).where(m.CuEvidencia.tarea_id == t.id).limit(1)))


def sincronizar(db: Session, emp: m.RhEmpresa, ref: date) -> None:
    """Crea las tareas que faltan y quita las pendientes que ya no aplican. Es idempotente."""
    p, _ = perfil(db, emp)
    hasta = ref + timedelta(days=VENTANA)
    tareas = list(db.scalars(select(m.CuTarea).where(m.CuTarea.empresa_id == emp.id)))
    existentes = {(t.clave, t.periodo): t for t in tareas}
    quiere: set[tuple[str, str]] = set()

    def crear(clave: str, periodo: str, vence: date, titulo: str) -> None:
        quiere.add((clave, periodo))
        if (clave, periodo) not in existentes:
            t = m.CuTarea(organizacion_id=emp.organizacion_id, empresa_id=emp.id, clave=clave, periodo=periodo, titulo=titulo[:200],
                          vence=vence, estado="pendiente", aviso_nivel=99)
            db.add(t)
            existentes[(clave, periodo)] = t
        elif periodo != "unica":
            t = existentes[(clave, periodo)]
            if t.estado == "pendiente" and t.vence != vence:  # cambió el perfil (p. ej. persona física): se corrige la fecha
                t.vence, t.titulo, t.aviso_nivel = vence, titulo[:200], 99

    for o in CATALOGO:
        if not o.aplica(p):
            continue
        if o.tipo == "unica":
            crear(o.clave, "unica", existentes[(o.clave, "unica")].vence if (o.clave, "unica") in existentes else (o.vence_unica or ref), o.titulo)
        elif o.tipo == "cada_anios":
            propias = sorted((t for (c, _), t in existentes.items() if c == o.clave), key=lambda t: t.vence)
            for t in propias:
                quiere.add((t.clave, t.periodo))
            ultima = propias[-1] if propias else None
            libre = ultima is not None and len(propias) == 1 and not _intocable(db, ultima)
            if ultima is None or libre:  # la primera sale del perfil; si cambia el perfil, se recalcula
                base = p.repse_fecha if o.clave == "repse" else p.nom035_ultima
                vence = _sumar_anios(base, o.anios) if base else (ultima.vence if libre and not base else ref)
                if o.clave == "repse":
                    while vence < ref - timedelta(days=90):  # registro viejo: el siguiente vencimiento
                        vence = _sumar_anios(vence, o.anios)
                if ultima is None:
                    crear(o.clave, vence.isoformat(), vence, o.titulo)
                elif ultima.vence != vence:
                    quiere.discard((ultima.clave, ultima.periodo))
                    del existentes[(ultima.clave, ultima.periodo)]
                    ultima.vence, ultima.periodo, ultima.aviso_nivel = vence, vence.isoformat(), 99
                    existentes[(ultima.clave, ultima.periodo)] = ultima
                    quiere.add((ultima.clave, ultima.periodo))
            elif ultima.estado == "cumplida":
                base = ultima.vence if o.clave == "repse" else (ultima.cumplida_en or ultima.vence)
                vence = _sumar_anios(base, o.anios)
                crear(o.clave, vence.isoformat(), vence, o.titulo)
        else:
            for periodo, vence, titulo in fechas(o, p, ref, hasta):
                crear(o.clave, periodo, vence, titulo)
            for (c, per), t in existentes.items():  # las ya creadas de esta obligación se conservan
                if c == o.clave and (t.vence < ref or t.estado != "pendiente"):
                    quiere.add((c, per))

    for x in db.scalars(select(m.CuPropia).where(m.CuPropia.empresa_id == emp.id, m.CuPropia.activa.is_(True))):
        for periodo, vence in _propia_fechas(x, ref, hasta):
            crear(f"p{x.id}", periodo, vence, x.titulo)
        for (c, per), t in existentes.items():
            if c == f"p{x.id}" and (t.vence < ref or t.estado != "pendiente"):
                quiere.add((c, per))

    for clave_per, t in list(existentes.items()):
        if clave_per not in quiere and t.id and not _intocable(db, t):
            db.delete(t)
    db.flush()


# ------------------------------------------------------------------ presentación

def estado_visible(t: m.CuTarea, ref: date) -> str:
    if t.estado != "pendiente":
        return t.estado
    if t.clave in REVISAR:
        return "revisar"
    dias = (t.vence - ref).days
    return "vencida" if dias < 0 else "por_vencer" if dias <= 15 else "pendiente"


def info(clave: str, db: Session | None = None) -> dict:
    o = POR_CLAVE.get(clave)
    if o:
        return {"autoridad": o.autoridad, "fundamento": o.fundamento, "que_hacer": o.que_hacer, "evidencia": o.evidencia, "propia": False}
    if clave.startswith("p") and db is not None:
        x = db.get(m.CuPropia, int(clave[1:]))
        if x:
            return {"autoridad": None, "fundamento": None, "que_hacer": x.descripcion, "evidencia": None, "propia": True,
                    "propia_id": x.id, "repeticion": x.repeticion}
    return {"autoridad": None, "fundamento": None, "que_hacer": None, "evidencia": None, "propia": True}


def aplicables(p: Perfil) -> list[dict]:
    """Qué obligaciones del catálogo aplican con este perfil y por qué no las demás (para que la empresa lo entienda)."""
    motivos = {"prima_riesgo": "Con menos de 10 trabajadores es opcional.", "icsoe": "Solo si presta servicios u obras especializadas.",
               "repse": "Capture la fecha de su registro REPSE para calcular la renovación.",
               "nom035_evaluacion": "Obligatoria a partir de 16 trabajadores."}
    return [{"clave": o.clave, "titulo": o.titulo, "aplica": o.aplica(p), "motivo": None if o.aplica(p) else motivos.get(o.clave, "Sin trabajadores registrados.")}
            for o in CATALOGO]


# ------------------------------------------------------------------ avisos

def umbral(dias: int) -> int:
    if dias < 0:
        return -1
    for u in sorted(UMBRALES):
        if dias <= u:
            return u
    return 99


def avisos(db: Session, ref: date) -> int:
    """Notificación en el celular a 15, 7, 1 y 0 días, y una vez vencida. Va al responsable o, si no hay, a los
    administradores. Cada umbral se avisa una sola vez. No incluye datos personales de trabajadores."""
    from .. import modulos, push
    enviados = 0
    pend = list(db.scalars(select(m.CuTarea).where(m.CuTarea.estado == "pendiente", m.CuTarea.vence <= ref + timedelta(days=15))))
    activos: dict[int, bool] = {}
    for t in pend:
        if t.clave in REVISAR:
            continue
        u = umbral((t.vence - ref).days)
        if u >= t.aviso_nivel or u == 99:
            continue
        if t.organizacion_id not in activos:
            org = db.get(m.Organizacion, t.organizacion_id)
            activos[t.organizacion_id] = bool(org and org.estado == "activa" and "rh" in modulos.activos(db, t.organizacion_id))
        t.aviso_nivel = u
        if not activos[t.organizacion_id]:
            continue
        dest = [t.responsable_id] if t.responsable_id else list(db.scalars(select(m.Usuario.id).where(
            m.Usuario.organizacion_id == t.organizacion_id, m.Usuario.rol == "administrador", m.Usuario.activo.is_(True))))
        cuando = "venció" if u < 0 else "vence hoy" if u == 0 else "vence mañana" if u == 1 else f"vence en {(t.vence - ref).days} días"
        for uid in dest:
            enviados += push.enviar(db, uid, "Calendario de cumplimiento", f"{t.titulo}: {cuando}.", "/rh/cumplimiento", f"cu{t.id}")
    db.commit()
    return enviados
