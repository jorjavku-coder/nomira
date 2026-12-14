import type { Metadata } from "next";
import Link from "next/link";
import JsonLd from "@/components/JsonLd";
import Encabezado from "@/components/EncabezadoGuias";
import { CONTRATAR, DEMO, TEXTO_CONTRATAR, TEXTO_DEMO } from "@/lib/cta";
import { pedirMaterias } from "@/lib/materiasPublicas";
import { BASE, grafo, migas } from "@/lib/seo";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Software jurídico por materia: laboral, familiar, civil, mercantil y amparo — Nomira",
  description: "Nomira se enfoca en las materias con más asuntos en México: laboral (con pensiones), familiar, civil, mercantil y amparo. Cada una con sus herramientas, procedimientos de referencia y plazos legales.",
  alternates: { canonical: "/materias" },
  openGraph: { title: "Nomira por materia jurídica", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default async function Materias() {
  const d = await pedirMaterias();
  const lista: any[] = d?.materias || [];
  const principales = lista.filter((x) => x.destacada), otras = lista.filter((x) => !x.destacada);
  return (
    <div className="min-h-screen bg-crema">
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Materias", "/materias"]]), { "@type": "CollectionPage", name: "Nomira por materia jurídica", url: `${BASE}/materias` })} />
      <Encabezado />
      <main className="mx-auto max-w-6xl px-5 pb-16 pt-6">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Nomira por materia</p>
        <h1 className="mt-1 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Las materias con más asuntos en México</h1>
        <p className="mt-2 max-w-3xl text-slate-600">En 2024, 4 de cada 10 asuntos que entraron a los juzgados de los estados fueron de familiar, casi 3 de civil y 2 de mercantil; laboral sumó más de 480 mil conciliaciones en 2025, y el amparo se usa en todas. Nomira se enfoca en ellas: cada una reúne sus asuntos, procedimientos con etapas, plazos legales y las herramientas que la sirven.</p>
        <p className="mt-1 text-xs text-slate-500">Fuente: INEGI, Censo Nacional de Impartición de Justicia Estatal 2025 y Estadísticas sobre Relaciones Laborales de Jurisdicción Local 2025.</p>
        <div className="mt-4 flex flex-wrap gap-3"><Link href={CONTRATAR} className="btn-turquesa">{TEXTO_CONTRATAR}</Link><Link href={DEMO} className="btn-sec">{TEXTO_DEMO}</Link></div>
        {!d && <p className="mt-8 text-slate-500">Por ahora no pudimos cargar las materias. Intente de nuevo en un momento.</p>}
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {principales.map((x) => (
            <Link key={x.clave} href={`/materias/${x.clave}`} className="tarjeta flex flex-col p-5 transition hover:-translate-y-0.5">
              <h2 className="font-marca text-xl font-extrabold text-marino">{x.nombre}</h2>
              <p className="mt-1 text-sm text-slate-600">{x.descripcion}</p>
              <p className="mt-auto pt-3 text-xs font-semibold text-turquesa-700">{[x.procedimientos && `${x.procedimientos} ${x.procedimientos === 1 ? "procedimiento" : "procedimientos"}`, x.plazos && `${x.plazos} ${x.plazos === 1 ? "plazo legal" : "plazos legales"}`].filter(Boolean).join(" · ") || "Asuntos, plazos y portal del cliente"} →</p>
            </Link>))}
        </div>
        {otras.length > 0 && <details className="mt-8 text-sm text-slate-600"><summary className="cursor-pointer font-semibold text-turquesa-700">Más materias ({otras.length})</summary>
          <p className="mt-2">{otras.map((x, i) => <span key={x.clave}>{i ? " · " : ""}<Link href={`/materias/${x.clave}`} className="underline">{x.nombre}</Link></span>)}</p></details>}
      </main>
    </div>
  );
}
