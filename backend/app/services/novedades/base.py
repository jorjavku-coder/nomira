"""Novedades legales: Diario Oficial de la Federación (automático) y periódicos oficiales estatales (cotejo).

Cómo funciona
- DOF: una vez cada pocas horas se lee el sumario del día con el servicio de datos abiertos del DOF
  (SIDOF, Secretaría de Gobernación: /dof/sidof/notas/dd-mm-aaaa). No pide contraseñas ni hay CAPTCHA. Se guarda el
  título, el organismo, la edición y la liga oficial (dof.gob.mx); el texto oficial siempre se consulta en el DOF.
- Estados: no hay un servicio uniforme para los 32 periódicos oficiales. Nomira da la liga oficial de cada uno y el
  despacho puede pegar el sumario o índice de una edición: Nomira lo separa por renglón, lo clasifica por materia y lo
  guarda solo para ese despacho. No se consulta ningún periódico estatal en automático.
- Clasificación por materia: reglas de palabras clave sobre el título y el organismo. Es orientativa y lo dice: el
  abogado decide qué le aplica.
"""
from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from datetime import date, datetime, timedelta

import httpx
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...config import ajustes

log = logging.getLogger("nomira.novedades")
AGENTE = "Nomira/1.0 (+https://nomirasoft.com; novedades legales)"

MATERIAS: dict[str, dict] = {
    "laboral": {"nombre": "Laboral y seguridad social", "claves": [
        "trabajo", "laboral", "salario", "salarios minimos", "imss", "seguro social", "infonavit", "stps", "sindica", "jornada",
        "centro federal de conciliacion", "reparto de utilidades", "pensiones", "afore", "consar", "ahorro para el retiro"]},
    "civil_familiar": {"nombre": "Civil y familiar", "claves": [
        "codigo civil", "procedimientos civiles y familiares", "familiar", "familia", "matrimonio", "divorcio", "adopcion",
        "sucesion", "alimentos", "arrendamiento", "registro civil", "ninas, ninos y adolescentes"]},
    "mercantil": {"nombre": "Mercantil y corporativo", "claves": [
        "codigo de comercio", "sociedades mercantiles", "titulos y operaciones de credito", "concursos mercantiles",
        "correduria", "corredor publico", "competencia economica", "proteccion al consumidor", "profeco", "propiedad industrial",
        "derechos de autor", "inversion extranjera", "comision nacional bancaria", "instituciones de credito"]},
    "fiscal": {"nombre": "Fiscal y aduanas", "claves": [
        "codigo fiscal", "impuesto", "isr", "iva", "ieps", "miscelanea fiscal", "administracion tributaria", "sat ",
        "hacienda y credito publico", "ley de ingresos", "aduan", "comercio exterior", "derechos", "recargos", "unidad de medida y actualizacion"]},
    "amparo_judicial": {"nombre": "Amparo y Poder Judicial", "claves": [
        "amparo", "poder judicial", "suprema corte", "organo de administracion judicial", "tribunal de disciplina",
        "jurisprudencia", "tribunales colegiados", "juzgados de distrito", "carrera judicial", "eleccion judicial"]},
    "penal": {"nombre": "Penal", "claves": [
        "penal", "procedimientos penales", "fiscalia general", "delito", "extorsion", "prision", "victimas", "ejecucion penal"]},
    "administrativo": {"nombre": "Administrativo y regulatorio", "claves": [
        "procedimiento administrativo", "justicia administrativa", "responsabilidades administrativas", "norma oficial mexicana",
        "nom-", "lineamientos", "reglas de operacion", "adquisiciones", "obra publica", "contrataciones publicas", "telecomunicaciones", "energia"]},
    "notarial_inmobiliario": {"nombre": "Notarial, inmobiliario y antilavado", "claves": [
        "notari", "inmueble", "registro publico", "catastr", "vivienda", "condominio", "avaluo", "procedencia ilicita",
        "lavado", "beneficiario controlador", "actividades vulnerables", "fe publica", "testamento"]},
    "datos_personales": {"nombre": "Datos personales y transparencia", "claves": [
        "datos personales", "transparencia", "acceso a la informacion", "anticorrupcion y buen gobierno"]},
    "plazos": {"nombre": "Días inhábiles y plazos", "claves": [
        "dias inhabiles", "inhabil", "suspension de plazos", "suspension de labores", "periodo vacacional", "calendario oficial",
        "computo de plazos", "suspenden los plazos"]},
}
# Títulos que cambian normas u obligaciones (lo demás: avisos, convocatorias, tipo de cambio, edictos...)
TIPOS_RELEVANTES = ("decreto", "ley ", "codigo", "reglamento", "acuerdo", "resolucion", "lineamientos", "norma oficial",
                    "reglas", "aviso por el que se da a conocer", "declaratoria", "jurisprudencia")
NO_RELEVANTES = ("tipo de cambio", "tasas de interes interbancarias", "valor de la unidad de inversion", "convocatoria",
                 "edicto", "licitacion", "aviso de fallo", "estado de cuenta", "balance", "fe de erratas", "sentencia dictada")

# Periódicos oficiales estatales (ligas tomadas de la Cámara de Diputados, LeyesBiblio/gobiernos.htm)
ESTADOS: dict[str, tuple[str, str]] = {
    "ags": ("Aguascalientes", "http://eservicios2.aguascalientes.gob.mx/periodicooficial/"),
    "bc": ("Baja California", "https://www.bajacalifornia.gob.mx/Gobierno/Periodico_Oficial"),
    "bcs": ("Baja California Sur", "https://finanzas.bcs.gob.mx/boletines-oficiales/"),
    "camp": ("Campeche", "http://periodicooficial.campeche.gob.mx/sipoec/public/"),
    "chis": ("Chiapas", "https://www.sgg.chiapas.gob.mx/periodico/periodico1824"),
    "chih": ("Chihuahua", "http://www.chihuahua.gob.mx/periodicooficial"),
    "cdmx": ("Ciudad de México", "http://data.consejeria.cdmx.gob.mx/index.php/gaceta"),
    "coah": ("Coahuila", "https://periodico.segobcoahuila.gob.mx/"),
    "col": ("Colima", "https://periodicooficial.col.gob.mx/"),
    "dgo": ("Durango", "https://periodicooficial.durango.gob.mx/"),
    "mex": ("Estado de México", "http://legislacion.edomex.gob.mx/periodico"),
    "gto": ("Guanajuato", "http://periodico.guanajuato.gob.mx/"),
    "gro": ("Guerrero", "https://periodicooficial.guerrero.gob.mx/"),
    "hgo": ("Hidalgo", "http://periodico.hidalgo.gob.mx/"),
    "jal": ("Jalisco", "http://periodicooficial.jalisco.gob.mx/"),
    "mich": ("Michoacán", "http://www.periodicooficial.michoacan.gob.mx/"),
    "mor": ("Morelos", "http://periodico.morelos.gob.mx"),
    "nay": ("Nayarit", "http://periodicooficial.nayarit.gob.mx/"),
    "nl": ("Nuevo León", "http://www.nl.gob.mx/aplicaciones/periodicooficialdelestado"),
    "oax": ("Oaxaca", "http://www.periodicooficial.oaxaca.gob.mx/"),
    "pue": ("Puebla", "http://periodicooficial.puebla.gob.mx/"),
    "qro": ("Querétaro", "http://lasombradearteaga.segobqueretaro.gob.mx/"),
    "qroo": ("Quintana Roo", "http://po.segob.qroo.gob.mx/sitiopo/MicroPO.php"),
    "slp": ("San Luis Potosí", "https://periodicooficial.slp.gob.mx/"),
    "sin": ("Sinaloa", "http://strc.transparenciasinaloa.gob.mx/poes/"),
    "son": ("Sonora", "https://boletinoficial.sonora.gob.mx/"),
    "tab": ("Tabasco", "https://tabasco.gob.mx/PeriodicoOficial"),
    "tamps": ("Tamaulipas", "http://po.tamaulipas.gob.mx/"),
    "tlax": ("Tlaxcala", "http://periodico.tlaxcala.gob.mx/"),
    "ver": ("Veracruz", "https://www.veracruz.gob.mx/gaceta-oficial/"),
    "yuc": ("Yucatán", "http://www.yucatan.gob.mx/gobierno/diario_oficial.php"),
    "zac": ("Zacatecas", "http://periodico.zacatecas.gob.mx/"),
}
FUENTES = {"dof": "Diario Oficial de la Federación", **{k: v[0] for k, v in ESTADOS.items()}}
EDICIONES = {"NotasMatutinas": "matutina", "NotasVespertinas": "vespertina", "NotasExtraordinarias": "extraordinaria"}


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def clasificar(titulo: str, organismo: str | None = None) -> tuple[list[str], bool]:
    """Materias (puede ser ninguna) y si es una publicación normativa relevante."""
    texto = f" {_plano(titulo)} {_plano(organismo or '')} "
    materias = [k for k, v in MATERIAS.items() if any(c in texto for c in v["claves"])]
    t = _plano(titulo)
    relevante = any(t.startswith(x) or f" {x}" in f" {t[:60]}" for x in TIPOS_RELEVANTES) and not any(x in t for x in NO_RELEVANTES)
    if "dias inhabiles" in t or "suspension de plazos" in t:
        relevante = True
    return materias, relevante


def url_dof(cod: int | str, f: date) -> str:
    return f"https://www.dof.gob.mx/nota_detalle.php?codigo={cod}&fecha={f:%d/%m/%Y}"


# ------------------------------------------------------------------ DOF

def _leer_dia(cliente: httpx.Client, f: date) -> dict:
    r = cliente.get(f"{ajustes().dof_sidof_url.rstrip('/')}/notas/{f:%d-%m-%Y}", timeout=30)
    r.raise_for_status()
    return r.json()


def guardar_notas_dof(db: Session, f: date, datos: dict) -> int:
    """Guarda las notas de un día (sin duplicar). Devuelve cuántas nuevas."""
    nuevas = 0
    existentes = set(db.scalars(select(m.GcPublicacion.codigo).where(m.GcPublicacion.fuente == "dof",
                                                                      m.GcPublicacion.organizacion_id.is_(None),
                                                                      m.GcPublicacion.fecha == f)))
    for llave, edicion in EDICIONES.items():
        for n in datos.get(llave) or []:
            cod = str(n.get("codNota") or "").strip()
            titulo = (n.get("titulo") or "").strip()
            if not cod or not titulo or cod in existentes:
                continue
            if (n.get("tipoNota") or "").upper() == "AVISO" or (n.get("codOrgaUno") or "").upper() == "AV":
                continue  # avisos judiciales y generales (edictos, convocatorias)
            organismo = " / ".join(x for x in (n.get("nombreCodOrgaUno"), n.get("codOrgaDos")) if x)
            materias, relevante = clasificar(titulo, organismo)
            db.add(m.GcPublicacion(fuente="dof", fecha=f, codigo=cod, edicion=edicion, seccion=n.get("codSeccion"),
                                   titulo=titulo[:4000], organismo=organismo[:300] or None, url=url_dof(cod, f),
                                   materias=materias, relevante=relevante))
            existentes.add(cod)
            nuevas += 1
    return nuevas


def sincronizar_dof(db: Session, hoy: date, dias: int = 4, cliente: httpx.Client | None = None) -> dict:
    """Lee hoy y los días anteriores que falten (o que salieron vacíos/errados). Idempotente."""
    if not ajustes().dof_sincronizar:
        return {"estado": "apagada"}
    propio = cliente is None
    cliente = cliente or httpx.Client(headers={"User-Agent": AGENTE, "Accept": "application/json"})
    res = {"dias": 0, "nuevas": 0, "errores": 0}
    try:
        for i in range(dias):
            f = hoy - timedelta(days=i)
            s = db.scalar(select(m.GcSincronizacion).where(m.GcSincronizacion.fecha == f))
            if s and s.estado == "ok" and f < hoy:
                continue  # días anteriores ya leídos completos; el de hoy se repasa (puede haber vespertina)
            try:
                datos = _leer_dia(cliente, f)
                n = guardar_notas_dof(db, f, datos)
                total = sum(len(datos.get(k) or []) for k in EDICIONES)
                estado = "ok" if total else "vacio"
                res["nuevas"] += n
            except (httpx.HTTPError, ValueError) as e:
                log.warning("DOF %s: no se pudo leer (%s).", f, type(e).__name__)
                estado, total = "error", 0
                res["errores"] += 1
            if s is None:
                s = m.GcSincronizacion(fuente="dof", fecha=f)
                db.add(s)
            s.estado, s.notas, s.revisado_en = estado, total, m.ahora()
            res["dias"] += 1
            db.commit()
    finally:
        if propio:
            cliente.close()
    return res


# ------------------------------------------------------------------ periódicos estatales (cotejo)

def cotejar_estatal(db: Session, organizacion_id: int, estado: str, fecha: date, texto: str, url: str | None) -> list[m.GcPublicacion]:
    """Separa el sumario pegado en renglones con contenido y guarda cada uno clasificado. Sin duplicados."""
    guardadas = []
    for renglon in texto.splitlines():
        t = re.sub(r"\s+", " ", renglon).strip(" .-•·\t")
        if len(t) < 40 or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{4}", t):
            continue  # números de página, encabezados cortos
        cod = hashlib.sha1(f"{estado}|{fecha}|{_plano(t)}".encode()).hexdigest()[:20]
        if db.scalar(select(m.GcPublicacion.id).where(m.GcPublicacion.organizacion_id == organizacion_id,
                                                      m.GcPublicacion.fuente == estado, m.GcPublicacion.codigo == cod)):
            continue
        materias, relevante = clasificar(t)
        p = m.GcPublicacion(organizacion_id=organizacion_id, fuente=estado, fecha=fecha, codigo=cod, titulo=t[:4000],
                            url=url or ESTADOS[estado][1], materias=materias, relevante=relevante)
        db.add(p)
        guardadas.append(p)
    db.flush()
    return guardadas


# ------------------------------------------------------------------ consulta y preferencias

def preferencias(db: Session, organizacion_id: int) -> m.GcPreferencia:
    p = db.scalar(select(m.GcPreferencia).where(m.GcPreferencia.organizacion_id == organizacion_id))
    if p is None:
        p = m.GcPreferencia(organizacion_id=organizacion_id, materias=[], estados=[], correo_diario=False)
        db.add(p)
        db.flush()
    return p


def consultar(db: Session, organizacion_id: int | None, *, materia: str | None = None, fuente: str | None = None,
              desde: date | None = None, hasta: date | None = None, q: str | None = None, solo_relevantes: bool = True,
              limite: int = 200) -> list[m.GcPublicacion]:
    cond = [or_(m.GcPublicacion.organizacion_id.is_(None), m.GcPublicacion.organizacion_id == organizacion_id)
            if organizacion_id else m.GcPublicacion.organizacion_id.is_(None)]
    if fuente:
        cond.append(m.GcPublicacion.fuente == fuente)
    if desde:
        cond.append(m.GcPublicacion.fecha >= desde)
    if hasta:
        cond.append(m.GcPublicacion.fecha <= hasta)
    if solo_relevantes:
        cond.append(m.GcPublicacion.relevante.is_(True))
    if q:
        cond.append(m.GcPublicacion.titulo.ilike(f"%{q.strip()[:100]}%"))
    filas = list(db.scalars(select(m.GcPublicacion).where(*cond)
                            .order_by(m.GcPublicacion.fecha.desc(), m.GcPublicacion.id.desc()).limit(limite * 3 if materia else limite)))
    if materia:
        filas = [p for p in filas if materia in (p.materias or [])][:limite]
    return filas


def a_dict(p: m.GcPublicacion) -> dict:
    return {"id": p.id, "fuente": p.fuente, "fuente_nombre": FUENTES.get(p.fuente, p.fuente), "fecha": p.fecha.isoformat(),
            "edicion": p.edicion, "seccion": p.seccion, "titulo": p.titulo, "organismo": p.organismo, "url": p.url,
            "materias": [{"clave": x, "nombre": MATERIAS[x]["nombre"]} for x in (p.materias or []) if x in MATERIAS],
            "relevante": p.relevante, "propia": p.organizacion_id is not None}


# ------------------------------------------------------------------ resumen diario por correo (opcional, por despacho)

def resumen_diario(db: Session, hoy: date) -> int:
    """Manda a los despachos que lo pidieron las publicaciones relevantes de sus materias desde el último envío."""
    from .. import correo
    from ..plantillas_correo import _base, escape

    enviados = 0
    for pref in db.scalars(select(m.GcPreferencia).where(m.GcPreferencia.correo_diario.is_(True))):
        if pref.ultimo_envio and pref.ultimo_envio >= hoy:
            continue
        desde = (pref.ultimo_envio or hoy - timedelta(days=1)) + timedelta(days=1) if pref.ultimo_envio else hoy - timedelta(days=1)
        pubs = consultar(db, pref.organizacion_id, desde=desde, hasta=hoy, limite=60)
        mats = set(pref.materias or [])
        if mats:
            pubs = [p for p in pubs if mats & set(p.materias or [])]
        pref.ultimo_envio = hoy
        if not pubs:
            continue
        admins = list(db.scalars(select(m.Usuario).where(m.Usuario.organizacion_id == pref.organizacion_id,
                                                         m.Usuario.activo.is_(True), m.Usuario.rol == "administrador")))
        renglones = "".join(
            f"<li style='margin:0 0 10px'><b>{escape(FUENTES.get(p.fuente, p.fuente))} · {p.fecha:%d/%m/%Y}</b><br>"
            f"<a href='{escape(p.url or '')}'>{escape(p.titulo[:300])}</a></li>" for p in pubs[:40])
        html = _base("Novedades legales de sus materias",
                     f"<p>Estas publicaciones oficiales coinciden con las materias que sigue su despacho:</p><ul style='padding-left:18px'>{renglones}</ul>"
                     "<p style='font-size:12px;color:#64748b'>Clasificación automática y orientativa. Consulte siempre el texto oficial.</p>")
        texto = "\n".join(f"- {p.fecha:%d/%m/%Y} {p.titulo[:200]} {p.url or ''}" for p in pubs[:40])
        for a in admins:
            if a.email:
                try:
                    correo.enviar([a.email], f"Novedades legales del {hoy:%d/%m/%Y}", html, texto)
                    enviados += 1
                except Exception:
                    log.warning("No se pudo enviar el resumen de novedades a la organización %s.", pref.organizacion_id)
    db.commit()
    return enviados
