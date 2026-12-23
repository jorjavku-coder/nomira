import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo
from contextlib import asynccontextmanager, suppress

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .config import ajustes
from .db import SessionLocal, engine
from .routers import (acceso, tiempo as tiempo_r, reportes as reportes_r, video_publico, avisos_externos, materias as materias_r, plataforma_materias, plataforma_modulos, contratos as contratos_r, contratos_publico, chat_ventas, pension_publico, plataforma_pension, novedades as novedades_r, inicio, connect, connect_publico, club, club_publico, plataforma_club, crecimiento as crecimiento_r, crecimiento_publico, plataforma_crecimiento, tienda_publico, mcp as mcp_r, academia, asistente, academia_medios, afore, agenda, agenda_estrados, agenda_feed, bolsa, bolsa_publico, clientes, cobro, rh, rh_portal, plataforma_tesis, tesis, escrituracion, escrituracion_publico, liquidaciones, liquidaciones_publico, ventas, afore_publico, auth, catalogos, comercial, comercial_publico, cupones, documentos, evidencia,
                      evidencia_publica, expedientes, ia, leads, leads_publico, legal, organizacion, plataforma, plataforma_academia, plataforma_legal,
                      soporte, solicitudes)
from .services.evidencia.procesamiento import recuperar_interrumpidos as recuperar_evidencia
from .services.academia import nomira as cursos_nomira
from .services.agenda import avisos as agenda_avisos, estrados as agenda_estrados_srv, pjedomex as agenda_pjedomex
from .services.tesis import repositorio as tesis_repo
from .services.clientes import cobro as cobro_srv
from .services.modulos import requiere_modulo
from .services.catalogo import requiere_funcion
from .services import correo
from .services.envios import ejecutar_recordatorios
from .services.plataforma import asegurar_admin_inicial
from .services.semilla import proteger_demo
from .services.procesamiento import recuperar_interrumpidos

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


# Salario mínimo y UMA publicados después de esta versión (variables SALARIOS_MINIMOS_NUEVOS y UMAS_NUEVAS).
from .services.liquidacion import motor as _motor_liquidacion  # noqa: E402

for _error in _motor_liquidacion.agregar_tablas(ajustes().salarios_minimos_nuevos, ajustes().umas_nuevas):
    logging.getLogger("quincena").warning(_error)


@asynccontextmanager
async def ciclo(app: FastAPI):
    try:
        recuperar_interrumpidos()
    except Exception:  # la base puede no estar migrada todavía
        logging.getLogger("quincena").warning("No se pudo revisar documentos interrumpidos.")
    try:
        recuperar_evidencia()
    except Exception:
        logging.getLogger("quincena").warning("No se pudo revisar documentos de evidencia interrumpidos.")
    try:
        with SessionLocal() as db:
            cursos_nomira.asegurar(db)
    except Exception:
        logging.getLogger("quincena").warning("No se pudieron revisar los cursos de la Academia de Nomira.")
    try:
        from .services.crecimiento import base as crecimiento
        with SessionLocal() as db:  # preguntas nuevas de la trivia y premios de fábrica (idempotente)
            crecimiento.sembrar(db)
            db.commit()
    except Exception:
        logging.getLogger("quincena").warning("No se pudieron revisar las preguntas y premios de Nomira.")
    try:
        with SessionLocal() as db:
            asegurar_admin_inicial(db)
            r = proteger_demo(db)
            if r != "sin_cambios":
                logging.getLogger("nomira").warning("Cuentas de demostración: %s.", r)
    except Exception:
        logging.getLogger("quincena").warning("No se pudo revisar el administrador de la plataforma.")
    tarea = asyncio.create_task(_revisar_recordatorios())
    tarea_agenda = asyncio.create_task(_revisar_agenda())
    tarea_tesis = asyncio.create_task(_sincronizar_tesis())
    tarea_connect = asyncio.create_task(_avisos_connect())
    tarea_dof = asyncio.create_task(_novedades_dof())
    yield
    for t in (tarea, tarea_agenda, tarea_tesis, tarea_connect, tarea_dof):
        t.cancel()
        with suppress(asyncio.CancelledError):
            await t


def _una_tanda_tesis() -> None:
    from sqlalchemy import text as sql

    with SessionLocal() as db:
        if not db.scalar(sql("SELECT pg_try_advisory_lock(4815162342)")):  # un solo proceso sincroniza
            return
        try:
            e = tesis_repo.correr(db)
            logging.getLogger("nomira.tesis").info("Tesis: %s, %s descargadas.", e.estado, e.descargadas)
        finally:
            db.execute(sql("SELECT pg_advisory_unlock(4815162342)"))
            db.commit()


async def _sincronizar_tesis(espera_inicial: float = 300, cada: float = 3600) -> None:
    """Cada hora, una tanda de la biblioteca de tesis (Repositorio de datos abiertos de la SCJN)."""
    await asyncio.sleep(espera_inicial)
    while True:
        if ajustes().tesis_sincronizar:
            try:
                await asyncio.to_thread(_una_tanda_tesis)
            except Exception:
                logging.getLogger("nomira.tesis").exception("Falló la sincronización de tesis.")
        await asyncio.sleep(cada)


def _una_vuelta_dof() -> None:
    from .services.novedades import base as novedades
    from .services.suscripciones import hoy

    with SessionLocal() as db:
        r = novedades.sincronizar_dof(db, hoy())
        if r.get("nuevas") or r.get("errores"):
            logging.getLogger("nomira.novedades").info("DOF: %s", r)
        ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
        if 7 <= ahora_mx.hour < 10:  # resumen por correo en la mañana, a quien lo pidió
            novedades.resumen_diario(db, hoy())


async def _novedades_dof(espera_inicial: float = 180, cada: float = 3 * 3600) -> None:
    """Cada 3 horas: sumario del DOF de hoy y de los días que falten (incluye la edición vespertina)."""
    await asyncio.sleep(espera_inicial)
    while True:
        try:
            await asyncio.to_thread(_una_vuelta_dof)
        except Exception:
            logging.getLogger("nomira.novedades").exception("Falló la lectura del DOF.")
        await asyncio.sleep(cada)


def _una_vuelta_connect() -> None:
    from .services.connect import avisos as connect_avisos

    with SessionLocal() as db:
        r = connect_avisos.ciclo(db)
        if any(r.values()):
            logging.getLogger("nomira.connect").info("Avisos Connect: %s", r)


async def _avisos_connect(espera_inicial: float = 60, cada: float = 120) -> None:
    """Cada 2 minutos: genera actualizaciones preventivas y recordatorios, y envía los avisos pendientes
    (en horario de 8 a 20 h). Llaves únicas y un candado de la base evitan duplicados."""
    await asyncio.sleep(espera_inicial)
    while True:
        try:
            await asyncio.to_thread(_una_vuelta_connect)
        except Exception:
            logging.getLogger("nomira.connect").exception("Falló la vuelta de avisos de Connect.")
        await asyncio.sleep(cada)


def _una_revision() -> None:
    with SessionLocal() as db:
        for r in ejecutar_recordatorios(db):
            logging.getLogger("nomira.correos").info("Recordatorio %s: %s (%s)", r["estado"], r["cliente"], r["detalle"])


async def _revisar_recordatorios(espera_inicial: float = 120, cada: float = 3600) -> None:
    """Cada hora revisa qué recordatorios de vencimiento faltan por enviar. Es seguro aunque haya
    varios procesos: cada aviso tiene una llave única en la base. Si el servicio estuvo dormido,
    los avisos atrasados salen en la siguiente revisión."""
    await asyncio.sleep(espera_inicial)
    while True:
        if correo.configurado() and ajustes().recordatorio_dias > 0:
            try:
                await asyncio.to_thread(_una_revision)
            except Exception:
                logging.getLogger("nomira.correos").exception("Falló la revisión de recordatorios.")
        await asyncio.sleep(cada)


def _una_revision_agenda() -> None:
    with SessionLocal() as db:
        r = agenda_avisos.ejecutar(db)
        if any(r.values()):
            logging.getLogger("nomira.agenda").info("Agenda: %s avisos, %s correos, %s resúmenes", r["avisos"], r["correos"], r["resumenes"])
    with SessionLocal() as db:  # calendario de cumplimiento: avisos en el celular (a partir de las 8)
        from .services.rh import cumplimiento as cumplimiento_srv
        from .services.agenda import base as agenda_base
        ahora_mx = agenda_base.ahora_local()
        if ahora_mx.hour >= 8:
            n = cumplimiento_srv.avisos(db, ahora_mx.date())
            if n:
                logging.getLogger("nomira.cumplimiento").info("Cumplimiento: %s avisos", n)
    with SessionLocal() as db:  # ligas de pago de los despachos: confirma las pagadas en Stripe
        n = cobro_srv.sincronizar_pendientes(db)
        if n:
            logging.getLogger("nomira.cobro").info("Ligas de pago actualizadas: %s", n)
    with SessionLocal() as db:  # calendario oficial del PJEdomex (datos abiertos): una vez al día
        r = agenda_pjedomex.sincronizar_si_toca(db)
        if r.get("calendarios"):
            logging.getLogger("nomira.pjedomex").info("Calendario PJEdomex: %s calendarios, %s días nuevos, %s quitados", r["calendarios"], r["nuevos"], r["quitados"])
    with SessionLocal() as db:  # Mi pensión: borra talones vencidos y revisiones nunca pagadas
        from .services.pension import base as pension_srv
        r = pension_srv.limpiar(db)
        db.commit()
        if any(r.values()):
            logging.getLogger("nomira.pension").info("Mi pensión: %s revisiones sin archivos, %s borradores eliminados", r["archivos"], r["borradores"])
    with SessionLocal() as db:  # estrados digitales: solo si la consulta automática está configurada
        r = agenda_estrados_srv.ejecutar(db)
        if r["revisadas"]:
            logging.getLogger("nomira.estrados").info("Estrados: %s revisados, %s publicaciones nuevas, %s correos", r["revisadas"], r["nuevas"], r["correos"])


async def _revisar_agenda(espera_inicial: float = 90, cada: float = 900) -> None:
    """Cada 15 minutos genera los avisos escalonados de plazos y audiencias, y el resumen diario.
    Cada aviso tiene llave única: repetir la revisión no duplica nada."""
    await asyncio.sleep(espera_inicial)
    while True:
        try:
            await asyncio.to_thread(_una_revision_agenda)
        except Exception:
            logging.getLogger("nomira.agenda").exception("Falló la revisión de la agenda.")
        await asyncio.sleep(cada)


app = FastAPI(title="Nomira", version="0.1.0", lifespan=ciclo)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in ajustes().cors_origenes.split(",") if o.strip()],
                   allow_methods=["*"], allow_headers=["Authorization", "Content-Type", "X-Enlace", "X-Sesion"])
for r in (auth.router, acceso.router, organizacion.router, solicitudes.router, plataforma.router, soporte.router):
    app.include_router(r)
# Cada módulo protege sus rutas en el backend: si no está activo para la organización, responde 403.
for r in (catalogos.router, documentos.router, expedientes.router, ia.router):
    app.include_router(r, dependencies=[Depends(requiere_modulo("nomina"))])
app.include_router(evidencia.router, dependencies=[Depends(requiere_modulo("evidencia"))])
# Carga pública de documentos del cliente: sin sesión; valida el enlace, la organización y el módulo.
app.include_router(evidencia_publica.router)
app.include_router(afore.router, dependencies=[Depends(requiere_modulo("afore"))])
# Portal del cliente y webhook de WhatsApp: sin sesión de usuario (validan su enlace o la firma de Meta).
app.include_router(afore_publico.router)
app.include_router(leads.router, dependencies=[Depends(requiere_modulo("leads"))])
# Formulario de contacto, entrada de otros sistemas y anuncios de Meta: validan su enlace, clave o firma.
app.include_router(leads_publico.router)
app.include_router(academia.router, dependencies=[Depends(requiere_modulo("academia"))])
app.include_router(bolsa.router, dependencies=[Depends(requiere_funcion("bolsa"))])  # Bolsa de trabajo (gratis); las pruebas exigen el módulo «psicometria»
app.include_router(bolsa_publico.router)
app.include_router(tesis.router, dependencies=[Depends(requiere_funcion("tesis"))])  # Biblioteca de tesis del SJF (todos los despachos)
app.include_router(plataforma_tesis.router)
app.include_router(materias_r.router)  # materias jurídicas del despacho (no se cobran: ordenan)
app.include_router(materias_r.publico)
app.include_router(plataforma_materias.router)
app.include_router(plataforma_modulos.router)
from .routers import push as push_r  # noqa: E402
app.include_router(push_r.router)  # notificaciones en el celular  # Administrador de módulos (catálogo central y acceso por despacho)
app.include_router(video_publico.router)  # video de bienvenida (público)
app.include_router(rh.router, dependencies=[Depends(requiere_modulo("rh"))])  # Recursos humanos (módulo de pago)
from .routers import cumplimiento as cumplimiento_r  # noqa: E402
app.include_router(cumplimiento_r.router, dependencies=[Depends(requiere_modulo("rh"))])  # Calendario de cumplimiento
from .routers import asistencias as asistencias_r  # noqa: E402
app.include_router(asistencias_r.router, dependencies=[Depends(requiere_modulo("rh"))])  # Registro de asistencias
app.include_router(inicio.router)  # Inicio: resumen de lo de hoy (solo módulos activos)
app.include_router(rh_portal.router)  # portal del empleado: enlace + NIP
app.include_router(cobro.router)  # Cobro en línea y CFDI con las cuentas del propio despacho
app.include_router(clientes.router)  # Clientes del despacho: incluido en todos los planes
app.include_router(tiempo_r.router, dependencies=[Depends(requiere_funcion("tiempo"))])  # Registro de horas: incluido en todos los planes
app.include_router(reportes_r.router, dependencies=[Depends(requiere_funcion("reportes"))])  # Reportes del despacho (administrador): incluido en todos los planes
app.include_router(escrituracion.router, dependencies=[Depends(requiere_modulo("escrituracion"))])
app.include_router(escrituracion_publico.router)  # seguimiento por enlace (X-Enlace)
app.include_router(contratos_r.router, dependencies=[Depends(requiere_modulo("contratos"))])  # Contratos con firma electrónica
app.include_router(contratos_publico.router)  # firma por enlace (X-Enlace) + código
app.include_router(connect.router, dependencies=[Depends(requiere_modulo("connect"))])  # Portal del cliente (panel)
app.include_router(connect_publico.router)
app.include_router(club.router, dependencies=[Depends(requiere_funcion("club"))])  # Club Nomira: beneficios para los usuarios de los despachos (sin módulo: todos)
app.include_router(club_publico.router)  # verificar credencial, logos de aliados y «Quiero ser aliado»
app.include_router(crecimiento_r.router, dependencies=[Depends(requiere_funcion("premios"))])  # Premios y referidos: trivia, ruleta, tienda, invitaciones y red de casos
app.include_router(crecimiento_publico.router)
app.include_router(tienda_publico.router)
app.include_router(mcp_r.router)  # conector de Nomira para Claude (MCP, solo consultas públicas)  # precios públicos y carrito → cotización formal  # invitaciones y «quiero que un abogado revise mi caso»
app.include_router(plataforma_crecimiento.router)
app.include_router(plataforma_club.router)  # panel de Nomira: aliados, beneficios y métricas  # portal del cliente de Portal del cliente (X-Enlace + código)
app.include_router(liquidaciones.router, dependencies=[Depends(requiere_modulo("nomina"))])
app.include_router(asistente.router, dependencies=[Depends(requiere_funcion("asistente"))])  # Asistente IA: incluido en todos los planes, con usos al mes
app.include_router(liquidaciones_publico.router)  # calculadora gratuita del sitio (sin sesión, con límite por IP)
app.include_router(agenda.router, dependencies=[Depends(requiere_modulo("agenda"))])
app.include_router(agenda_estrados.router, dependencies=[Depends(requiere_modulo("agenda"))])
app.include_router(avisos_externos.router, dependencies=[Depends(requiere_modulo("agenda"))])
app.include_router(avisos_externos.publico)  # correo entrante (secreto) y extensión (llave personal)
app.include_router(agenda_feed.router)  # calendario privado por persona (lo valida su enlace)
app.include_router(academia_medios.router)  # URL firmadas (video/SCORM) y verificación pública de diplomas
# Centro Legal: documentos publicados (públicos), solicitudes ARCO y aceptación; y su administración en el panel
app.include_router(legal.router)
app.include_router(plataforma_legal.router)
app.include_router(comercial.router)  # superadministrador; cotizaciones: todo el equipo (dependencia en el propio router)
app.include_router(cupones.router)  # cupones: ver todo el equipo; gestionar superadministrador y ejecutivo comercial
app.include_router(ventas.router)  # CRM de Nomira: todo el equipo del panel
app.include_router(plataforma_academia.router)  # solo superadministrador (dependencia en el propio router)
app.include_router(comercial_publico.router)
app.include_router(chat_ventas.router)  # chat de ayuda del sitio público (sin sesión)
app.include_router(novedades_r.router, dependencies=[Depends(requiere_funcion("novedades"))])  # Novedades legales (DOF y periódicos estatales): incluido en todos los planes
app.include_router(novedades_r.publico)
app.include_router(pension_publico.router)  # Mi pensión ISSEMYM: clientes finales (pensionados), no despachos
app.include_router(plataforma_pension.router)


@app.get("/api/salud")
def salud():
    """Lo usa la plataforma para saber si reiniciar el servicio: comprueba también la base."""
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
    except Exception:
        logging.getLogger("quincena").warning("Salud: la base de datos no responde.")
        return JSONResponse({"ok": False, "base_de_datos": False}, status_code=503)
    return {"ok": True}
