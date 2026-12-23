import type { Metadata } from "next";
import Link from "next/link";
import Encabezado from "@/components/EncabezadoGuias";
import FormularioInformes from "@/components/FormularioInformes";
import PreciosEmpresa from "@/components/PreciosEmpresa";

export const metadata: Metadata = {
  title: "Nomira para empresas y pymes — Software legal hecho en México",
  description: "Calendario de cumplimiento (46 horas, NOM-035, REPSE, PTU, IMSS), contratos con firma electrónica, recursos humanos, finiquitos, juicios con plazos y asistente jurídico con IA. Precios públicos y solo pagas los módulos que usas.",
  alternates: { canonical: "/empresas" },
  openGraph: { title: "Nomira para empresas y pymes", description: "El área legal de tu empresa, en orden y con la ley mexicana al día.",
    type: "website", locale: "es_MX", siteName: "Nomira" },
};

/** Solo funciones que ya existen en Nomira y se pueden probar hoy. */
const HOY: [string, string, string][] = [
  ["📝", "Contratos y firma electrónica", "Redacta desde plantillas, manda a firmar por enlace y descarga el PDF con su constancia de firma."],
  ["🕘", "Asistencias (checador en el celular)", "Cada trabajador marca su entrada y salida desde su celular, como pide la ley desde 2027. Ves sus horas contra la jornada de 46 horas y cómo te irá con 40, y descargas el Excel para la STPS."],
  ["👥", "Recursos humanos y portal del empleado", "Expediente de cada trabajador, incidencias, avisos con acuse de lectura, documentos y recibos de nómina por periodo."],
  ["🧮", "Finiquitos y liquidaciones", "Calcula finiquitos y liquidaciones con la Ley Federal del Trabajo antes de negociar o firmar."],
  ["⚖️", "Juicios de la empresa", "Cada asunto con sus plazos en días hábiles, avisos en el celular y recordatorio diario de qué revisar en el SISE."],
  ["🤖", "Asistente con IA y novedades del DOF", "Te ayuda a redactar y analizar, y te resume los cambios legales del Diario Oficial. Solo cita tesis que existen en el Semanario Judicial."],
];

/** En desarrollo: se dice claro que todavía no están disponibles, sin fechas prometidas. */
const PRONTO: [string, string][] = [
  ["Solicitudes al área legal", "Ventas, Compras o RH piden un contrato o una opinión desde un formulario, sin correos perdidos, y ves quién lo atiende y cuánto tarda."],
  ["Corporativo", "Tus sociedades, actas de asamblea y poderes en orden, con aviso antes de que venza un poder."],
  ["Aprobación y renovación de contratos", "Que el contrato pase por aprobación interna antes de firmarse y te avise cuándo renovarlo o darlo por terminado."],
];

/** Herramientas públicas que ya existen. */
const GRATIS: [string, string, string][] = [
  ["/calculadora-jornada", "¿Cumples con las 46 horas?", "Revisa tus horarios contra la jornada de 2027 a 2030 y cuánto te costarían las horas extra."],
  ["/calculadora-finiquito", "Calculadora de finiquito", "Cuánto le toca a un trabajador que se va, con la Ley Federal del Trabajo."],
  ["/calculadora-aguinaldo", "Calculadora de aguinaldo", "El aguinaldo de cada trabajador, completo o proporcional."],
  ["/calculadora-sueldo-neto", "Sueldo neto", "Cuánto recibe en mano un trabajador después de ISR e IMSS."],
];

const PERFILES: [string, string][] = [
  ["Pyme sin abogado interno", "Ten contratos, personal y obligaciones en orden, y comparte lo necesario con tu despacho externo."],
  ["Empresa con área legal", "Tu equipo legal con sus juicios, contratos y plazos en un solo lugar, sin hojas de Excel."],
  ["Despacho que atiende empresas", "Lleva a tus clientes corporativos con los mismos módulos y dales su portal para ver cómo va lo suyo."],
];

const RAZONES: [string, string][] = [
  ["Precios a la vista", "Ves cuánto cuesta antes de hablar con nadie. No necesitas agendar una demo para saberlo."],
  ["Un precio según tu tamaño", "Tres planes según tus trabajadores, con todo incluido. Si creces, cambias de plan sin perder nada."],
  ["Legal y RH en un solo lugar", "Contratos, personal, finiquitos y juicios conectados, en vez de un sistema para cada cosa."],
  ["Hecho en México", "Pensado para la ley mexicana: LFT, IMSS, SISE, DOF y la ley de datos personales vigente."],
];

export default function Empresas() {
  return (
    <div className="min-h-screen bg-crema">
      <Encabezado />
      <main className="mx-auto max-w-5xl px-5 pb-16 pt-6">
        {/* Portada */}
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Nomira para empresas y pymes</p>
        <h1 className="mt-1 max-w-3xl font-marca text-3xl font-extrabold text-marino sm:text-5xl">El área legal de tu empresa, en orden</h1>
        <p className="mt-3 max-w-3xl text-lg text-slate-600">Contratos, personal, juicios y obligaciones en un solo lugar, con la ley mexicana al día. Sin instalar nada y sin contratos forzosos.</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/login?registro=1&tipo=empresa" className="btn-turquesa px-5 py-3">Crear la cuenta de mi empresa</Link>
          <Link href="/precios?para=empresa" className="btn-sec px-5 py-3">Ver precios para empresas</Link>
        </div>
        <p className="mt-3 text-sm text-slate-500">¿Prefieres que te expliquemos? <a href="#informes" className="font-semibold text-turquesa-700 underline">Pide informes</a>.</p>

        {/* Lo que viene */}
        <div className="tarjeta mt-10 flex flex-wrap items-center justify-between gap-4 border-l-4 border-l-turquesa p-5">
          <div className="max-w-2xl">
            <p className="font-bold text-marino">El 1 de enero de 2027 la jornada máxima baja a 46 horas y el registro electrónico de asistencia es obligatorio</p>
            <p className="mt-1 text-sm text-slate-600">Seguirá bajando dos horas cada año hasta 40 en 2030, sin bajar sueldos. Nomira te da el checador en el celular y te dice si tus horarios cumplen.</p>
          </div>
          <Link href="/calculadora-jornada" className="btn-turquesa px-4 py-2 text-sm">Revisar mis horarios</Link>
        </div>

        {/* Hoy */}
        <section className="mt-14" aria-labelledby="hoy">
          <h2 id="hoy" className="font-marca text-2xl font-extrabold text-marino">Lo que ya puedes usar hoy</h2>
          <div className="tarjeta mt-5 grid gap-4 border-l-4 border-l-turquesa p-6 sm:grid-cols-[auto_1fr]">
            <p className="text-4xl" aria-hidden>📅</p>
            <div>
              <span className="inline-block rounded-full bg-turquesa/15 px-2.5 py-0.5 text-xs font-bold text-turquesa-700">Nuevo</span>
              <h3 className="mt-1 text-lg font-bold text-marino">Calendario de cumplimiento</h3>
              <p className="mt-1 text-sm text-slate-600">Con unos cuantos datos de tu empresa arma tus fechas y te avisa al celular antes de que venzan: jornada de 46 horas y registro electrónico, aguinaldo, PTU, prima de riesgo del IMSS, ICSOE y SISUB, renovación del REPSE, NOM-035 y comisión de seguridad e higiene. Cada obligación trae su fundamento y guardas ahí la evidencia de que cumpliste.</p>
            </div>
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {HOY.map(([i, t, d]) => (
              <div key={t} className="tarjeta p-5">
                <p className="text-2xl" aria-hidden>{i}</p>
                <h3 className="mt-2 font-bold text-marino">{t}</h3>
                <p className="mt-1 text-sm text-slate-600">{d}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Próximamente */}
        <section className="mt-14" aria-labelledby="pronto">
          <h2 id="pronto" className="font-marca text-2xl font-extrabold text-marino">Lo que estamos construyendo</h2>
          <p className="mt-1 text-slate-600">Todavía no están disponibles. Si te interesan, pídelos en el formulario y te avisamos primero.</p>
          <div className="mt-5 grid gap-4 sm:grid-cols-3">
            {PRONTO.map(([t, d]) => (
              <div key={t} className="tarjeta border-dashed p-5">
                <span className="inline-block rounded-full bg-turquesa/15 px-2.5 py-0.5 text-xs font-bold text-turquesa-700">Próximamente</span>
                <h3 className="mt-2 font-bold text-marino">{t}</h3>
                <p className="mt-1 text-sm text-slate-600">{d}</p>
              </div>
            ))}
          </div>
        </section>

        <PreciosEmpresa />

        {/* Gratis */}
        <section className="mt-14" aria-labelledby="gratis">
          <h2 id="gratis" className="font-marca text-2xl font-extrabold text-marino">Herramientas gratis para tu empresa</h2>
          <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {GRATIS.map(([h, t, d]) => (
              <Link key={h} href={h} className="tarjeta block p-5 transition hover:-translate-y-0.5 hover:shadow-md">
                <h3 className="font-bold text-marino">{t} →</h3>
                <p className="mt-1 text-sm text-slate-600">{d}</p>
              </Link>
            ))}
          </div>
        </section>

        {/* Para quién */}
        <section className="mt-14" aria-labelledby="quien">
          <h2 id="quien" className="font-marca text-2xl font-extrabold text-marino">¿Para quién es?</h2>
          <div className="mt-5 grid gap-4 sm:grid-cols-3">
            {PERFILES.map(([t, d]) => <div key={t} className="tarjeta p-5"><h3 className="font-bold text-marino">{t}</h3><p className="mt-1 text-sm text-slate-600">{d}</p></div>)}
          </div>
        </section>

        {/* Por qué */}
        <section className="mt-14" aria-labelledby="porque">
          <h2 id="porque" className="font-marca text-2xl font-extrabold text-marino">Por qué Nomira</h2>
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            {RAZONES.map(([t, d]) => <div key={t} className="tarjeta p-5"><h3 className="font-bold text-marino">✓ {t}</h3><p className="mt-1 text-sm text-slate-600">{d}</p></div>)}
          </div>
          <p className="mt-4 text-sm"><Link href="/seguridad" className="font-semibold text-turquesa-700 underline">Tu información es tuya: así la protegemos →</Link></p>
        </section>

        {/* Informes */}
        <section id="informes" className="mt-14 scroll-mt-20" aria-labelledby="form">
          <h2 id="form" className="font-marca text-2xl font-extrabold text-marino">Cuéntanos de tu empresa</h2>
          <p className="mt-1 text-slate-600">Te escribimos para ver qué módulos te sirven y cuánto te costaría.</p>
          <div className="mt-5"><FormularioInformes mensajeInicial="Me interesa Nomira para mi empresa." /></div>
        </section>
      </main>
    </div>
  );
}
