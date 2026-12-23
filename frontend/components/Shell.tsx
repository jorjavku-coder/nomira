"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Fragment, useEffect, useState } from "react";
import { AceptacionLegal, EnlacesLegales } from "@/components/legal";
import Logo from "@/components/Logo";
import { Avatar } from "@/components/ui";
import { BotonInstalar } from "@/components/AppInstalable";
import { Sesion, alCambiarSesion, api, guardarSesion, leerSesion } from "@/lib/api";
import { SECCIONES } from "@/lib/modulos";
import { CONTRATAR, FUNDADOR } from "@/lib/cta";
import VideoBienvenida from "@/components/VideoBienvenida";
import PrecioDesde from "@/components/PrecioDesde";

const ROLES: Record<string, string> = { administrador: "Administrador", analista: "Analista", consulta: "Consulta" };

const ICONOS: Record<string, React.ReactNode> = {
  novedades: <><path d="M5 4h11l3 3v13H5zM16 4v3h3M8 10h8M8 13h8M8 16h5" /></>,
  tesis: <><path d="M12 4v16M5 8h14M7 8l-3 6a3 3 0 0 0 6 0L7 8Zm10 0-3 6a3 3 0 0 0 6 0l-3-6ZM8 20h8" /></>,
  rh: <><circle cx="9" cy="8" r="3" /><path d="M3.5 19a5.5 5.5 0 0 1 11 0M16 11h5M18.5 8.5v5" /></>,
  inicio: <><path d="M4 11.5 12 5l8 6.5V19a1 1 0 0 1-1 1h-4.5v-5h-5v5H5a1 1 0 0 1-1-1v-7.5Z" /></>,
  bolsa: <><rect x="3.5" y="7" width="17" height="12.5" rx="2" /><path d="M9 7V5.5A1.5 1.5 0 0 1 10.5 4h3A1.5 1.5 0 0 1 15 5.5V7M3.5 12.5h17" /></>,
  clientes: <><circle cx="9" cy="8" r="3.2" /><path d="M3.5 19a5.5 5.5 0 0 1 11 0M15.5 5.3a3 3 0 0 1 0 5.4M17 14a5 5 0 0 1 3.5 5" /></>,
  expedientes: <path d="M4 6a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z" />,
  catalogos: <><path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z" /><path d="M9 9h6M9 13h6" /></>,
  empresa: <><path d="M4 20V7l8-3v16M12 9l8 2v9M3 20h18M8 9v.01M8 13v.01M8 17v.01M16 14v.01M16 17v.01" /></>,
  ayuda: <><circle cx="12" cy="12" r="9" /><path d="M9.6 9.3a2.5 2.5 0 0 1 4.8.9c0 1.7-2.4 2.2-2.4 3.6M12 17h.01" /></>,
  club: <><rect x="3" y="8" width="18" height="13" rx="2" /><path d="M12 8v13M3 12h18M7.5 8a2.5 2.5 0 1 1 4.5-1.5V8M16.5 8A2.5 2.5 0 1 0 12 6.5V8" /></>,
  soporte: <><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" /><path d="M8.5 10.5h7M8.5 13.5h4.5" /></>,
  usuarios: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.5a6.5 6.5 0 0 1 3.5 5.5" /></>,
  evidencia: <><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" /><path d="M14 3v5h5M9 13l2 2 4-4" /></>,
  perfil: <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>,
  afore: <><path d="M12 3l8 4v2H4V7z" /><path d="M6 10v7M10 10v7M14 10v7M18 10v7M3 20h18" /></>,
  leads: <><path d="M3 5h18l-7 8v5l-4 2v-7z" /></>,
  academia: <><path d="M2 9l10-5 10 5-10 5z" /><path d="M6 11v5c3 2 9 2 12 0v-5M22 9v6" /></>,
  asistente: <><path d="M12 3l1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8z" /><path d="M18.5 14.5l.8 1.9 1.9.8-1.9.8-.8 1.9-.8-1.9-1.9-.8 1.9-.8zM5 16l.6 1.4L7 18l-1.4.6L5 20l-.6-1.4L3 18l1.4-.6z" /></>,
  liquidaciones: <><rect x="5" y="3" width="14" height="18" rx="2" /><path d="M8 7h8M8 11h.01M12 11h.01M16 11h.01M8 15h.01M12 15h.01M16 15v3M8 18h4" /></>,
  premios: <><path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z" /><path d="M7 6H4.5a2.5 2.5 0 0 0 2.6 3.5M17 6h2.5a2.5 2.5 0 0 1-2.6 3.5" /></>,
  connect: <><path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v7a2.5 2.5 0 0 1-2.5 2.5H11l-4 3.5V16h-.5A2.5 2.5 0 0 1 4 13.5z" /><path d="M8 9.5h2.2l1.3 1.6 2-3.1 1.3 1.5H16" /></>,
  materias: <><path d="M12 3v18M5 21h14" /><path d="M5 7h14" /><path d="M5 7l-3 7a3 3 0 0 0 6 0z" /><path d="M19 7l-3 7a3 3 0 0 0 6 0z" /></>,
  contratos: <><path d="M7 3h8l4 4v8" /><path d="M15 3v4h4M9 9h6M9 13h4" /><path d="M4 20c2-3 3-3 4-1s2 2 3 0 2-2 3 0" /><path d="M7 3v9" /></>,
  escrituracion: <><path d="M6 3h9l4 4v14H6z" /><path d="M15 3v4h4M9 12h7M9 16h4" /><circle cx="17" cy="18" r="2.2" /></>,
  agenda: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4M8 14h3M8 17h6" /></>,
  tiempo: <><circle cx="12" cy="13" r="8" /><path d="M12 9v4l2.5 2.5M9.5 2.5h5" /></>,
  reportes: <><path d="M4 20V4M4 20h16" /><path d="M8 16v-4M12 16V8M16 16v-6" /></>,
};
/** Color propio de cada módulo en la barra lateral: [cuadro normal, cuadro de la opción abierta]. Los de «Mi despacho» y «Más» van neutros. */
const COLORES: Record<string, [string, string]> = {
  inicio: ["bg-white/15 text-white", "bg-marino-700 text-white"],
  agenda: ["bg-amber-400/20 text-amber-300", "bg-amber-400 text-marino-900"],
  clientes: ["bg-sky-400/20 text-sky-300", "bg-sky-400 text-marino-900"],
  asistente: ["bg-violet-400/20 text-violet-300", "bg-violet-400 text-marino-900"],
  novedades: ["bg-slate-300/15 text-slate-200", "bg-slate-500 text-white"],
  connect: ["bg-teal-400/20 text-teal-300", "bg-teal-400 text-marino-900"],
  evidencia: ["bg-rose-400/20 text-rose-300", "bg-rose-400 text-marino-900"],
  liquidaciones: ["bg-emerald-400/20 text-emerald-300", "bg-emerald-400 text-marino-900"],
  expedientes: ["bg-lime-400/20 text-lime-300", "bg-lime-400 text-marino-900"],
  contratos: ["bg-indigo-400/25 text-indigo-200", "bg-indigo-400 text-marino-900"],
  materias: ["bg-teal-300/15 text-teal-200", "bg-teal-300 text-marino-900"],
  escrituracion: ["bg-orange-400/20 text-orange-300", "bg-orange-400 text-marino-900"],
  afore: ["bg-cyan-400/20 text-cyan-300", "bg-cyan-400 text-marino-900"],
  leads: ["bg-pink-400/20 text-pink-300", "bg-pink-400 text-marino-900"],
  rh: ["bg-yellow-400/20 text-yellow-300", "bg-yellow-400 text-marino-900"],
  tiempo: ["bg-orange-300/20 text-orange-200", "bg-orange-300 text-marino-900"],
};
const NEUTRO: [string, string] = ["bg-white/[0.07] text-white/70", "bg-marino-700 text-white"];

// Módulo al que pertenece cada enlace del menú (para agruparlos por la especialidad principal del despacho).
const MODULO_DE_RUTA: Record<string, string> = { "/afore": "afore", "/agenda": "agenda", "/evidencia": "evidencia", "/connect": "connect",
  "/contratos": "contratos", "/escrituracion": "escrituracion", "/liquidaciones": "nomina", "/app": "nomina", "/catalogos": "nomina",
  "/leads": "leads", "/rh": "rh", "/academia": "academia" };

const RUTA_FUNCION: Record<string, string> = { asistente: "/asistente", tesis: "/tesis", novedades: "/novedades", tiempo: "/tiempo",
  reportes: "/reportes", bolsa: "/bolsa", club: "/club", premios: "/premios" };

export function Icono({ nombre }: { nombre: string }) {
  return <svg viewBox="0 0 24 24" className="h-[18px] w-[18px] shrink-0" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{ICONOS[nombre]}</svg>;
}

export function useSesion(): Sesion | null {
  const [s, setS] = useState<Sesion | null>(null);
  useEffect(() => {
    setS(leerSesion());
    return alCambiarSesion(() => setS(leerSesion()));
  }, []);
  return s;
}

export default function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const ruta = usePathname();
  const [sesion, setSesion] = useState<Sesion | null>(null);
  useEffect(() => {
    const s = leerSesion();
    if (!s) router.replace("/login");
    else setSesion(s);
    return alCambiarSesion(() => setSesion(leerSesion()));
  }, [router]);
  const [marca, setMarca] = useState<{ nombre: string; logo: string | null } | null>(null);
  const [modulos, setModulos] = useState<string[] | null>(null);
  const [apagadas, setApagadas] = useState<string[] | null>(null);
  const [tipoOrg, setTipoOrg] = useState<string | null>(null);  // despacho | empresa (Nomira Empresas)
  useEffect(() => {
    if (!sesion) return;
    let url = "";
    const cargar = () => api.get("/organizacion").then(async (o) => {
      let logo: string | null = null;
      if (o.tiene_logo) {
        try { url = URL.createObjectURL((await api.blob("/organizacion/logo")).blob); logo = url; } catch {}
      }
      setMarca({ nombre: o.nombre, logo });
      if (o.tipo) {
        setTipoOrg(o.tipo);
        const s0 = leerSesion();
        if (s0 && s0.tipo !== o.tipo) guardarSesion({ ...s0, tipo: o.tipo });
      }
      if (Array.isArray(o.funciones_apagadas)) setApagadas(o.funciones_apagadas);
      if (o.modulos) {
        const act = Object.values(o.modulos as Record<string, any>).filter((x) => x.activo).map((x) => x.clave);
        setModulos(act);
        // Se recuerda en la sesión para que la siguiente pantalla ya sepa qué módulos están activos.
        const s = leerSesion();
        if (s && JSON.stringify(s.modulos) !== JSON.stringify(act)) guardarSesion({ ...s, modulos: act });
      }
    }).catch(() => {});
    cargar();
    window.addEventListener("nomira:marca", cargar);
    window.addEventListener("nomira:modulos", cargar);
    return () => { window.removeEventListener("nomira:marca", cargar); window.removeEventListener("nomira:modulos", cargar); if (url) URL.revokeObjectURL(url); };
  }, [sesion]);
  useEffect(() => {  // la cuenta de empresa no usa el inicio de despacho: su inicio es Personal (RH)
    if ((tipoOrg ?? sesion?.tipo) === "empresa" && ruta === "/inicio") router.replace("/rh");
  }, [tipoOrg, sesion, ruta, router]);
  // Módulos activos: los del inicio de sesión mientras llega la respuesta actualizada del servidor.
  const activos = modulos ?? sesion?.modulos ?? ["nomina"];
  // Funciones incluidas que Nomira apagó (Administrador de módulos): no se muestran en el menú.
  const rutasApagadas = (apagadas ?? (sesion as any)?.funciones_apagadas ?? []).map((k: string) => RUTA_FUNCION[k]).filter(Boolean);
  const deNomina = ruta === "/app" || ruta.startsWith("/expedientes") || ruta.startsWith("/catalogos") || ruta.startsWith("/liquidaciones");
  const deEvidencia = ruta.startsWith("/evidencia");
  const deAfore = ruta.startsWith("/afore");
  const deLeads = ruta.startsWith("/leads");
  const deAcademia = ruta.startsWith("/academia");
  const deAgenda = ruta.startsWith("/agenda");
  const deEscrituracion = ruta.startsWith("/escrituracion");
  const deAsistente = ruta.startsWith("/asistente");
  const deConnect = ruta.startsWith("/connect");
  const deContratos = ruta.startsWith("/contratos");
  useEffect(() => {
    if (modulos && ruta === "/app" && !modulos.includes("nomina")) {
      if (modulos.includes("evidencia")) router.replace("/evidencia");
      else if (modulos.includes("afore")) router.replace("/afore");
      else if (modulos.includes("leads")) router.replace("/leads");
      else if (modulos.includes("agenda")) router.replace("/agenda");
      else if (modulos.includes("escrituracion")) router.replace("/escrituracion");
      else if (modulos.includes("academia")) router.replace("/academia");
      else if (modulos.includes("connect")) router.replace("/connect");
    }
  }, [modulos, ruta, router]);
  const [prueba, setPrueba] = useState<any>(null);
  useEffect(() => {
    if (!sesion) return;
    const cargar = () => api.get("/auth/prueba").then((r) => setPrueba(r.prueba)).catch(() => {});
    // Un 402 de cualquier llamada: se pinta el bloqueo de inmediato y se pide el estado real (sin plan, prueba o plan vencido).
    const terminada = () => { setPrueba((p: any) => ({ ...(p || {}), bloqueada: true })); cargar(); };
    cargar();
    window.addEventListener("nomira:prueba-terminada", terminada);
    return () => window.removeEventListener("nomira:prueba-terminada", terminada);
  }, [sesion]);
  const [sinLeer, setSinLeer] = useState(0);
  const [masAbierto, setMasAbierto] = useState(false);
  const [agendaN, setAgendaN] = useState(0);
  // Materias que practica el despacho (reestructura por materias): ordenan el menú; no abren ni cierran nada.
  const [misMaterias, setMisMaterias] = useState<{ clave: string; nombre: string }[]>([]);
  const [especialidad, setEspecialidad] = useState<{ clave: string; nombre: string; modulos: string[] } | null>(null);
  useEffect(() => {
    if (!sesion) return;
    const cargar = () => api.get("/materias").then((r) => {
      const nombres: Record<string, string> = Object.fromEntries(r.catalogo.map((c: any) => [c.clave, c.nombre]));
      setMisMaterias(r.elegidas.map((k: string) => ({ clave: k, nombre: nombres[k] || k })));
      const p = r.principal ? r.catalogo.find((c: any) => c.clave === r.principal) : null;
      setEspecialidad(p ? { clave: p.clave, nombre: p.nombre, modulos: p.modulos || [] } : null);
    }).catch(() => {});
    cargar();
    window.addEventListener("nomira:materias", cargar);
    return () => window.removeEventListener("nomira:materias", cargar);
  }, [sesion?.usuario.id]);
  const [rhN, setRhN] = useState(0);  // solicitudes de empleados por autorizar
  const conRh = (modulos ?? sesion?.modulos ?? []).includes("rh");
  useEffect(() => {
    if (!sesion || !conRh || sesion.usuario.rol === "consulta") return;
    const cargar = () => api.get("/rh/resumen").then((r) => setRhN(r.solicitudes)).catch(() => {});
    cargar();
    const t = setInterval(cargar, 300000);
    return () => clearInterval(t);
  }, [sesion, conRh]);
  const [connectN, setConnectN] = useState(0);  // mensajes de clientes sin atender
  const conConnect = (modulos ?? sesion?.modulos ?? []).includes("connect");
  useEffect(() => {
    if (!sesion || !conConnect) return;
    const cargar = () => api.get("/connect/contador").then((r) => setConnectN(r.mensajes)).catch(() => {});
    cargar();
    const t = setInterval(cargar, 120000);
    return () => clearInterval(t);
  }, [sesion, conConnect]);
  const conAgenda = (modulos ?? sesion?.modulos ?? []).includes("agenda");
  useEffect(() => {
    if (!sesion || !conAgenda) return;
    const cargar = () => api.get("/agenda/contador").then((r) => setAgendaN(r.total)).catch(() => {});
    cargar();
    const t = setInterval(cargar, 300000);
    window.addEventListener("nomira:agenda", cargar);
    return () => { clearInterval(t); window.removeEventListener("nomira:agenda", cargar); };
  }, [sesion, conAgenda]);
  useEffect(() => {
    if (!sesion) return;
    const cargar = () => api.get("/soporte/sin-leer").then((r) => setSinLeer(r.total)).catch(() => {});
    cargar();
    const t = setInterval(cargar, 120000);
    window.addEventListener("nomira:soporte", cargar);
    return () => { clearInterval(t); window.removeEventListener("nomira:soporte", cargar); };
  }, [sesion]);
  // En el celular la barra es horizontal: que la sección abierta quede a la vista.
  useEffect(() => { document.querySelector('nav[aria-label="Principal"] [aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "center" }); }, [ruta, modulos]);
  if (!sesion) return <div className="p-10 text-sm text-slate-500">Cargando…</div>;
  const bloqueoPrueba = prueba?.bloqueada && !ruta.startsWith("/soporte");
  const esEmpresa = (tipoOrg ?? sesion?.tipo) === "empresa";
  const inicio = esEmpresa ? "/rh" : "/inicio";
  const bloqueado = (deNomina && !activos.includes("nomina")) || (deEvidencia && !activos.includes("evidencia")) || (deAfore && !activos.includes("afore"))
    || (deLeads && !activos.includes("leads")) || (deAcademia && !activos.includes("academia")) || (deAgenda && !activos.includes("agenda"))
    || (deEscrituracion && !activos.includes("escrituracion")) || (deConnect && !activos.includes("connect"))
    || (deContratos && !activos.includes("contratos"));
  // Agrupado por cómo trabaja un despacho (mismos nombres que Inicio: lib/modulos.ts)
  // Cuenta de empresa: su propio menú (personal, asistencias, cumplimiento…), sin materias, prospectos ni registro de horas.
  const deRhBase = ruta.startsWith("/rh") && !ruta.startsWith("/rh/asistencias") && !ruta.startsWith("/rh/cumplimiento");
  const menuEmpresa = [
    ...(conRh ? [
      { grupo: "Mi empresa", href: "/rh", texto: "Personal", icono: "rh", activo: deRhBase, n: rhN },
      { grupo: "Mi empresa", href: "/rh/asistencias", texto: "Asistencias", icono: "tiempo", activo: ruta.startsWith("/rh/asistencias") },
      { grupo: "Mi empresa", href: "/rh/cumplimiento", texto: "Calendario de cumplimiento", icono: "evidencia", activo: ruta.startsWith("/rh/cumplimiento") }] : []),
    ...(activos.includes("contratos") ? [
      { grupo: "Mi empresa", href: "/contratos", texto: "Contratos y firma", icono: "contratos", activo: deContratos }] : []),
    ...(activos.includes("nomina") ? [
      { grupo: "Mi empresa", href: "/liquidaciones", texto: "Finiquitos y liquidaciones", icono: "liquidaciones", activo: ruta.startsWith("/liquidaciones") }] : []),
    ...(activos.includes("agenda") ? [
      { grupo: "Mi empresa", href: "/agenda", texto: "Juicios y plazos", icono: "agenda", activo: deAgenda, n: agendaN }] : []),
    { grupo: "Día a día", href: "/asistente", texto: "Asistente IA", icono: "asistente", activo: deAsistente },
    { grupo: "Día a día", href: "/novedades", texto: "Novedades legales (DOF)", icono: "novedades", activo: ruta.startsWith("/novedades") },
    { grupo: "Día a día", href: "/soporte", texto: "Soporte", icono: "soporte", activo: ruta.startsWith("/soporte"), n: sinLeer },
    { grupo: "Más", href: "/tesis", texto: "Tesis y jurisprudencia", icono: "tesis", activo: ruta.startsWith("/tesis") },
    ...(sesion.usuario.rol === "administrador" ? [
      { grupo: "Más", href: "/usuarios", texto: "Usuarios", icono: "usuarios", activo: ruta.startsWith("/usuarios") },
      { grupo: "Más", href: "/organizacion", texto: "Datos y módulos", icono: "empresa", activo: ruta.startsWith("/organizacion") }] : []),
    { grupo: "Más", href: "/ayuda", texto: "Ayuda y manuales", icono: "ayuda", activo: ruta.startsWith("/ayuda") },
    { grupo: "Más", href: "/perfil", texto: "Mi perfil", icono: "perfil", activo: ruta.startsWith("/perfil") },
  ];
  const todosDespacho = [
    { grupo: "", href: "/inicio", texto: "Inicio", icono: "inicio", activo: ruta.startsWith("/inicio") },
    ...misMaterias.slice(0, 8).map((x) => ({ grupo: "Mis materias", href: `/mis-materias/${x.clave}`, texto: x.nombre, icono: "materias",
      activo: ruta === `/mis-materias/${x.clave}` })),
    { grupo: "Mis materias", href: "/mis-materias", texto: misMaterias.length ? "Todas mis materias" : "Elegir mis materias", icono: "materias",
      activo: ruta === "/mis-materias", sub: !!misMaterias.length },
    ...(activos.includes("agenda") ? [
      { grupo: "Día a día", href: "/agenda", texto: "Asuntos y plazos", icono: "agenda", activo: deAgenda, n: agendaN }] : []),
    { grupo: "Día a día", href: "/clientes", texto: "Clientes y cobranza", icono: "clientes", activo: ruta.startsWith("/clientes") },
    { grupo: "Día a día", href: "/tiempo", texto: "Registro de horas", icono: "tiempo", activo: ruta.startsWith("/tiempo") },
    { grupo: "Día a día", href: "/asistente", texto: "Asistente IA", icono: "asistente", activo: deAsistente },
    { grupo: "Día a día", href: "/novedades", texto: "Novedades legales (DOF)", icono: "novedades", activo: ruta.startsWith("/novedades") },
    ...(activos.includes("connect") ? [
      { grupo: "Día a día", href: "/connect", texto: "Portal del cliente", icono: "connect", activo: deConnect, n: connectN }] : []),
    ...(activos.includes("evidencia") ? [
      { grupo: "Casos y trámites", href: "/evidencia", texto: "Pruebas del juicio", icono: "evidencia", activo: deEvidencia }] : []),
    ...(activos.includes("nomina") ? [
      { grupo: "Casos y trámites", href: "/liquidaciones", texto: "Finiquitos y liquidaciones", icono: "liquidaciones", activo: ruta.startsWith("/liquidaciones") },
      { grupo: "Casos y trámites", href: "/app", texto: "Recibos de nómina", icono: "expedientes", activo: ruta === "/app" || ruta.startsWith("/expedientes") },
      { grupo: "Casos y trámites", href: "/catalogos", texto: "Catálogos de claves", icono: "catalogos", activo: ruta.startsWith("/catalogos"), sub: true }] : []),
    ...(activos.includes("contratos") ? [
      { grupo: "Casos y trámites", href: "/contratos", texto: "Contratos y firma", icono: "contratos", activo: deContratos }] : []),
    ...(activos.includes("escrituracion") ? [
      { grupo: "Casos y trámites", href: "/escrituracion", texto: "Escrituración", icono: "escrituracion", activo: deEscrituracion }] : []),
    ...(activos.includes("afore") ? [
      { grupo: "Casos y trámites", href: "/afore", texto: "AFORE y pensiones", icono: "afore", activo: deAfore }] : []),
    ...(activos.includes("leads") ? [
      { grupo: "Crecer el despacho", href: "/leads", texto: "Prospectos y consultas", icono: "leads", activo: deLeads }] : []),
    ...(activos.includes("rh") ? [
      { grupo: "Crecer el despacho", href: "/rh", texto: "Recursos humanos", icono: "rh", activo: ruta.startsWith("/rh"), n: rhN }] : []),
    ...(sesion.usuario.rol === "administrador" ? [
      { grupo: "Mi despacho", href: "/reportes", texto: "Reportes del despacho", icono: "reportes", activo: ruta.startsWith("/reportes") }] : []),
    { grupo: "Mi despacho", href: "/premios", texto: "Premios y referidos", icono: "premios", activo: ruta.startsWith("/premios") },
    { grupo: "Mi despacho", href: "/club", texto: "Club Nomira: beneficios", icono: "club", activo: ruta.startsWith("/club") },
    { grupo: "Mi despacho", href: "/soporte", texto: "Soporte", icono: "soporte", activo: ruta.startsWith("/soporte"), n: sinLeer },
    // Lo que se usa menos va dentro de «Más» (se abre solo si la pantalla actual está ahí)
    { grupo: "Más", href: "/tesis", texto: "Tesis y jurisprudencia", icono: "tesis", activo: ruta.startsWith("/tesis") },  // biblioteca común
    { grupo: "Más", href: "/bolsa", texto: "Bolsa de trabajo", icono: "bolsa", activo: ruta.startsWith("/bolsa") },  // gratis para todos
    ...(activos.includes("academia") ? [
      { grupo: "Más", href: "/academia", texto: "Academia (capacitación)", icono: "academia", activo: deAcademia }] : []),
    ...(sesion.usuario.rol === "administrador" ? [
      { grupo: "Más", href: "/usuarios", texto: "Usuarios", icono: "usuarios", activo: ruta.startsWith("/usuarios") },
      { grupo: "Más", href: "/organizacion", texto: "Datos y módulos", icono: "empresa", activo: ruta.startsWith("/organizacion") }] : []),
    { grupo: "Más", href: "/ayuda", texto: "Ayuda y manuales", icono: "ayuda", activo: ruta.startsWith("/ayuda") },
    { grupo: "Más", href: "/perfil", texto: "Mi perfil", icono: "perfil", activo: ruta.startsWith("/perfil") },
  ];
  const todos = esEmpresa ? menuEmpresa : todosDespacho;
  // Especialidad principal (la asigna Nomira): sus módulos suben a un grupo propio, justo después de Inicio.
  const deEspecialidad = (e: any) => !!especialidad && MODULO_DE_RUTA[e.href] !== undefined && especialidad.modulos.includes(MODULO_DE_RUTA[e.href]);
  const ordenados = especialidad && !esEmpresa
    ? [todos[0], ...todos.filter((e) => e !== todos[0] && deEspecialidad(e))
        // en el orden de la especialidad (p. ej. Pensiones: AFORE primero); dentro de un mismo módulo, el orden del menú
        .map((e, i) => ({ e, i: e.href === "/app" ? -1 : i, o: especialidad.modulos.indexOf(MODULO_DE_RUTA[e.href]) })).sort((a, b) => a.o - b.o || a.i - b.i)
        .map(({ e }) => ({ ...e, grupo: especialidad.nombre })),
       ...todos.filter((e) => e !== todos[0] && !deEspecialidad(e))]
    : todos;
  const enlaces = ordenados.filter((e) => !rutasApagadas.includes(e.href));
  const masActivo = enlaces.some((e) => e.grupo === "Más" && e.activo);
  const verMas = masAbierto || masActivo;
  const salir = () => { guardarSesion(null); router.replace("/login"); };
  return (
    <div className="min-h-screen lg:pl-64">
      <aside className="z-40 flex flex-col bg-marino-700 text-white lg:fixed lg:inset-y-0 lg:left-0 lg:w-64">
        <div className="flex items-center justify-between px-5 pb-3 pt-5 lg:pb-6 lg:pt-7">
          <Link href={inicio} aria-label="Nomira, inicio"><Logo oscuro lema texto={esEmpresa ? "Lo legal de su empresa, en claro" : undefined} /></Link>
          <button className="rounded-lg border border-white/20 px-2.5 py-1 text-xs font-medium hover:bg-white/10 lg:hidden" onClick={salir}>Salir</button>
        </div>
        {marca && (
          <div className="mx-3 mb-3 hidden items-center gap-3 rounded-xl bg-white/[0.06] p-2.5 lg:flex">
            {marca.logo
              // eslint-disable-next-line @next/next/no-img-element
              ? <span className="flex h-11 w-16 shrink-0 items-center justify-center rounded-lg bg-white p-1"><img src={marca.logo} alt={`Logotipo de ${marca.nombre}`} className="max-h-full max-w-full object-contain" /></span>
              : <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-white/10 font-marca text-sm font-extrabold">{marca.nombre.slice(0, 2).toUpperCase()}</span>}
            <span className="min-w-0 text-sm font-semibold leading-tight" title={marca.nombre}><span className="line-clamp-2">{marca.nombre}</span></span>
          </div>
        )}
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:gap-0.5 lg:overflow-y-auto lg:pb-0" aria-label="Principal">
          {enlaces.map((e, i) => (<Fragment key={e.href}>
            {e.grupo === "Más" && enlaces[i - 1]?.grupo !== "Más" && <button type="button" aria-expanded={verMas} onClick={() => setMasAbierto((x) => !x)}
              className="flex items-center gap-3 whitespace-nowrap rounded-xl px-2 py-1.5 text-[13px] font-medium text-white/70 transition hover:bg-white/[0.07] hover:text-white lg:mt-1">
              <span aria-hidden className="flex h-7 w-7 items-center justify-center rounded-lg bg-white/[0.07]">⋯</span><span className="flex-1 text-left">Más</span><span aria-hidden className={`transition ${verMas ? "rotate-180" : ""}`}>▾</span></button>}
            {e.grupo === "Más" && !verMas ? null : <>
            {e.grupo && e.grupo !== "Más" && (i === 0 || enlaces[i - 1].grupo !== e.grupo) && (
              <p className={`hidden items-center gap-2 px-3 pb-1.5 text-[11px] font-bold uppercase tracking-[0.12em] text-white/55 lg:flex ${i ? "mt-3 border-t border-white/10 pt-3" : "pt-1"}`}>{e.grupo}</p>)}
            {(() => {
              const x = e as typeof e & { sub?: boolean; n?: number };
              const compacto = e.grupo === "Mi despacho" || e.grupo === "Más";
              const [suave, solido] = compacto ? NEUTRO : COLORES[e.icono] || NEUTRO;
              const ayudaTexto = SECCIONES.find((s) => s.href === e.href)?.para;
              if (x.sub) return (
                <Link href={e.href} aria-current={e.activo ? "page" : undefined} title={ayudaTexto}
                  className={`relative flex items-center gap-2 whitespace-nowrap rounded-lg px-3 py-1.5 text-[13px] transition lg:ml-[2.1rem] lg:border-l lg:border-white/15 lg:pl-3 ${e.activo ? "bg-white text-marino-900 font-semibold" : "text-white/60 hover:bg-white/5 hover:text-white"}`}>
                  <span className="flex-1">{e.texto}</span></Link>);
              return (
                <Link href={e.href} aria-current={e.activo ? "page" : undefined} title={ayudaTexto}
                  className={`relative flex items-center gap-3 whitespace-nowrap rounded-xl px-2 transition ${compacto ? "py-1.5 text-[13px]" : "py-2 text-sm"} ${e.activo ? "bg-white font-semibold text-marino-900 shadow-sm" : "font-medium text-white/80 hover:bg-white/[0.07] hover:text-white"}`}>
                  <span className={`flex shrink-0 items-center justify-center rounded-lg ${compacto ? "h-7 w-7" : "h-8 w-8"} ${e.activo ? solido : suave}`}><Icono nombre={e.icono} /></span>
                  <span className="flex-1">{e.texto}</span>
                  {!!x.n && <span className={`rounded-full px-1.5 text-[11px] font-bold ${e.activo ? "bg-marino-900 text-white" : "bg-turquesa-brillante text-marino-900"}`} aria-label={`${x.n} ${e.href === "/agenda" ? "pendientes vencidos o de hoy" : "respuestas nuevas"}`}>{x.n}</span>}
                </Link>);
            })()}</>}
          </Fragment>))}
        </nav>
        <div className="mt-auto hidden border-t border-white/10 p-4 lg:block">
          <Link href="/perfil" className="-m-2 flex items-center gap-3 rounded-xl p-2 transition hover:bg-white/5" title="Mi perfil">
            <Avatar nombre={sesion.usuario.nombre} foto={sesion.usuario.foto} tam={40} oscuro />
            <div className="min-w-0 leading-tight">
              <div className="truncate text-sm font-semibold">{sesion.usuario.nombre}</div>
              <div className="truncate text-xs text-white/60">{ROLES[sesion.usuario.rol]}</div>
            </div>
          </Link>
          <BotonInstalar oscuro texto="📱 Instalar la app" className="mt-3 w-full rounded-xl bg-white/10 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-white/15" />
          <button className="mt-2 w-full rounded-xl border border-white/15 px-3 py-1.5 text-xs font-medium text-white/80 transition hover:bg-white/10 hover:text-white" onClick={salir}>Cerrar sesión</button>
        </div>
      </aside>
      <main className="mx-auto min-h-[calc(100vh-4rem)] max-w-[88rem] px-4 py-6 sm:px-6 lg:px-10 lg:py-9">
        <Bienvenida ruta={ruta} />
        {prueba && !prueba.bloqueada && prueba.estado === "prueba" && <AvisoPrueba prueba={prueba} />}
        {bloqueoPrueba ? <PruebaTerminada prueba={prueba} onSalir={salir} /> : bloqueado && modulos ? (
          <div className="tarjeta mx-auto mt-10 max-w-lg p-8 text-center">
            <h1 className="text-2xl font-extrabold text-marino">Módulo no activo</h1>
            <p className="mt-2 text-sm text-slate-600">Esta sección pertenece a un módulo que no está activo para su organización. Sus datos se conservan.
              {sesion.usuario.rol === "administrador" ? " Puede activarlo en «Mi empresa» si está contratado." : " Pida a un administrador que lo active."}</p>
            <Link href={inicio} className="btn-primario mt-5">Ir al inicio</Link>
          </div>
        ) : bloqueado ? <div className="p-10 text-sm text-slate-500">Cargando…</div> : children}
      </main>
      <footer className="space-y-1.5 border-t border-crema-300 px-4 py-4 text-center text-xs text-slate-500 lg:px-10">
        <EnlacesLegales />
        <p>© {new Date().getFullYear()} Nomira · Desarrollado por IMA</p>
      </footer>
      <AceptacionLegal />
    </div>
  );
}


/** Aviso de bienvenida para quien entra por primera vez en este navegador: lleva a los manuales. */
function Bienvenida({ ruta }: { ruta: string }) {
  const [ver, setVer] = useState(false);
  useEffect(() => { try { setVer(!localStorage.getItem("nomira:bienvenida") && !ruta.startsWith("/ayuda") && !ruta.startsWith("/inicio")); } catch {} }, [ruta]);
  const cerrar = () => { try { localStorage.setItem("nomira:bienvenida", "1"); } catch {} setVer(false); };
  if (!ver) return null;
  return (
    <div className="mb-6 flex flex-wrap items-center gap-3 rounded-2xl border border-turquesa/30 bg-turquesa-50 px-4 py-3 text-sm text-marino" role="region" aria-label="Bienvenida">
      <span className="text-xl" aria-hidden>👋</span>
      <p className="min-w-0 flex-1"><b>¿Primera vez en Nomira?</b> Cada módulo tiene un manual paso a paso con capturas. Empiece por «Primeros pasos».</p>
      <Link href="/ayuda/primeros-pasos" onClick={cerrar} className="btn-turquesa py-1.5 text-sm">Ver la guía</Link>
      <button className="rounded-lg px-2 py-1 text-slate-500 hover:bg-white" onClick={cerrar} aria-label="Cerrar aviso de bienvenida">✕</button>
    </div>
  );
}


/** Franja con los días que le quedan a la prueba gratis. */
function AvisoPrueba({ prueba }: { prueba: any }) {
  const [pedido, setPedido] = useState("");
  return (
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-turquesa/40 bg-turquesa-50 px-4 py-3 text-sm">
      <p className="text-marino"><b>Prueba gratuita:</b> {prueba.dias_restantes === 1 ? "hoy es su último día" : `le quedan ${prueba.dias_restantes} días`}.
        <span className="text-slate-600"> Al terminar, su información se conserva.</span></p>
      {pedido ? <span className="font-semibold text-turquesa-700">{pedido}</span>
        : <span className="flex flex-wrap gap-2"><Link href={CONTRATAR} className="btn-turquesa">Ver planes y contratar</Link>
          <button className="btn-sec" onClick={async () => { try { setPedido((await api.post("/auth/prueba/contratar", {})).mensaje); } catch (e: any) { setPedido(e.message); } }}>Que me llame un asesor</button></span>}
    </div>
  );
}

/** Cuenta sin plan vigente (registro sin prueba, prueba terminada o plan vencido): sin borrar nada, invita a contratar. */
function PruebaTerminada({ prueba, onSalir }: { prueba: any; onSalir: () => void }) {
  const [msg, setMsg] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const sinPlan = !prueba?.estado || prueba.estado === "sin_plan";
  return (
    <div className="tarjeta mx-auto mt-10 max-w-xl p-8 text-center">
      <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">{sinPlan ? "Su cuenta está lista" : prueba?.plan === "prueba" ? "Su prueba terminó" : "Su plan venció"}</p>
      <h1 className="mt-2 text-2xl font-extrabold text-marino">{sinPlan ? "Elija su plan para empezar" : "Renueve su plan para seguir"}</h1>
      <p className="mt-2 text-sm text-slate-600">{sinPlan ? <><PrecioDesde prefijo="Desde " sufijo=" al mes más IVA. " />Asuntos y plazos, prospectos, portal del cliente y Academia van incluidos en todos los planes.</>
        : "Todo lo que capturó está guardado. Contrate un plan y siga exactamente donde se quedó."}</p>
      {sinPlan && <div className="mt-4"><VideoBienvenida texto="Un recorrido corto antes de elegir su plan." /></div>}
      <p className="mt-3 rounded-xl bg-turquesa-50 px-3 py-2 text-xs font-semibold text-marino">{FUNDADOR}</p>
      <Link href={CONTRATAR} className="btn-turquesa mt-5 block w-full py-2.5">Ver planes y contratar</Link>
      {msg ? <p role="status" className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</p>
        : <button className="btn-sec mt-2 w-full" disabled={ocupado} onClick={async () => {
          setOcupado(true);
          try { setMsg((await api.post("/auth/prueba/contratar", { mensaje: "Quiere que un asesor le ayude a elegir su plan y contratar." })).mensaje); }
          catch (e: any) { setMsg(e.message); } finally { setOcupado(false); }
        }}>Que un asesor me ayude (le llamamos)</button>}
      <div className="mt-4 flex justify-center gap-4 text-sm"><Link href="/soporte" className="font-semibold text-turquesa-700 hover:underline">Escribir a soporte</Link>
        <button className="text-slate-500 hover:underline" onClick={onSalir}>Cerrar sesión</button></div>
    </div>
  );
}
