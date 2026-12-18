import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import JsonLd from "@/components/JsonLd";
import { GUIAS } from "@/lib/guias";
import { BASE, faq, grafo, migas } from "@/lib/seo";
import Encabezado from "@/components/EncabezadoGuias";
import PrecioDesde from "@/components/PrecioDesde";

export function generateStaticParams() {
  return GUIAS.map((g) => ({ slug: g.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const g = GUIAS.find((x) => x.slug === slug);
  if (!g) return {};
  return { title: `${g.titulo} — Nomira`, description: g.descripcion, alternates: { canonical: `/guias/${g.slug}` },
    openGraph: { title: g.titulo, description: g.descripcion, type: "article", locale: "es_MX", siteName: "Nomira" } };
}

export default async function Guia({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const g = GUIAS.find((x) => x.slug === slug);
  if (!g) notFound();
  const fecha = new Date(g.actualizado + "T12:00").toLocaleDateString("es-MX", { day: "numeric", month: "long", year: "numeric" });
  return (
    <div className="min-h-screen bg-crema">
      <JsonLd datos={grafo(
        migas([["Inicio", "/"], ["Guías", "/guias"], [g.titulo, `/guias/${g.slug}`]]),
        { "@type": "Article", headline: g.titulo, description: g.descripcion, inLanguage: "es-MX", dateModified: g.actualizado, datePublished: g.actualizado,
          mainEntityOfPage: `${BASE}/guias/${g.slug}`, author: { "@type": "Organization", name: "Nomira", url: BASE },
          publisher: { "@type": "Organization", name: "Nomira", logo: { "@type": "ImageObject", url: `${BASE}/app/icono-512.png` } } },
        faq(g.preguntas))} />
      <Encabezado />
      <main className="mx-auto max-w-3xl px-5 pb-16 pt-4">
        <nav aria-label="Ruta" className="text-sm text-slate-500"><Link href="/guias" className="hover:underline">Guías</Link> › <span>{g.titulo}</span></nav>
        <article className="tarjeta mt-4 p-6 sm:p-10">
          <h1 className="font-marca text-3xl font-extrabold leading-tight text-marino sm:text-4xl">{g.titulo}</h1>
          <p className="mt-2 text-sm text-slate-500">Actualizada el {fecha}</p>
          <p className="mt-4 text-lg text-slate-700">{g.descripcion}</p>
          {g.bloques.map((b) => (
            <section key={b.h} className="mt-8"><h2 className="text-xl font-bold text-marino">{b.h}</h2>
              {b.p?.map((t) => <p key={t} className="mt-3 leading-relaxed text-slate-700">{t}</p>)}
              {b.lista && <ul className="mt-3 list-disc space-y-2 pl-5 text-slate-700">{b.lista.map((t) => <li key={t}>{t}</li>)}</ul>}</section>))}
          <section className="mt-10"><h2 className="text-xl font-bold text-marino">Preguntas frecuentes</h2>
            <dl className="mt-3 space-y-4">{g.preguntas.map(([q, a]) => <div key={q}><dt className="font-semibold text-marino">{q}</dt><dd className="mt-1 text-slate-700">{a}</dd></div>)}</dl></section>
          <div className="mt-10 rounded-2xl bg-marino p-6 text-white"><p className="text-lg font-bold">Nomira: toda su práctica en un solo lugar</p>
            <p className="mt-1 text-sm text-white/75">Agenda con días hábiles, cálculos laborales, tesis, cobranza y portal para su cliente.<PrecioDesde prefijo=" Desde " sufijo=" al mes más IVA." /></p>
            <Link href={g.cta.href} className="btn-turquesa mt-4 inline-block">{g.cta.texto}</Link></div>
          <p className="mt-6 text-xs text-slate-500">Información general con fines prácticos; no sustituye la asesoría de un abogado sobre un caso concreto.</p>
        </article>
        <p className="mt-6 text-sm"><Link href="/guias" className="font-semibold text-turquesa-700 hover:underline">← Ver todas las guías</Link></p>
      </main>
    </div>
  );
}
