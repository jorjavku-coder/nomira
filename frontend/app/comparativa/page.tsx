import type { Metadata } from "next";
import Link from "next/link";
import Encabezado from "@/components/EncabezadoGuias";
import { CONTRATAR, TEXTO_CONTRATAR } from "@/lib/cta";

export const metadata: Metadata = {
  title: "Nomira vs. MiDespacho vs. LemonTech: comparación honesta — Nomira",
  description: "Precios y funciones de Nomira, MiDespacho y LemonTech para despachos en México, con fuentes y fecha de revisión. Incluye en qué nos ganan.",
  alternates: { canonical: "/comparativa" },
  openGraph: { title: "Comparación de software para despachos en México", type: "website", locale: "es_MX", siteName: "Nomira" },
};

/** Datos públicos revisados en las páginas oficiales de cada empresa. Al cambiar algo, actualizar REVISADO y las cifras. */
const REVISADO = "14 de diciembre de 2026";
const MIDESPACHO_MES = 399;  // por usuario al mes (plan Starter)
const MIDESPACHO_ANUAL = 3599;  // por usuario al año (plan Pro anual)
const COSTOS: [string, number, number][] = [  // [equipo, usuarios, Nomira al mes]
  ["Abogado independiente", 1, 279],
  ["Despacho de 5 abogados", 5, 1090],
  ["Despacho de 12 abogados", 12, 2390],
  ["Despacho de 40 abogados", 40, 5000],
];
const pesos = (n: number) => "$" + Math.round(n).toLocaleString("es-MX");

type Celda = string | true | false;
const FUNCIONES: [string, Celda, Celda, Celda][] = [
  ["Cómo cobra", "Por despacho (incluye usuarios)", "Por usuario", "Cotización (agendar demo)"],
  ["Precio publicado", true, true, false],
  ["Prueba gratis", "Sí, sin tarjeta", "15 días", "Demo con asesor"],
  ["Asuntos, plazos y audiencias", true, true, true],
  ["Portal para que el cliente vea su asunto", true, true, "No lo vimos publicado"],
  ["Registro de horas que pasa al cobro", true, true, true],
  ["Cobranza, recibos y ligas de pago", true, true, true],
  ["Facturas", "CFDI 4.0 con su cuenta de Facturapi", "Sí (no dice si timbra CFDI)", "Sí, en LemonSuite"],
  ["IA que cita tesis con su fuente", "Sí (Semanario Judicial)", "Sí (Amparo IA: CJF y SCJN)", "Asistente LIA (gestión)"],
  ["Revisión automática de tribunales", "TRIJAEM (Edomex), expedientes federales y correo de avisos", "Dice registrar acuerdos automáticamente", "Más de 100 portales (incluye CDMX y Edomex)"],
  ["Calculadoras laborales (finiquito, aguinaldo, sueldo neto) y AFORE", true, "No lo vimos publicado", "No lo vimos publicado"],
  ["Conexión con Google Calendar", "Calendario para Google u Outlook", true, "No lo vimos publicado"],
  ["Certificación ISO 27001", false, "En proceso", true],
  ["Pensado para", "Independientes y despachos chicos y medianos; fuerte en laboral y pensiones", "Despachos de todo tamaño", "Empresas y despachos con 50 juicios o más"],
];

function Valor({ v }: { v: Celda }) {
  if (v === true) return <span className="font-bold text-emerald-700">✓ Sí</span>;
  if (v === false) return <span className="text-slate-400">No</span>;
  return <span>{v}</span>;
}

export default function Comparativa() {
  return (
    <div className="min-h-screen bg-crema">
      <Encabezado />
      <main className="mx-auto max-w-5xl px-5 pb-16 pt-6">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Comparación honesta</p>
        <h1 className="mt-1 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Nomira, MiDespacho y LemonTech</h1>
        <p className="mt-2 max-w-3xl text-slate-600">Los tres sirven a despachos en México. Aquí está lo que cada uno publica, incluido en qué nos ganan,
          para que elija con datos. Revisado el {REVISADO} en sus páginas oficiales.</p>

        <h2 className="mt-10 font-marca text-2xl font-extrabold text-marino">¿Cuánto paga según el tamaño de su equipo?</h2>
        <p className="mt-1 text-sm text-slate-600">Nomira cobra por despacho: el plan ya incluye a sus abogados. MiDespacho cobra por cada usuario.</p>
        <div className="tarjeta mt-4 overflow-x-auto">
          <table className="w-full min-w-[36rem] text-sm">
            <thead className="bg-crema/60 text-left text-xs uppercase text-slate-500"><tr>
              <th className="px-4 py-3">Equipo</th><th className="px-4 py-3 text-right text-marino">Nomira al mes</th>
              <th className="px-4 py-3 text-right">MiDespacho mensual</th><th className="px-4 py-3 text-right">MiDespacho pagando el año</th></tr></thead>
            <tbody className="divide-y divide-crema-200">{COSTOS.map(([t, u, n]) => (
              <tr key={t}><td className="px-4 py-3 font-semibold text-marino">{t}</td>
                <td className="px-4 py-3 text-right font-extrabold text-turquesa-700">{pesos(n)}</td>
                <td className="px-4 py-3 text-right">{pesos(MIDESPACHO_MES * u)}</td>
                <td className="px-4 py-3 text-right">{pesos((MIDESPACHO_ANUAL * u) / 12)} <span className="text-xs text-slate-500">al mes</span></td></tr>))}</tbody>
          </table>
        </div>
        <p className="mt-2 text-xs text-slate-500">Nomira: precios en pesos más IVA; vigentes en <Link href="/precios" className="underline">nomirasoft.com/precios</Link>. MiDespacho: plan Starter de ${MIDESPACHO_MES} por usuario al mes
          y plan Pro anual de ${MIDESPACHO_ANUAL.toLocaleString("es-MX")} por usuario al año, según midespacho.cloud; su página no dice si incluye IVA. LemonTech no publica precios.
          Para un abogado solo que paga el año por adelantado, MiDespacho cuesta casi lo mismo que Nomira.</p>

        <h2 className="mt-12 font-marca text-2xl font-extrabold text-marino">Funciones</h2>
        <div className="tarjeta mt-4 overflow-x-auto">
          <table className="w-full min-w-[44rem] text-sm">
            <thead className="bg-crema/60 text-left text-xs uppercase text-slate-500"><tr>
              <th className="px-4 py-3"> </th><th className="px-4 py-3 text-marino">Nomira</th><th className="px-4 py-3">MiDespacho</th><th className="px-4 py-3">LemonTech</th></tr></thead>
            <tbody className="divide-y divide-crema-200">{FUNCIONES.map(([t, a, b, c]) => (
              <tr key={t} className="align-top"><td className="px-4 py-3 font-semibold text-marino">{t}</td>
                <td className="bg-turquesa-50/40 px-4 py-3"><Valor v={a} /></td><td className="px-4 py-3"><Valor v={b} /></td><td className="px-4 py-3"><Valor v={c} /></td></tr>))}</tbody>
          </table>
        </div>

        <div className="mt-10 grid gap-4 md:grid-cols-3">
          <div className="tarjeta p-5"><h3 className="font-bold text-marino">Le conviene Nomira si…</h3>
            <p className="mt-1 text-sm text-slate-600">Lleva laboral, pensiones o AFORE; trabaja en el Estado de México; o tiene 5 abogados o más y no quiere pagar por cada uno.</p></div>
          <div className="tarjeta p-5"><h3 className="font-bold text-marino">Le conviene MiDespacho si…</h3>
            <p className="mt-1 text-sm text-slate-600">Quiere una prueba larga de 15 días, trabaja solo y paga el año por adelantado, o necesita su integración con Google Calendar.</p></div>
          <div className="tarjeta p-5"><h3 className="font-bold text-marino">Le conviene LemonTech si…</h3>
            <p className="mt-1 text-sm text-slate-600">Es una empresa o un despacho grande con cientos de juicios en varios estados y necesita revisar muchos portales judiciales.</p></div>
        </div>

        <p className="mt-8 text-xs text-slate-500">Fuentes: midespacho.cloud y lemontech.com (páginas de inicio, precios y CaseTracking), revisadas el {REVISADO}.
          «No lo vimos publicado» significa que no aparece en su página, no que no lo tengan. MiDespacho y LemonTech son marcas de sus dueños; Nomira no está afiliada a ellas.
          ¿Algo cambió o está mal? Escríbanos desde <Link href="/#informes" className="underline">el formulario de contacto</Link> y lo corregimos.</p>
        <div className="mt-6 flex flex-wrap gap-3"><Link href={CONTRATAR} className="btn-turquesa">{TEXTO_CONTRATAR}</Link>
          <Link href="/seguridad" className="btn-sec">Seguridad</Link></div>
      </main>
    </div>
  );
}
