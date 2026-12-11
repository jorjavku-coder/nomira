import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import JsonLd from "@/components/JsonLd";
import Encabezado from "@/components/EncabezadoGuias";
import { CONTRATAR, DEMO, FUNDADOR, TEXTO_CONTRATAR, TEXTO_DEMO } from "@/lib/cta";
import { DIAS, pedirMaterias } from "@/lib/materiasPublicas";
import { BASE, grafo, migas } from "@/lib/seo";

export const revalidate = 3600;

export async function generateMetadata({ params }: { params: Promise<{ clave: string }> }): Promise<Metadata> {
  const { clave } = await params;
  const d = await pedirMaterias(`/${clave}`);
  if (!d || d.noExiste) return { title: "Materia — Nomira", robots: { index: false } };
  return {
    title: `Software para abogados en materia ${d.nombre.toLowerCase()} en México — Nomira`,
    description: `${d.descripcion} Procedimientos con etapas, plazos legales con fundamento y herramientas para despachos de ${d.nombre.toLowerCase()}.`,
    alternates: { canonical: `/materias/${clave}` },
  };
}

export default async function MateriaPublica({ params }: { params: Promise<{ clave: string }> }) {
  const { clave } = await params;
  const d = await pedirMaterias(`/${clave}`);
  if (d?.noExiste) notFound();
  if (!d) return <div className="min-h-screen bg-crema"><Encabezado /><p className="mx-auto max-w-3xl p-10 text-slate-600">No pudimos cargar esta materia. Intente de nuevo en un momento.</p></div>;
  return (
    <div className="min-h-screen bg-crema">
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Materias", "/materias"], [d.nombre, `/materias/${clave}`]]), { "@type": "WebPage", name: `Nomira para ${d.nombre}`, url: `${BASE}/materias/${clave}` })} />
      <Encabezado />
      <main className="mx-auto max-w-5xl px-5 pb-16 pt-6">
        <Link href="/materias" className="text-sm font-semibold text-turquesa-700">← Todas las materias</Link>
        <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Nomira para {d.nombre.toLowerCase()}</h1>
        <p className="mt-2 max-w-3xl text-lg text-slate-600">{d.descripcion}</p>
        <div className="mt-4 flex flex-wrap gap-3"><Link href={CONTRATAR} className="btn-turquesa">{TEXTO_CONTRATAR}</Link><Link href={DEMO} className="btn-sec">{TEXTO_DEMO}</Link></div>
        <p className="mt-3 text-sm font-semibold text-marino">{FUNDADOR}</p>

        <section className="mt-10" aria-labelledby="t-her">
          <h2 id="t-her" className="text-xl font-bold text-marino">Herramientas para {d.nombre.toLowerCase()}</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {d.modulos.map((x: any) => <div key={x.clave} className="tarjeta p-4"><b className="text-marino">{x.nombre}</b><p className="mt-1 text-sm text-slate-600">{x.descripcion}</p></div>)}
            <div className="tarjeta p-4"><b className="text-marino">Incluido en todos los planes</b><p className="mt-1 text-sm text-slate-600">{d.core.map((x: any) => x.nombre).join(", ")}; clientes y cobranza, tesis y asistente IA.</p></div>
          </div>
        </section>

        {d.procedimientos.length > 0 && <section className="mt-10" aria-labelledby="t-proc">
          <h2 id="t-proc" className="text-xl font-bold text-marino">Procedimientos con sus etapas</h2>
          <p className="mt-1 text-sm text-slate-500">Modelos de referencia de leyes federales y nacionales. En Nomira cada etapa con plazo se calcula en días hábiles con el calendario del tribunal.</p>
          <div className="mt-3 space-y-3">{d.procedimientos.map((p: any) => (
            <div key={p.clave} className="tarjeta p-5"><h3 className="font-bold text-marino">{p.nombre}</h3><p className="text-xs text-slate-500">{p.fundamento}</p>
              <ol className="mt-3 flex flex-wrap gap-2 text-sm">{p.etapas.map((e: any, i: number) => (
                <li key={i} className={`rounded-full px-3 py-1 ${e.plazo ? "bg-turquesa-50 font-semibold text-marino" : "bg-crema-200 text-slate-700"}`}>{i + 1}. {e.nombre}{e.plazo ? ` · ${e.plazo.dias} ${DIAS[e.plazo.tipo_dias]}` : ""}</li>))}</ol></div>))}</div>
        </section>}

        {d.plazos.length > 0 && <section className="mt-10" aria-labelledby="t-plazos">
          <h2 id="t-plazos" className="text-xl font-bold text-marino">Plazos legales que Nomira calcula</h2>
          <div className="tarjeta mt-3 overflow-x-auto"><table className="tabla"><thead><tr><th>Plazo</th><th>Término</th><th>Fundamento</th></tr></thead>
            <tbody>{d.plazos.map((p: any) => <tr key={p.clave}><td>{p.nombre}</td><td className="whitespace-nowrap font-semibold">{p.dias} {DIAS[p.tipo_dias]}</td><td className="text-sm text-slate-600">{p.fundamento}</td></tr>)}</tbody></table></div>
        </section>}

        <section className="mt-12 rounded-2xl bg-marino-900 p-8 text-white">
          <h2 className="font-marca text-2xl font-extrabold">Organice su práctica de {d.nombre.toLowerCase()} en Nomira</h2>
          <p className="mt-2 text-white/75">Desde $249 al mes más IVA. Elija sus materias sin costo extra.</p>
          <div className="mt-5 flex flex-wrap gap-3"><Link href={CONTRATAR} className="btn-turquesa">{TEXTO_CONTRATAR}</Link><Link href={DEMO} className="rounded-xl border border-white/25 px-5 py-2.5 font-semibold text-white hover:bg-white/10">{TEXTO_DEMO}</Link></div>
        </section>
      </main>
    </div>
  );
}
