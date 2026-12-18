import type { Metadata } from "next";
import Link from "next/link";
import JsonLd from "@/components/JsonLd";
import Encabezado from "@/components/EncabezadoGuias";
import { REFORMAS, REVISADO } from "@/lib/reformas";
import { BASE, grafo, migas } from "@/lib/seo";
import { CONTRATAR, FUNDADOR, TEXTO_CONTRATAR } from "@/lib/cta";
import PrecioDesde from "@/components/PrecioDesde";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Novedades legales y reformas 2026 y 2027 para abogados en México — Nomira",
  description: "Lo que publica el Diario Oficial de la Federación ordenado por materia (laboral, civil, mercantil, fiscal, amparo, notarial) y las reformas clave de 2025, 2026 y 2027 para despachos y notarías.",
  alternates: { canonical: "/novedades-legales" },
  openGraph: { title: "Novedades legales para abogados en México — Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

async function datos(): Promise<any | null> {
  const api = process.env.API_INTERNAL_URL || "http://127.0.0.1:8000";
  try {
    const r = await fetch(`${api}/api/publico/novedades?dias=14`, { next: { revalidate: 3600 } });
    return r.ok ? await r.json() : null;
  } catch { return null; }
}

const fecha = (iso: string) => new Date(iso + "T12:00:00").toLocaleDateString("es-MX", { day: "numeric", month: "long", year: "numeric" });

export default async function NovedadesLegales() {
  const d = await datos();
  const porMateria: [string, any[]][] = d ? d.materias.map((x: any) => [x.nombre, d.publicaciones.filter((p: any) => p.materias.some((mm: any) => mm.clave === x.clave)).slice(0, 6)])
    .filter(([, l]: [string, any[]]) => l.length) : [];
  return (
    <div className="min-h-screen bg-crema">
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Novedades legales", "/novedades-legales"]]), { "@type": "CollectionPage", name: "Novedades legales para abogados en México", url: `${BASE}/novedades-legales` })} />
      <Encabezado />
      <main className="mx-auto max-w-5xl px-5 pb-16 pt-6">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">DOF y reformas por materia</p>
        <h1 className="mt-1 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Novedades legales para abogados en México</h1>
        <p className="mt-2 max-w-3xl text-slate-600">Las reformas que cambian el trabajo de despachos y notarías, y lo que el Diario Oficial de la Federación publicó en los últimos 14 días, ordenado por materia. Dentro de Nomira lo recibe filtrado por sus materias y también puede clasificar los periódicos oficiales de su estado.</p>

        <h2 className="mt-10 text-2xl font-extrabold text-marino">Reformas clave de 2025 y 2026</h2>
        <p className="text-sm text-slate-500">Revisado el {REVISADO}. Consulte siempre el texto oficial.</p>
        <div className="mt-4 grid gap-4 md:grid-cols-2">{REFORMAS.map((r) => (
          <article key={r.titulo} className="tarjeta flex flex-col p-5">
            <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">{r.materia}</p>
            <h3 className="mt-1 text-lg font-bold text-marino">{r.titulo}</h3>
            <p className="mt-2 text-sm text-slate-700">{r.que}</p>
            <p className="mt-3 rounded-xl bg-turquesa-50 p-3 text-sm text-marino"><b>En Nomira:</b> {r.nomira}</p>
            <div className="mt-auto flex flex-wrap items-center gap-1.5 pt-3">
              {r.modulos.map((x) => <span key={x} className="rounded-full border border-turquesa/25 px-2 py-0.5 text-[11px] font-semibold text-turquesa-700">{x}</span>)}
              <a href={r.fuente} target="_blank" rel="noopener noreferrer" className="ml-auto text-xs font-semibold text-slate-500 underline">Fuente oficial</a></div>
          </article>))}</div>

        <h2 className="mt-12 text-2xl font-extrabold text-marino">Publicado en el DOF, por materia</h2>
        <p className="text-sm text-slate-500">Leyes, decretos, reglamentos y acuerdos de los últimos 14 días. Clasificación automática y orientativa.</p>
        {!d && <p className="tarjeta mt-4 p-5 text-sm text-slate-500">Por ahora no se pudo leer el DOF. Vuelva en unos minutos.</p>}
        {d && porMateria.length === 0 && <p className="tarjeta mt-4 p-5 text-sm text-slate-500">Aún no hay publicaciones clasificadas en este periodo.</p>}
        <div className="mt-4 space-y-6">{porMateria.map(([materia, lista]) => (
          <section key={materia}><h3 className="font-bold text-marino">{materia}</h3>
            <ul className="mt-2 space-y-2">{lista.map((p: any) => (
              <li key={p.id} className="tarjeta p-4"><p className="text-xs text-slate-500">{fecha(p.fecha)}{p.organismo && ` · ${p.organismo}`}</p>
                <a href={p.url} target="_blank" rel="noopener noreferrer" className="font-semibold text-marino hover:text-turquesa-700 hover:underline">{p.titulo}</a></li>))}</ul></section>))}</div>

        <div className="mt-12 rounded-3xl bg-marino p-6 text-white sm:p-8">
          <h2 className="font-marca text-2xl font-extrabold">Reciba solo lo de sus materias, cada mañana</h2>
          <p className="mt-2 text-white/80">Nomira lee el DOF varias veces al día, lo ordena por materia y se lo manda por correo. Incluido en todos los planes<PrecioDesde prefijo=", desde " sufijo=" al mes más IVA" />.</p>
          <div className="mt-4 flex flex-wrap gap-3"><Link href={CONTRATAR} className="btn-turquesa">{TEXTO_CONTRATAR}</Link>
            <Link href="/precios" className="rounded-xl border border-white/30 px-4 py-2 font-semibold hover:bg-white/10">Ver precios</Link></div>
        </div>
      </main>
    </div>
  );
}
