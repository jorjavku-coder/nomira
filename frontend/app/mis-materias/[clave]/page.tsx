"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { Aviso } from "@/components/ui";
import { api } from "@/lib/api";
import { SECCIONES } from "@/lib/modulos";

const DIAS: Record<string, string> = { habiles: "días hábiles", naturales: "días naturales", horas: "horas" };
const enlaceModulo = (k: string) => SECCIONES.find((s) => s.clave === k || s.requiere === k)?.href;

/** Una materia del despacho: sus asuntos, sus herramientas (módulos), sus procedimientos y sus plazos legales. */
export default function Materia() {
  const { clave } = useParams<{ clave: string }>();
  const [d, setD] = useState<any>(null);
  const [error, setError] = useState("");
  const [abierto, setAbierto] = useState<string | null>(null);
  useEffect(() => { api.get(`/materias/${clave}`).then(setD).catch((e) => setError(e.message)); }, [clave]);
  return (
    <Shell>
      <Link href="/mis-materias" className="text-sm font-semibold text-turquesa-700">← Mis materias</Link>
      <Aviso>{error}</Aviso>
      {d && <>
        <h1 className="mt-1 text-3xl font-extrabold text-marino">{d.nombre}</h1>
        <p className="mb-5 mt-1 max-w-3xl text-slate-600">{d.descripcion}</p>
        <div className="grid gap-4 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
          <div className="space-y-4">
            <section className="tarjeta p-5" aria-labelledby="t-asuntos">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h2 id="t-asuntos" className="font-bold text-marino">Asuntos activos de {d.nombre.toLowerCase()} ({d.asuntos.length})</h2>
                {d.agenda_activa && <Link href={`/agenda/asuntos?nuevo=1&materia=${d.clave}`} className="btn-sec text-sm">+ Nuevo asunto</Link>}
              </div>
              {d.asuntos.length === 0 ? <p className="text-sm text-slate-500">Todavía no hay asuntos de esta materia. Al crear un asunto, elija «{d.nombre}» como materia.</p>
                : <ul className="divide-y divide-crema-300">{d.asuntos.map((a: any) => (
                  <li key={a.id} className="py-2"><Link href={`/agenda/asuntos/${a.id}`} className="font-semibold text-marino hover:underline">{a.titulo}</Link>
                    <div className="text-xs text-slate-500">{[a.numero, a.tribunal].filter(Boolean).join(" · ")}</div></li>))}</ul>}
            </section>
            <section className="tarjeta p-5" aria-labelledby="t-proc">
              <h2 id="t-proc" className="font-bold text-marino">Procedimientos</h2>
              <p className="mb-3 text-xs text-slate-500">Modelos de referencia con sus etapas. Los plazos se calculan en «Asuntos y plazos». Verifique siempre el texto vigente.</p>
              {d.procedimientos.length === 0 ? <p className="text-sm text-slate-500">Aún no hay procedimientos de referencia para esta materia; los procedimientos locales cambian por estado.</p>
                : d.procedimientos.map((p: any) => (
                  <div key={p.clave} className="mb-2 rounded-xl border border-crema-300">
                    <button className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left" aria-expanded={abierto === p.clave} onClick={() => setAbierto(abierto === p.clave ? null : p.clave)}>
                      <span><b className="text-marino">{p.nombre}</b><span className="block text-xs text-slate-500">{p.fundamento}</span></span>
                      <span className="text-slate-400">{abierto === p.clave ? "▲" : "▼"}</span></button>
                    {abierto === p.clave && <ol className="space-y-1.5 border-t border-crema-300 px-4 py-3 text-sm">{p.etapas.map((e: any, i: number) => (
                      <li key={i} className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-crema-200 text-xs font-bold text-marino">{i + 1}</span>
                        <span>{e.nombre}{e.plazo && <span className="block text-xs text-turquesa-700">Plazo: {e.plazo.dias} {DIAS[e.plazo.tipo_dias]} · {e.plazo.fundamento}</span>}</span></li>))}</ol>}
                  </div>))}
            </section>
          </div>
          <div className="space-y-4">
            <section className="tarjeta p-5" aria-labelledby="t-mods">
              <h2 id="t-mods" className="mb-2 font-bold text-marino">Herramientas de esta materia</h2>
              {d.modulos.length === 0 && <p className="text-sm text-slate-500">Esta materia usa las herramientas incluidas en todos los planes.</p>}
              <ul className="space-y-2">{d.modulos.map((x: any) => (
                <li key={x.clave} className="flex items-start justify-between gap-3 rounded-xl border border-crema-300 p-3">
                  <span><b className="text-sm text-marino">{x.nombre}</b><span className="block text-xs text-slate-500">{x.descripcion}</span></span>
                  {x.activo ? (enlaceModulo(x.clave) ? <Link href={enlaceModulo(x.clave)!} className="shrink-0 text-xs font-semibold text-turquesa-700 underline">Abrir</Link> : <span className="shrink-0 text-xs font-semibold text-emerald-700">Activa</span>)
                    : <Link href="/organizacion#modulos" className="shrink-0 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">Agregar</Link>}
                </li>))}</ul>
              <p className="mt-3 text-xs text-slate-500">Incluidas en todos los planes: {d.core.map((x: any) => x.nombre).join(", ")}.</p>
            </section>
            <section className="tarjeta p-5" aria-labelledby="t-plazos">
              <h2 id="t-plazos" className="mb-2 font-bold text-marino">Plazos legales frecuentes</h2>
              {d.plazos.length === 0 ? <p className="text-sm text-slate-500">Esta materia depende de códigos locales; capture sus plazos frecuentes en «Asuntos y plazos».</p>
                : <ul className="space-y-1.5 text-sm">{d.plazos.map((p: any) => (
                  <li key={p.clave} className="flex justify-between gap-3"><span>{p.nombre}<span className="block text-xs text-slate-500">{p.fundamento}</span></span>
                    <b className="shrink-0 text-marino">{p.dias} {DIAS[p.tipo_dias]}</b></li>))}</ul>}
            </section>
          </div>
        </div>
      </>}
    </Shell>
  );
}
