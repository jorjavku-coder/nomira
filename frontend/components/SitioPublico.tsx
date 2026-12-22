"use client";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import FormularioInformes from "@/components/FormularioInformes";
import { EnlacesLegales } from "@/components/legal";
import Logo from "@/components/Logo";
import RedesSociales from "@/components/RedesSociales";
import { BotonTema, SCRIPT_TEMA, useTema } from "@/components/Tema";
import { ENLACES_PREGUNTAS, PREGUNTAS } from "@/lib/sitio";
import { api, leerSesion, mxn } from "@/lib/api";
import { CONTRATAR, FUNDADOR, PRUEBA, TEXTO_CONTRATAR, textoPrueba } from "@/lib/cta";

/* Home con enfoque en pensiones (IMSS, ISSSTE, ISSEMyM). Las especialidades y los planes que se muestran salen del
   panel de Nomira (Especialidades → «Mostrar en el home»; Comercial → «Visible en la página»): no hay que tocar código
   para publicar una especialidad o un plan. Las capturas son reales con datos ficticios. */
const NAV = [["#pensiones", "Pensiones"], ["#ia", "IA en acción"], ["#connect", "Nomira Connect"], ["/empresas", "Empresas"], ["/calculadora-pension-imss", "Calculadoras"], ["/precios", "Precios"]];

const HALLAZGOS: [string, string, boolean][] = [
  ["Recibos leídos", "48 talones de pensión, quincena por quincena, con su clave y concepto.", false],
  ["Falta información", "No hay constancia de años de servicio. Se agregó a la lista del cliente.", true],
  ["Comparación con el dictamen", "El total de los recibos no coincide con el dictamen en una clave. Marcado para revisión.", false],
  ["Referencias verificables", "Tesis del Semanario con su registro digital y liga oficial.", false],
];
const PROBLEMAS: [string, string][] = [
  ["Revisión manual de documentos", "Recibos y talones leídos por Nomira, no a mano."],
  ["Expedientes desordenados", "Cada caso con sus documentos, etapas y cronología."],
  ["Seguimiento de plazos", "Días hábiles y avisos antes del vencimiento."],
  ["Investigación jurídica", "Tesis del Semanario que aplican, con su registro."],
  ["Comunicación constante con clientes", "El cliente ve su avance sin marcarte."],
];
const DEMO: { tab: string; titulo: string; texto: string; nota: string; filas: [string, string][] }[] = [
  { tab: "Analizar documentos", titulo: "Lee los recibos por ti", texto: "Sube los talones en PDF. Nomira separa cada quincena, identifica la clave y el concepto y suma los totales.",
    nota: "Lo que no se lee con certeza queda marcado como pendiente: nunca se inventa.",
    filas: [["Talones leídos", "48"], ["Periodo", "ene 2023 a dic 2024"], ["Claves distintas", "9"], ["Pendientes de revisar", "2"]] },
  { tab: "Detectar faltantes", titulo: "Te dice qué falta", texto: "Compara lo que hay en el expediente con lo que pide el trámite y arma la lista para el cliente.",
    nota: "La lista llega al portal del cliente para que suba lo que falta.",
    filas: [["Identificación oficial", "Recibida"], ["CURP", "Recibida"], ["Constancia de años de servicio", "Falta"], ["Resolución de pensión", "Falta"]] },
  { tab: "Generar cronología", titulo: "Ordena los hechos en el tiempo", texto: "Cada fecha importante, con el documento y la página de donde sale.",
    nota: "Tú validas cada hecho antes de usarlo.",
    filas: [["Alta en el servicio", "Documento 3, p. 1"], ["Último recibo con la clave", "Talón 47"], ["Solicitud de pensión", "Documento 8, p. 2"], ["Respuesta de la institución", "Pendiente"]] },
  { tab: "Referencias jurídicas", titulo: "Fundamenta con fuentes que se pueden revisar", texto: "Propone tesis del Semanario Judicial de la Federación que aplican al caso, cada una con su registro digital.",
    nota: "Si una cita no se puede comprobar en el Semanario, Nomira la quita y te lo dice.",
    filas: [["Tesis encontradas", "3"], ["Con registro digital", "3 de 3"], ["Liga oficial", "Sí"], ["Citas sin verificar", "0"]] },
];
const REGIMENES: [string, string[], boolean][] = [
  ["IMSS", ["Simulador de pensión Ley 73 y Modalidad 40", "Casos de pensión y retiros de AFORE", "Checklist de documentos por trámite"], false],
  ["ISSSTE", ["Casos de pensión con etapas y plazos", "Retiros de AFORE y SAR con folios", "Portal para que el cliente suba sus papeles"], false],
  ["ISSEMyM", ["Revisión de recibos quincena por quincena", "Catálogo de claves y comparación con el dictamen", "Informe listo para el expediente"], true],
];
const CONNECT: [string, string][] = [
  ["Consulta su avance", "Ve en qué etapa va su trámite desde el celular."],
  ["Entrega documentos", "Sube su INE, CURP o constancias con una foto."],
  ["Recibe avisos", "Le llega un aviso cuando hay novedades, sin datos del caso."],
];
const BENEFICIOS: [string, string, string][] = [
  ["Organización", "Carpetas, Excel y WhatsApp", "Cada caso con documentos, etapas y cronología"],
  ["Productividad", "Sumar quincenas a mano", "Recibos leídos y totales por clave"],
  ["Automatización", "Recordar cada plazo", "Plazos en días hábiles con aviso"],
  ["Comunicación", "Llamadas para preguntar cómo va", "El cliente consulta su avance en el portal"],
  ["Análisis documental", "Leer página por página", "Hechos con su página y faltantes señalados"],
];
const SEGURIDAD: [string, string][] = [
  ["Cada despacho ve solo lo suyo", "La información se separa por despacho: nadie ve expedientes de otro."],
  ["Nomira no abre tus asuntos", "Nuestro panel solo ve datos de la cuenta: plan, usuarios y totales."],
  ["Permisos por persona", "Administrador, analista o solo consulta, con bitácora de cambios."],
  ["Datos sensibles cifrados", "CURP y NSS se guardan cifrados y se muestran enmascarados."],
  ["Verificación en dos pasos", "Opcional para cada usuario, con una app de códigos."],
  ["Conexión cifrada", "Todo viaja por HTTPS, siempre."],
];
type Plan = { id: number; nombre: string; precio_mensual: string; usuarios: number; modulos_incluidos: number; modulos_fijos: string[]; destacado?: boolean; ia_usos?: number };
type Materia = { clave: string; nombre: string; descripcion: string; visible_home?: boolean };

const d = (ms: number) => ({ "--d": `${ms}ms` }) as React.CSSProperties;

/** Animaciones del sitio: aparición al desplazarse, encabezado compacto y barra de lectura. */
function useAnimaciones(raiz: React.RefObject<HTMLDivElement | null>) {
  const [desplazado, setDesplazado] = useState(false);
  const [progreso, setProgreso] = useState(0);
  useEffect(() => {
    const el = raiz.current;
    if (!el) return;
    el.classList.add("s-anim");
    const obs = new IntersectionObserver((xs) => xs.forEach((x) => {
      if (x.isIntersecting) { x.target.classList.add("s-visto"); obs.unobserve(x.target); }
    }), { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    el.querySelectorAll(".s-revelar, .s-revelar-lado").forEach((x) => obs.observe(x));
    let cuadro = 0;
    const alMover = () => {
      cancelAnimationFrame(cuadro);
      cuadro = requestAnimationFrame(() => {
        const alto = document.documentElement.scrollHeight - window.innerHeight;
        setDesplazado(window.scrollY > 12);
        setProgreso(alto > 0 ? Math.min(1, window.scrollY / alto) : 0);
      });
    };
    alMover();
    window.addEventListener("scroll", alMover, { passive: true });
    return () => { obs.disconnect(); window.removeEventListener("scroll", alMover); cancelAnimationFrame(cuadro); };
  }, [raiz]);
  return { desplazado, progreso };
}

function Palomita({ className = "h-3.5 w-3.5" }: { className?: string }) {
  return <svg viewBox="0 0 20 20" className={className} fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d="M4 10.5l4 4 8-9" /></svg>;
}

/** Marco de navegador para las capturas. */
function Ventana({ src, alt, ruta, prioridad = false, className = "" }: { src: string; alt: string; ruta: string; prioridad?: boolean; className?: string }) {
  return (
    <div className={`s-ventana overflow-hidden rounded-2xl border border-crema-300 bg-white shadow-flotante ${className}`}>
      <div className="flex items-center gap-1.5 border-b border-crema-300 bg-slate-100 px-3 py-2" aria-hidden>
        <span className="h-2.5 w-2.5 rounded-full bg-[#FF5F57]" /><span className="h-2.5 w-2.5 rounded-full bg-[#FEBC2E]" /><span className="h-2.5 w-2.5 rounded-full bg-[#28C840]" />
        <span className="ml-3 hidden truncate rounded-md bg-white px-3 py-0.5 text-[11px] text-slate-500 sm:block">nomirasoft.com/{ruta}</span>
      </div>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src} alt={alt} loading={prioridad ? "eager" : "lazy"} className="block w-full object-cover object-left-top" />
    </div>
  );
}

/** Marco de celular. */
function Celular({ src, alt, className = "" }: { src: string; alt: string; className?: string }) {
  return (
    <div className={`overflow-hidden rounded-[2rem] border-[7px] border-marino-900 bg-marino-900 shadow-flotante ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src} alt={alt} loading="lazy" className="block w-full rounded-[1.5rem]" />
    </div>
  );
}

function BotonWhatsApp({ numero }: { numero: string }) {
  const texto = encodeURIComponent("Hola, me interesa conocer Nomira.");
  return (
    <a href={`https://wa.me/${numero}?text=${texto}`} target="_blank" rel="noopener noreferrer" aria-label="Escríbanos por WhatsApp"
      className="fixed bottom-[4.75rem] right-4 z-40 flex items-center gap-2 rounded-full bg-[#25D366] sm:bottom-[5.5rem] sm:right-6 py-3 pl-3.5 pr-4 font-semibold text-white shadow-flotante transition hover:-translate-y-0.5 hover:bg-[#1ebe5b]">
      <svg viewBox="0 0 32 32" className="h-6 w-6" fill="currentColor" aria-hidden>
        <path d="M16.04 3C8.86 3 3.03 8.82 3.03 16c0 2.29.6 4.53 1.74 6.5L3 29l6.68-1.75A12.95 12.95 0 0 0 16.04 29C23.2 29 29 23.18 29 16S23.2 3 16.04 3zm0 23.64c-1.98 0-3.92-.53-5.62-1.54l-.4-.24-3.96 1.04 1.06-3.86-.26-.4A10.6 10.6 0 0 1 5.4 16c0-5.87 4.77-10.64 10.64-10.64 5.86 0 10.62 4.77 10.62 10.64 0 5.86-4.76 10.64-10.62 10.64zm5.83-7.96c-.32-.16-1.88-.93-2.17-1.03-.3-.11-.5-.16-.72.16-.21.32-.82 1.03-1 1.24-.19.21-.37.24-.69.08-.32-.16-1.35-.5-2.57-1.59-.95-.85-1.59-1.9-1.78-2.22-.19-.32-.02-.49.14-.65.14-.14.32-.37.48-.56.16-.18.21-.32.32-.53.1-.21.05-.4-.03-.56-.08-.16-.72-1.73-.98-2.37-.26-.62-.53-.54-.72-.55h-.61c-.21 0-.56.08-.85.4-.29.32-1.11 1.09-1.11 2.65 0 1.57 1.14 3.08 1.3 3.29.16.21 2.24 3.42 5.43 4.8.76.33 1.35.52 1.81.67.76.24 1.45.2 2-.12.61-.09 1.88-.77 2.14-1.51.27-.74.27-1.38.19-1.51-.08-.13-.29-.21-.61-.37z" />
      </svg>
      <span className="hidden sm:inline">Escríbanos</span>
    </a>
  );
}

export default function SitioPublico() {
  const [whatsapp, setWhatsapp] = useState<string | null>(null);
  const [desde, setDesde] = useState<string | null>(null);
  const [conSesion, setConSesion] = useState(false);
  const [prueba, setPrueba] = useState<string | null>(null);
  const [menu, setMenu] = useState(false);
  const [paso, setPaso] = useState(0);
  const [planes, setPlanes] = useState<Plan[]>([]);
  const [nombreModulo, setNombreModulo] = useState<Record<string, string>>({});
  const [materias, setMaterias] = useState<Materia[] | null>(null);
  const raiz = useRef<HTMLDivElement>(null);
  const { desplazado, progreso } = useAnimaciones(raiz);
  const { oscuro, cambiar } = useTema();
  useEffect(() => {
    setConSesion(!!leerSesion());
    api.get("/publico").then((p) => { setWhatsapp(p.whatsapp || null); setDesde(p.precio_desde || null); setPrueba(textoPrueba(p)); }).catch(() => {});
    const publico = (ruta: string) => fetch(`/api${ruta}`, { cache: "no-store" }).then((r) => { if (!r.ok) throw new Error(); return r.json(); });
    publico("/precios").then((c) => {
      setPlanes(c.paquetes || []);
      setNombreModulo(Object.fromEntries((c.modulos || []).map((m: { clave: string; nombre: string }) => [m.clave, m.nombre])));
    }).catch(() => {});
    publico("/publico/materias").then((r) => setMaterias(r.materias || [])).catch(() => setMaterias(null));
  }, []);
  // Especialidades del home según el panel. Si no se pudieron leer, se muestra Pensiones (el enfoque actual).
  const enHome = useMemo(() => (materias ?? []).filter((m) => m.visible_home), [materias]);
  const conPensiones = materias === null || enHome.some((m) => m.clave === "seguridad_social");
  const otras = enHome.filter((m) => m.clave !== "seguridad_social");
  const acceso = conSesion
    ? <Link href="/inicio" className="btn-turquesa">Ir a Nomira</Link>
    : <Link href="/login" className="btn-sec whitespace-nowrap">Iniciar sesión</Link>;

  return (
    <div ref={raiz} className="s-sitio bg-crema text-slate-800">
      <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />
      {/* Encabezado */}
      <header className={`sticky top-0 z-40 border-b backdrop-blur-md transition-all duration-300 ${desplazado ? "border-crema-300/80 bg-crema/90 shadow-[0_8px_30px_-18px_rgba(10,27,43,.35)]" : "border-transparent bg-crema/40"}`}>
        <div className="absolute inset-x-0 bottom-0 h-0.5 origin-left bg-gradient-to-r from-turquesa to-turquesa-brillante" style={{ transform: `scaleX(${progreso})` }} aria-hidden />
        <div className={`mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 transition-all duration-300 ${desplazado ? "py-2.5" : "py-4"}`}>
          <Link href="/" aria-label="Nomira, inicio"><Logo oscuro={oscuro} /></Link>
          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex" aria-label="Secciones">
            {NAV.map(([h, t]) => <a key={h} href={h} className={`group relative whitespace-nowrap transition hover:text-marino ${h.startsWith("/") ? "font-semibold text-turquesa-700" : ""}`}>{t}
              <span className="absolute -bottom-1 left-0 h-0.5 w-full origin-left scale-x-0 rounded-full bg-turquesa transition-transform duration-300 group-hover:scale-x-100" aria-hidden /></a>)}
          </nav>
          <div className="flex items-center gap-2">
            <BotonTema oscuro={oscuro} onCambiar={cambiar} />
            {!conSesion && <Link href={prueba ? PRUEBA : CONTRATAR} className="btn-primario hidden sm:inline-flex">{prueba ? "Probar gratis" : TEXTO_CONTRATAR}</Link>}
            {acceso}
            <button className="rounded-lg p-2 text-marino md:hidden" aria-label="Abrir menú" aria-expanded={menu} onClick={() => setMenu(!menu)}>
              <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden><path d={menu ? "M6 6l12 12M18 6L6 18" : "M4 7h16M4 12h16M4 17h16"} /></svg>
            </button>
          </div>
        </div>
        {menu && (
          <nav className="border-t border-crema-300 px-5 py-3 md:hidden" aria-label="Secciones">
            {[...NAV, ["#informes", "Solicitar informes"]].map(([h, t]) => <a key={h} href={h} onClick={() => setMenu(false)} className="block py-2 font-medium text-marino">{t}</a>)}
          </nav>
        )}
      </header>


      <main>
        {/* 1. Portada: pensiones IMSS, ISSSTE e ISSEMyM al frente */}
        <section id="inicio" className="relative overflow-hidden">
          <div className="s-malla pointer-events-none absolute inset-0" aria-hidden />
          <div className="s-aurora pointer-events-none absolute -right-40 -top-40 h-[34rem] w-[34rem] rounded-full bg-turquesa/20 blur-3xl" aria-hidden />
          <div className="relative mx-auto grid max-w-6xl items-center gap-12 px-5 pb-16 pt-12 lg:grid-cols-[1.05fr_1fr] lg:pt-20">
            <div>
              <ul className="s-entrada flex flex-wrap gap-2" aria-label="Regímenes de pensión">
                {["Pensiones IMSS", "ISSSTE", "ISSEMyM"].map((t) => <li key={t} className="rounded-full bg-marino px-3 py-1 text-sm font-semibold text-white">{t}</li>)}
                <li className="rounded-full bg-turquesa-50 px-3 py-1 text-sm font-semibold text-turquesa-700">AFORE</li>
              </ul>
              <h1 style={d(100)} className="s-entrada mt-6 font-marca text-[2.4rem] font-extrabold leading-[1.04] tracking-tight text-marino sm:text-5xl lg:text-6xl">
                Menos tiempo revisando expedientes. <span className="s-degradado">Más tiempo ejerciendo el derecho.</span></h1>
              <p style={d(200)} className="s-entrada mt-6 max-w-xl text-lg leading-relaxed text-slate-600">
                Analiza documentos, organiza evidencias, consulta jurisprudencia y automatiza el seguimiento de tus asuntos con inteligencia artificial especializada en México.</p>
              <div style={d(300)} className="s-entrada mt-8 flex flex-wrap gap-3">
                <Link href={prueba ? PRUEBA : CONTRATAR} className="btn-turquesa s-brillo px-6 py-3.5 text-base shadow-[0_12px_30px_-12px_rgba(1,178,166,.8)] hover:-translate-y-0.5">{prueba ? "Probar Nomira gratis" : TEXTO_CONTRATAR}</Link>
                <a href="#ia" className="btn-sec px-6 py-3.5 text-base">Ver Nomira en acción</a>
              </div>
              <ul style={d(380)} className="s-entrada mt-6 flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-600">
                {[...(prueba ? ["Prueba sin tarjeta"] : []), ...(desde ? [`Desde ${mxn(desde).replace(/\.00$/, "")} al mes + IVA`] : []), "Sin instalar nada", "Tus expedientes, privados"].map((t) => (
                  <li key={t} className="flex items-center gap-2"><span className="text-turquesa-700"><Palomita /></span>{t}</li>))}
              </ul>
            </div>
            {/* Demostración visual: el asistente analizando un expediente (datos ficticios) */}
            <div style={d(350)} className="s-entrada relative">
              <div className="tarjeta overflow-hidden shadow-flotante">
                <div className="flex items-center justify-between gap-3 bg-marino px-5 py-3 text-white">
                  <span className="text-sm font-semibold">Asistente jurídico · Pensión ISSEMyM</span>
                  <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-xs">Expediente de ejemplo</span>
                </div>
                <ul className="space-y-3 p-5">
                  {HALLAZGOS.map(([t, dd, aviso]) => (
                    <li key={t} className="flex gap-3">
                      <span className={`flex h-7 w-7 flex-none items-center justify-center rounded-full text-sm font-bold ${aviso ? "bg-amber-100 text-amber-800" : "bg-turquesa-50 text-turquesa-700"}`}>{aviso ? "!" : <Palomita />}</span>
                      <span><b className="block text-marino">{t}</b><span className="block text-sm text-slate-600">{dd}</span></span>
                    </li>))}
                  <li className="rounded-xl bg-crema-200 px-4 py-3 text-sm text-marino"><b>Tú decides:</b> Nomira propone, el abogado revisa y firma.</li>
                </ul>
              </div>
              <div className="ml-auto mt-4 w-[82%]"><Ventana src="/sitio/afore.webp" ruta="afore" prioridad alt="Casos de pensión en Nomira: qué requiere atención ahora (datos ficticios)." /></div>
              <p className="mt-2 text-right text-xs text-slate-500">Captura real con datos ficticios de demostración.</p>
            </div>
          </div>
        </section>

        {/* 2. Problemas que resolvemos */}
        <section className="relative overflow-hidden bg-marino-700 text-white">
          <div className="relative mx-auto max-w-6xl px-5 py-16">
            <span className="text-xs font-bold uppercase tracking-wider text-turquesa-brillante">Problemas que resolvemos</span>
            <h2 className="s-revelar mt-2 max-w-3xl font-marca text-3xl font-extrabold leading-tight sm:text-4xl">Nomira hace el trabajo repetitivo. <span className="text-turquesa-brillante">Tú tomas las decisiones jurídicas.</span></h2>
            <ul className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {PROBLEMAS.map(([t, dd], i) => (
                <li key={t} style={d(i * 80)} className="s-revelar rounded-2xl border border-white/10 bg-white/[0.05] p-5">
                  <b className="block">{t}</b><span className="mt-2 block text-sm text-white/75">{dd}</span></li>))}
            </ul>
          </div>
        </section>

        {/* 3. Inteligencia artificial en acción (demostración interactiva con datos ficticios) */}
        <section id="ia" className="scroll-mt-20">
          <div className="mx-auto max-w-6xl px-5 py-20">
            <span className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Inteligencia artificial en acción</span>
            <h2 className="s-revelar mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Mira cómo Nomira trabaja un caso de pensión</h2>
            <p className="mt-3 text-slate-600">Demostración con datos ficticios. Elige un paso.</p>
            <div role="tablist" aria-label="Pasos de la demostración" className="mt-8 flex flex-wrap gap-2">
              {DEMO.map((p, i) => (
                <button key={p.tab} type="button" role="tab" id={`demo-tab-${i}`} aria-selected={paso === i} aria-controls="demo-panel" onClick={() => setPaso(i)}
                  className={`min-h-[44px] rounded-full border px-5 text-sm font-semibold transition ${paso === i ? "border-marino bg-marino text-white" : "border-crema-300 bg-white text-marino hover:border-turquesa"}`}>{p.tab}</button>))}
            </div>
            <div id="demo-panel" role="tabpanel" aria-labelledby={`demo-tab-${paso}`} className="mt-5 grid gap-6 lg:grid-cols-[1fr_1.1fr]">
              <div className="tarjeta p-7">
                <span className="text-sm font-semibold text-turquesa-700">Paso {paso + 1} de {DEMO.length}</span>
                <h3 className="mt-1 font-marca text-2xl font-extrabold text-marino">{DEMO[paso].titulo}</h3>
                <p className="mt-3 leading-relaxed text-slate-600">{DEMO[paso].texto}</p>
                <p className="mt-5 rounded-xl bg-crema-200 px-4 py-3 text-sm text-marino">{DEMO[paso].nota}</p>
              </div>
              <div className="rounded-3xl bg-marino-900 p-6 text-white" aria-live="polite">
                <div className="flex justify-between text-xs text-white/70"><span>Expediente: Pensión ISSEMyM · ejemplo</span><span>Nomira IA</span></div>
                <ul className="mt-4 space-y-2.5">
                  {DEMO[paso].filas.map(([a, b]) => (
                    <li key={a} className="flex justify-between gap-4 rounded-xl border border-white/10 bg-white/[0.06] px-4 py-3 text-sm"><span>{a}</span><b className="text-right text-turquesa-brillante">{b}</b></li>))}
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* 4. Soluciones por especialidad: las que el panel marca para el home */}
        <section id="pensiones" className="scroll-mt-20 bg-crema-200">
          <div className="mx-auto max-w-6xl px-5 py-20">
            <span className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Soluciones por especialidad</span>
            {conPensiones && <>
              <h2 className="s-revelar mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Pensiones y seguridad social</h2>
              <p className="mt-3 max-w-2xl text-slate-600">Lo que un despacho de pensiones usa a diario, para los tres regímenes con más casos.</p>
              <div className="mt-8 grid gap-5 md:grid-cols-3">
                {REGIMENES.map(([t, puntos, oscuro], i) => (
                  <article key={t} style={d(i * 100)} className={`s-revelar rounded-3xl p-6 ${oscuro ? "bg-marino text-white" : "tarjeta"}`}>
                    <h3 className={`font-marca text-2xl font-extrabold ${oscuro ? "" : "text-marino"}`}>{t}</h3>
                    <ul className="mt-4 space-y-2">{puntos.map((p) => (
                      <li key={p} className={`flex gap-2 text-sm ${oscuro ? "text-white/85" : "text-slate-600"}`}><span className={`mt-0.5 ${oscuro ? "text-turquesa-brillante" : "text-turquesa-700"}`}><Palomita /></span>{p}</li>))}</ul>
                  </article>))}
              </div>
              <div className="mt-6 flex flex-wrap gap-3 text-sm">
                <Link href="/calculadora-pension-imss" className="font-semibold text-turquesa-700 underline">Simulador de pensión IMSS gratis →</Link>
                <Link href="/mi-pension" className="font-semibold text-turquesa-700 underline">¿Eres pensionado ISSEMyM? Revisa tus talones →</Link>
              </div>
            </>}
            {otras.length > 0 && <>
              <h3 className={`font-marca text-xl font-extrabold text-marino ${conPensiones ? "mt-12" : "mt-2 text-3xl sm:text-4xl"}`}>{conPensiones ? "Otras especialidades" : "Nomira por especialidad"}</h3>
              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
                {otras.map((m) => (
                  <Link key={m.clave} href={`/materias/${m.clave}`} className="tarjeta p-4 transition hover:-translate-y-0.5">
                    <b className="text-marino">{m.nombre}</b><span className="mt-1 block text-xs text-slate-600">{m.descripcion}</span></Link>))}
              </div>
            </>}
          </div>
        </section>

        {/* 5. Nomira Connect */}
        <section id="connect" className="scroll-mt-20">
          <div className="mx-auto grid max-w-6xl items-center gap-12 px-5 py-20 lg:grid-cols-2">
            <div className="s-revelar-lado">
              <span className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Nomira Connect</span>
              <h2 className="mt-2 font-marca text-3xl font-extrabold leading-tight text-marino sm:text-4xl">Que tus clientes sigan sus expedientes, no a su abogado.</h2>
              <ol className="mt-8 space-y-5">
                {CONNECT.map(([t, dd], i) => (
                  <li key={t} className="flex gap-4">
                    <span className="flex h-10 w-10 flex-none items-center justify-center rounded-xl bg-turquesa-50 font-marca font-extrabold text-turquesa-700" aria-hidden>{i + 1}</span>
                    <span><b className="block text-marino">{t}</b><span className="block text-slate-600">{dd}</span></span></li>))}
              </ol>
              <p className="mt-5 text-xs text-slate-500">El abogado decide qué se comparte y cuándo. Los avisos no llevan datos del caso.</p>
            </div>
            <figure className="s-revelar mx-auto w-full max-w-[18rem]">
              <Celular src="/sitio/portal.webp" alt="Portal del cliente en el celular: avance del trámite y documentos que faltan (datos ficticios)." />
              <figcaption className="mt-3 text-center text-xs text-slate-500">Lo que ve tu cliente en el celular (datos ficticios).</figcaption>
            </figure>
          </div>
        </section>

        {/* 6. Beneficios */}
        <section className="border-y border-crema-300 bg-white">
          <div className="mx-auto max-w-6xl px-5 py-20">
            <span className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Beneficios</span>
            <h2 className="s-revelar mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Así cambia el día a día</h2>
            <div className="mt-8 overflow-x-auto">
              <table className="w-full min-w-[38rem] text-sm">
                <thead><tr className="text-left">
                  <th scope="col" className="w-1/5 border-b-2 border-crema-300 p-4"><span className="sr-only">Aspecto</span></th>
                  <th scope="col" className="border-b-2 border-crema-300 p-4 font-semibold text-slate-500">Trabajo tradicional</th>
                  <th scope="col" className="border-b-2 border-turquesa p-4 font-semibold text-turquesa-700">Con Nomira</th></tr></thead>
                <tbody>{BENEFICIOS.map(([t, a, b]) => (
                  <tr key={t} className="border-b border-crema-300 last:border-0">
                    <th scope="row" className="p-4 text-left font-semibold text-marino">{t}</th>
                    <td className="p-4 text-slate-600">{a}</td><td className="p-4 font-medium text-marino">{b}</td></tr>))}</tbody>
              </table>
            </div>
          </div>
        </section>

        {/* 7. Precios: los planes que el panel deja visibles */}
        <section id="precios" className="scroll-mt-20">
          <div className="mx-auto max-w-6xl px-5 py-20">
            <span className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Precios</span>
            <h2 className="s-revelar mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Un precio por despacho, no por abogado</h2>
            {planes.length > 0 ? <>
              <div className={`mt-8 grid gap-5 ${planes.length === 1 ? "max-w-md" : planes.length === 2 ? "max-w-4xl md:grid-cols-2" : "md:grid-cols-2 lg:grid-cols-4"}`}>
                {planes.slice(0, 4).map((p) => (
                  <article key={p.id} className={`relative flex flex-col rounded-3xl p-7 ${p.destacado ? "bg-marino text-white" : "tarjeta"}`}>
                    {p.destacado && <span className="absolute -top-3 left-7 rounded-full bg-turquesa px-3 py-1 text-xs font-bold text-marino-900">Recomendado</span>}
                    <h3 className={`text-lg font-bold ${p.destacado ? "" : "text-marino"}`}>{p.nombre}</h3>
                    <p className="mt-3"><span className={`font-marca text-4xl font-extrabold ${p.destacado ? "" : "text-marino"}`}>{mxn(p.precio_mensual).replace(/\.00$/, "")}</span>
                      <span className={`text-sm ${p.destacado ? "text-white/80" : "text-slate-600"}`}> MXN al mes + IVA</span></p>
                    <ul className={`mt-5 space-y-1.5 text-sm ${p.destacado ? "text-white/85" : "text-slate-600"}`}>
                      <li>{p.usuarios} {p.usuarios === 1 ? "usuario" : "usuarios"}</li>
                      {p.modulos_fijos.length > 0 && <li>{p.modulos_fijos.map((k) => nombreModulo[k] || k).join(" + ")}</li>}
                      {p.modulos_incluidos > p.modulos_fijos.length && <li>{p.modulos_incluidos - p.modulos_fijos.length} {p.modulos_incluidos - p.modulos_fijos.length === 1 ? "módulo" : "módulos"} a elegir</li>}
                      <li>Agenda de plazos, portal del cliente{p.ia_usos ? ` y ${p.ia_usos} usos de IA al mes` : " e IA"}</li>
                    </ul>
                    <div className="mt-auto pt-6"><Link href={prueba ? PRUEBA : "/precios"} className={`flex w-full justify-center px-5 py-3 ${p.destacado ? "btn-turquesa" : "btn-sec"}`}>{prueba ? "Probar gratis" : "Contratar"}</Link></div>
                  </article>))}
              </div>
              <Link href="/precios" className="mt-5 inline-block text-sm font-semibold text-turquesa-700 underline">{planes.length > 4 ? "Ver todos los planes y armar el tuyo →" : "Ver detalle de precios →"}</Link>
            </> : <div className="mt-6"><Link href="/precios" className="btn-turquesa px-5 py-3">Ver precios →</Link></div>}
          </div>
        </section>

        {/* 8. Seguridad y privacidad (solo lo que Nomira realmente hace) */}
        <section id="seguridad" className="scroll-mt-20 border-t border-crema-300 bg-white">
          <div className="mx-auto max-w-6xl px-5 py-20">
            <span className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Seguridad y privacidad</span>
            <h2 className="s-revelar mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Tus expedientes son solo tuyos</h2>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {SEGURIDAD.map(([t, dd], i) => (
                <div key={t} style={d((i % 3) * 90)} className="s-revelar rounded-2xl border border-crema-300 p-5">
                  <b className="block text-marino">{t}</b><p className="mt-2 text-sm text-slate-600">{dd}</p></div>))}
            </div>
            <Link href="/seguridad" className="mt-5 inline-block text-sm font-semibold text-turquesa-700 underline">Todo sobre seguridad →</Link>
          </div>
        </section>

        {/* 9. Cierre comercial */}
        <section className="relative overflow-hidden bg-marino-900 text-center text-white">
          <div className="s-aurora pointer-events-none absolute left-1/2 top-0 h-80 w-80 -translate-x-1/2 rounded-full bg-turquesa/20 blur-3xl" aria-hidden />
          <div className="relative mx-auto max-w-3xl px-5 py-20">
            <h2 className="font-marca text-3xl font-extrabold sm:text-5xl">La inteligencia detrás de tu despacho.</h2>
            <p className="mx-auto mt-4 max-w-xl text-lg text-white/80">Pruébalo con tus casos de pensión antes de contratar.</p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <Link href={prueba ? PRUEBA : CONTRATAR} className="btn-turquesa s-brillo px-6 py-3.5 text-base">{prueba ? "Probar Nomira" : TEXTO_CONTRATAR}</Link>
              <a href="#informes" className="rounded-xl border border-white/40 px-6 py-3.5 text-base font-semibold text-white transition hover:bg-white/10">Agendar demostración</a>
            </div>
          </div>
        </section>

        {/* Preguntas */}
        <section id="preguntas" className="scroll-mt-20">
          <div className="mx-auto max-w-3xl px-5 py-20">
            <h2 className="s-revelar text-center font-marca text-3xl font-extrabold text-marino sm:text-4xl">Preguntas frecuentes</h2>
            <div className="mt-10 space-y-3">
              {PREGUNTAS.map(([p, r], i) => (
                <details key={p} style={d(Math.min(i, 6) * 60)} className="s-revelar group tarjeta px-5 py-4 transition hover:border-turquesa/40 open:border-turquesa/40 open:shadow-sm">
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-semibold text-marino">
                    {p}<span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-turquesa-50 text-xl text-turquesa-700 transition duration-300 group-open:rotate-45 group-open:bg-turquesa group-open:text-white" aria-hidden>+</span></summary>
                  <p className="mt-3 text-sm leading-relaxed text-slate-600">{r}
                    {ENLACES_PREGUNTAS[p] && <> <Link href={ENLACES_PREGUNTAS[p][0]} className="font-semibold text-turquesa-700 underline">{ENLACES_PREGUNTAS[p][1]}</Link></>}</p>
                </details>
              ))}
            </div>
          </div>
        </section>

        {/* Informes */}
        <section id="informes" className="scroll-mt-20 border-t border-crema-300 bg-white">
          <div className="mx-auto grid max-w-6xl items-start gap-10 px-5 py-20 lg:grid-cols-[1fr_1.15fr]">
            <div className="s-revelar-lado">
              <span className="rounded-full bg-turquesa-50 px-3 py-1 text-xs font-bold uppercase tracking-wider text-turquesa-700">Informes y suscripción</span>
              <h2 className="mt-4 font-marca text-3xl font-extrabold leading-tight text-marino sm:text-4xl">Hablemos de tu despacho</h2>
              <p className="mt-3 text-slate-600">Cuéntanos qué casos llevas y cómo trabajas hoy. Agendamos una demostración con tus casos de pensión o te respondemos lo que necesites para empezar.</p>
              <p className="mt-3 rounded-xl bg-turquesa-50 px-4 py-3 text-sm font-semibold text-marino">{FUNDADOR} <Link href={CONTRATAR} className="text-turquesa-700 underline">Ver planes</Link></p>
              {whatsapp && (
                <a href={`https://wa.me/${whatsapp}?text=${encodeURIComponent("Hola, me interesa conocer Nomira.")}`} target="_blank" rel="noopener noreferrer"
                  className="mt-6 inline-flex items-center gap-2 rounded-xl border border-[#25D366]/40 bg-[#25D366]/10 px-4 py-2.5 text-sm font-semibold text-[#128C4B] transition hover:bg-[#25D366]/20">
                  ¿Prefieres WhatsApp? Escríbenos directo →</a>
              )}
              <p className="mt-6 text-sm text-slate-500">¿Ya eres cliente? <Link href="/login" className="font-semibold text-turquesa-700 hover:underline">Inicia sesión aquí</Link>.</p>
            </div>
            <div style={d(150)} className="s-revelar"><FormularioInformes /></div>
          </div>
        </section>

      </main>


      <footer className="bg-marino-900 text-white/60">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-8 text-sm">
          <div className="flex items-center gap-3"><Logo oscuro /><span className="hidden text-white/40 sm:inline">Todo su despacho, en claro</span></div>
          <nav className="flex flex-wrap gap-5" aria-label="Pie de página">
            <a href="#pensiones" className="hover:text-white">Pensiones</a>
            <a href="#preguntas" className="hover:text-white">Preguntas</a>
            <a href="#informes" className="hover:text-white">Informes</a>
            <Link href="/empresas" className="hover:text-white">Para empresas</Link>
            <Link href="/precios" className="hover:text-white">Precios</Link>
            <Link href="/descargar" className="hover:text-white">App para celular</Link>
            <Link href="/conector-claude" className="hover:text-white">Nomira en Claude</Link>
            <Link href="/guias" className="hover:text-white">Guías</Link>
            <Link href="/empleos" className="hover:text-white">Empleos</Link>
            <Link href="/aliados" className="hover:text-white">Aliados</Link>
            <Link href="/calculadora-finiquito" className="hover:text-white">Calculadora de finiquito</Link>
            <Link href="/calculadora-jornada" className="hover:text-white">Calculadora de 46 horas</Link>
            <Link href="/calculadora-aguinaldo" className="hover:text-white">Calculadora de aguinaldo</Link>
            <Link href="/calculadora-sueldo-neto" className="hover:text-white">Calculadora de sueldo neto</Link>
            <Link href="/calculadora-pension-imss" className="hover:text-white">Simulador de pensión IMSS</Link>
            <Link href="/mi-pension" className="hover:text-white">Pensionados ISSEMYM</Link>
            <Link href="/login" className="hover:text-white">Iniciar sesión</Link>
          </nav>
          <div className="w-full sm:w-auto"><RedesSociales claro /></div>
          <div className="w-full text-xs sm:w-auto"><EnlacesLegales claro /></div>
          <p className="w-full text-xs text-white/40 sm:w-auto">© {new Date().getFullYear()} Nomira · Desarrollado por IMA</p>
        </div>
      </footer>

      {whatsapp && <BotonWhatsApp numero={whatsapp} />}
    </div>
  );
}
