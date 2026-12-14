"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { Aviso } from "@/components/ui";
import { api } from "@/lib/api";

/** Mis materias: el despacho elige las áreas que practica. Ordenan el menú y el inicio; no cuestan ni apagan módulos. */
export default function MisMaterias() {
  const [d, setD] = useState<any>(null);
  const [sel, setSel] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [guardando, setGuardando] = useState(false);
  useEffect(() => { api.get("/materias").then((r) => { setD(r); setSel(r.elegidas); }).catch((e) => setError(e.message)); }, []);
  const alternar = (k: string) => { setOk(""); setSel(sel.includes(k) ? sel.filter((x) => x !== k) : [...sel, k]); };
  async function guardar() {
    setGuardando(true); setError(""); setOk("");
    try {
      const r = await api.put("/materias", { materias: sel });
      setD({ ...d, elegidas: r.elegidas, sugeridas: false }); setOk("Listo. Sus materias ya aparecen en el menú.");
      window.dispatchEvent(new Event("nomira:materias"));
    } catch (e: any) { setError(e.message); } finally { setGuardando(false); }
  }
  const cambio = d && (d.sugeridas || sel.join() !== d.elegidas.join());
  const principales = d?.catalogo.filter((c: any) => c.destacada) || [];
  const otras = d?.catalogo.filter((c: any) => !c.destacada) || [];
  const tarjeta = (c: any) => {
    const on = sel.includes(c.clave);
    return (
      <button key={c.clave} type="button" onClick={() => d.puede_editar && alternar(c.clave)} aria-pressed={on} disabled={!d.puede_editar}
        className={`tarjeta flex h-full flex-col p-4 text-left transition ${on ? "ring-2 ring-turquesa" : "opacity-80 hover:opacity-100"}`}>
        <span className="flex items-start justify-between gap-2"><b className="text-marino">{c.nombre}</b>
          <span className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border text-xs ${on ? "border-turquesa bg-turquesa text-white" : "border-crema-300"}`}>{on ? "✓" : ""}</span></span>
        <span className="mt-1 text-xs text-slate-600">{c.descripcion}</span>
        <span className="mt-auto pt-2 text-[11px] text-slate-500">{[c.procedimientos && `${c.procedimientos} ${c.procedimientos === 1 ? "procedimiento" : "procedimientos"}`, c.plazos && `${c.plazos} ${c.plazos === 1 ? "plazo legal" : "plazos legales"}`, c.asuntos_activos && `${c.asuntos_activos} asuntos activos`].filter(Boolean).join(" · ") || "Asuntos y plazos del despacho"}</span>
      </button>);
  };
  return (
    <Shell>
      <h1 className="text-3xl font-extrabold text-marino">Mis materias</h1>
      <p className="mb-4 mt-1 max-w-3xl text-sm text-slate-600">
        Elija las materias que practica su despacho. Cada una reúne sus asuntos, sus herramientas, sus procedimientos y sus plazos legales.
        Elegir materias <b>no cuesta</b> ni apaga ningún módulo: solo ordena Nomira para usted.
      </p>
      <Aviso>{error}</Aviso>
      <Aviso tipo="ok">{ok}</Aviso>
      {d?.sugeridas && d.elegidas.length > 0 && <p className="mb-3 rounded-xl bg-turquesa-50 px-4 py-2 text-sm text-marino">Le marcamos las que ya usa según sus asuntos y módulos. Ajústelas y guarde.</p>}
      {d && !d.puede_editar && <p className="mb-3 text-sm text-slate-500">Solo un administrador del despacho puede cambiar las materias.</p>}
      {!d && !error && <p className="text-sm text-slate-500">Cargando…</p>}
      {d && <>
        <h2 className="mb-2 text-sm font-bold uppercase tracking-wider text-slate-500">Las materias con más asuntos en México</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">{principales.map(tarjeta)}</div>
        <details className="mt-6" open={otras.some((c: any) => sel.includes(c.clave))}>
          <summary className="cursor-pointer text-sm font-bold uppercase tracking-wider text-slate-500">Más materias ({otras.length})</summary>
          <div className="mt-2 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{otras.map(tarjeta)}</div></details>
        {d.puede_editar && <div className="sticky bottom-0 mt-4 flex flex-wrap items-center gap-3 rounded-t-xl border-t border-crema-300 bg-white/95 px-3 py-3 backdrop-blur">
          <button className="btn-primario" disabled={guardando || !cambio} onClick={guardar}>{guardando ? "Guardando…" : cambio ? `Guardar ${sel.length} ${sel.length === 1 ? "materia" : "materias"}` : "Guardado ✓"}</button>
          {sel.length > 0 && <span className="text-sm text-slate-600">El orden en el menú es el orden en que las marca.</span>}
        </div>}
        {d.elegidas.length > 0 && !d.sugeridas && <p className="mt-4 text-sm">Abrir: {d.elegidas.map((k: string, i: number) => (
          <span key={k}>{i ? " · " : ""}<Link className="font-semibold text-turquesa-700 underline" href={`/mis-materias/${k}`}>{d.catalogo.find((c: any) => c.clave === k)?.nombre}</Link></span>))}</p>}
      </>}
    </Shell>
  );
}
