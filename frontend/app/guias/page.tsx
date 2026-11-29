import type { Metadata } from "next";
import Link from "next/link";
import JsonLd from "@/components/JsonLd";
import Encabezado from "@/components/EncabezadoGuias";
import { GUIAS } from "@/lib/guias";
import { BASE, grafo, migas } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Guías para abogados en México — Nomira",
  description: "Guías prácticas para despachos: cómo calcular finiquitos y liquidaciones, contar plazos en días hábiles, elegir software jurídico y atender mejor a sus clientes.",
  alternates: { canonical: "/guias" },
  openGraph: { title: "Guías para abogados en México — Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default function Guias() {
  return (
    <div className="min-h-screen bg-crema">
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Guías", "/guias"]]), { "@type": "CollectionPage", name: "Guías para abogados", url: `${BASE}/guias`,
        hasPart: GUIAS.map((g) => ({ "@type": "Article", headline: g.titulo, url: `${BASE}/guias/${g.slug}` })) })} />
      <Encabezado />
      <main className="mx-auto max-w-4xl px-5 pb-16 pt-6">
        <h1 className="font-marca text-3xl font-extrabold text-marino sm:text-4xl">Guías para abogados en México</h1>
        <p className="mt-2 text-slate-600">Explicaciones prácticas con el artículo de la ley que las respalda.</p>
        <ul className="mt-8 grid gap-4 sm:grid-cols-2">{GUIAS.map((g) => (
          <li key={g.slug}><Link href={`/guias/${g.slug}`} className="tarjeta block h-full p-6 transition hover:-translate-y-0.5">
            <h2 className="text-lg font-bold text-marino">{g.titulo}</h2><p className="mt-2 text-sm text-slate-600">{g.resumen}</p>
            <span className="mt-3 inline-block text-sm font-semibold text-turquesa-700">Leer guía →</span></Link></li>))}</ul>
      </main>
    </div>
  );
}
