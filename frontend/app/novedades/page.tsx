"use client";
import { useEffect, useMemo, useState } from "react";
import Shell from "@/components/Shell";
import { Aviso } from "@/components/ui";
import { api } from "@/lib/api";

const fecha = (iso: string) => { const t = new Date(iso + "T12:00:00").toLocaleDateString("es-MX", { weekday: "long", day: "numeric", month: "long", year: "numeric" }); return t.charAt(0).toUpperCase() + t.slice(1); };

/** Novedades legales: DOF (automático) y periódicos oficiales estatales (cotejo). Incluido en todos los planes. */
export default function Novedades() {
  const [f, setF] = useState({ materia: "", fuente: "", dias: "30", q: "", mias: false, todas: false });
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [vista, setVista] = useState<"lista" | "estados" | "preferencias">("lista");
  const cargar = () => {
    const q = new URLSearchParams({ dias: f.dias, ...(f.materia && { materia: f.materia }), ...(f.fuente && { fuente: f.fuente }), ...(f.q && { q: f.q }),
      ...(f.mias && { mias: "1" }), ...(f.todas && { todas: "1" }) });
    api.get(`/novedades?${q}`).then((x) => { setR(x); setError(""); }).catch((e) => setError(e.message));
  };
  useEffect(() => { const t = setTimeout(cargar, 250); return () => clearTimeout(t); }, [f]); // eslint-disable-line react-hooks/exhaustive-deps
  const porFecha = useMemo(() => {
    const g: Record<string, any[]> = {};
    for (const p of r?.publicaciones || []) (g[p.fecha] ||= []).push(p);
    return Object.entries(g);
  }, [r]);
  return (
    <Shell>
      <div className="mb-5"><p className="text-xs font-bold uppercase tracking-[0.14em] text-turquesa-700">DOF y periódicos oficiales · incluido en su plan</p>
        <h1 className="text-3xl font-extrabold text-marino">Novedades legales</h1>
        <p className="mt-1 max-w-3xl text-sm text-slate-500">Las leyes, decretos, reglamentos y acuerdos que se publican cada día en el Diario Oficial de la Federación, ordenados por materia. Para los estados, abra el periódico oficial y pegue su sumario: Nomira lo clasifica igual. Siempre consulte el texto oficial.</p>
        {r?.ultima_lectura_dof && <p className="mt-1 text-xs text-slate-400">Última lectura del DOF: {new Date(r.ultima_lectura_dof.revisado_en).toLocaleString("es-MX")}{r.ultima_lectura_dof.estado === "error" && " (el DOF no respondió; se reintenta solo)"}</p>}
      </div>
      <div className="mb-4 flex flex-wrap gap-2" role="tablist">
        {([["lista", "Publicaciones"], ["estados", "Periódicos estatales"], ["preferencias", "Mis materias y avisos"]] as const).map(([k, t]) => (
          <button key={k} role="tab" aria-selected={vista === k} onClick={() => setVista(k)} className={vista === k ? "btn-turquesa" : "btn-sec"}>{t}</button>))}
      </div>
      <div className="mb-3 space-y-2"><Aviso>{error}</Aviso><Aviso tipo="ok">{ok}</Aviso></div>

      {vista === "lista" && r && <>
        <div className="tarjeta mb-4 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5">
          <label className="lg:col-span-2"><span className="etiqueta">Buscar en el título</span><input className="campo" value={f.q} onChange={(e) => setF({ ...f, q: e.target.value })} placeholder="p. ej. Código Fiscal, notariado, jornada" /></label>
          <label><span className="etiqueta">Fuente</span><select className="campo" value={f.fuente} onChange={(e) => setF({ ...f, fuente: e.target.value })}>
            <option value="">Todas</option><option value="dof">DOF</option>{r.estados.map((x: any) => <option key={x.clave} value={x.clave}>{x.nombre}</option>)}</select></label>
          <label><span className="etiqueta">Periodo</span><select className="campo" value={f.dias} onChange={(e) => setF({ ...f, dias: e.target.value })}>
            {[["7", "Última semana"], ["30", "Último mes"], ["90", "3 meses"], ["365", "Un año"]].map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select></label>
          <div className="flex flex-col justify-end gap-1 text-sm">
            <label className="flex items-center gap-2"><input type="checkbox" checked={f.mias} onChange={(e) => setF({ ...f, mias: e.target.checked })} /> Solo mis materias</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={f.todas} onChange={(e) => setF({ ...f, todas: e.target.checked })} /> Incluir avisos y otras</label></div>
        </div>
        <div className="mb-4 flex flex-wrap gap-2">
          <button onClick={() => setF({ ...f, materia: "" })} className={`rounded-full px-3 py-1 text-xs font-semibold ring-1 ${!f.materia ? "bg-marino text-white ring-marino" : "bg-white text-marino ring-crema-300"}`}>Todas las materias</button>
          {r.materias.map((x: any) => (
            <button key={x.clave} onClick={() => setF({ ...f, materia: x.clave })} className={`rounded-full px-3 py-1 text-xs font-semibold ring-1 ${f.materia === x.clave ? "bg-marino text-white ring-marino" : "bg-white text-marino ring-crema-300"}`}>
              {x.nombre}{r.conteo[x.clave] ? ` · ${r.conteo[x.clave]}` : ""}</button>))}
        </div>
        {porFecha.length === 0 && <p className="tarjeta p-6 text-sm text-slate-500">No hay publicaciones con esos filtros. El DOF se lee varias veces al día.</p>}
        <div className="space-y-5">{porFecha.map(([dia, pubs]) => (
          <section key={dia}><h2 className="mb-2 text-sm font-bold text-slate-500">{fecha(dia)}</h2>
            <ul className="space-y-2">{pubs.map((p: any) => (
              <li key={p.id} className="tarjeta p-4">
                <p className="text-xs font-semibold text-slate-500">{p.fuente_nombre}{p.edicion && ` · edición ${p.edicion}`}{p.organismo && ` · ${p.organismo}`}</p>
                <a href={p.url} target="_blank" rel="noopener noreferrer" className="mt-0.5 block font-semibold text-marino hover:text-turquesa-700 hover:underline">{p.titulo}</a>
                <div className="mt-2 flex flex-wrap items-center gap-1.5">
                  {p.materias.map((x: any) => <span key={x.clave} className="rounded-full bg-turquesa-50 px-2 py-0.5 text-[11px] font-semibold text-turquesa-700">{x.nombre}</span>)}
                  {p.propia && <button className="ml-auto text-xs text-slate-400 underline" onClick={() => api.borrar(`/novedades/${p.id}`).then(cargar).catch((e) => setError(e.message))}>Quitar</button>}
                </div></li>))}</ul></section>))}</div>
        <p className="mt-4 text-xs text-slate-400">La materia se asigna en automático por palabras clave y es orientativa. Nomira guarda el título y la liga oficial; no sustituye la consulta del texto publicado.</p>
      </>}

      {vista === "estados" && r && <Estados r={r} onListo={(n) => { setOk(`Se guardaron ${n} publicaciones del periódico estatal.`); setVista("lista"); cargar(); }} onError={setError} />}
      {vista === "preferencias" && r && <Preferencias r={r} onListo={() => { setOk("Preferencias guardadas."); cargar(); }} onError={setError} />}
    </Shell>
  );
}

function Estados({ r, onListo, onError }: { r: any; onListo: (n: number) => void; onError: (e: string) => void }) {
  const [d, setD] = useState({ estado: r.preferencias.estados[0] || "mex", fecha: new Date().toISOString().slice(0, 10), url: "", texto: "" });
  const [enviando, setEnviando] = useState(false);
  const sel = r.estados.find((x: any) => x.clave === d.estado);
  async function cotejar(e: React.FormEvent) {
    e.preventDefault(); setEnviando(true);
    try { const x = await api.post("/novedades/cotejar", { ...d, url: d.url || null }); onListo(x.guardadas); } catch (x: any) { onError(x.message); }
    setEnviando(false);
  }
  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_1.2fr]">
      <section className="tarjeta p-5"><h2 className="font-bold text-marino">Periódicos oficiales de los 32 estados</h2>
        <p className="mt-1 text-sm text-slate-500">Ligas oficiales (fuente: Cámara de Diputados). Cada estado publica distinto; ábralo y copie el sumario de la edición.</p>
        <ul className="mt-3 grid gap-1 text-sm sm:grid-cols-2">{r.estados.map((x: any) => (
          <li key={x.clave}><a href={x.url} target="_blank" rel="noopener noreferrer" className="text-turquesa-700 hover:underline">{x.nombre}</a></li>))}</ul></section>
      <form onSubmit={cotejar} className="tarjeta space-y-3 p-5"><h2 className="font-bold text-marino">Pegar el sumario de una edición</h2>
        <p className="text-sm text-slate-500">Nomira separa cada renglón, lo clasifica por materia y lo guarda solo para su despacho.</p>
        <div className="grid gap-3 sm:grid-cols-2">
          <label><span className="etiqueta">Estado</span><select className="campo" value={d.estado} onChange={(e) => setD({ ...d, estado: e.target.value })}>
            {r.estados.map((x: any) => <option key={x.clave} value={x.clave}>{x.nombre}</option>)}</select></label>
          <label><span className="etiqueta">Fecha de la edición</span><input type="date" className="campo" value={d.fecha} onChange={(e) => setD({ ...d, fecha: e.target.value })} /></label>
        </div>
        <label className="block"><span className="etiqueta">Liga de la edición (opcional)</span><input className="campo" value={d.url} onChange={(e) => setD({ ...d, url: e.target.value })} placeholder={sel?.url} /></label>
        <label className="block"><span className="etiqueta">Sumario o índice</span><textarea className="campo min-h-48" required minLength={20} value={d.texto} onChange={(e) => setD({ ...d, texto: e.target.value })}
          placeholder="DECRETO NÚMERO 120.- Por el que se reforma el Código Civil del Estado…" /></label>
        <button className="btn-turquesa" disabled={enviando}>{enviando ? "Clasificando…" : "Clasificar y guardar"}</button>
      </form>
    </div>
  );
}

function Preferencias({ r, onListo, onError }: { r: any; onListo: () => void; onError: (e: string) => void }) {
  const [p, setP] = useState(r.preferencias);
  const alterna = (k: "materias" | "estados", v: string) => setP({ ...p, [k]: p[k].includes(v) ? p[k].filter((x: string) => x !== v) : [...p[k], v] });
  if (!r.es_admin) return <p className="tarjeta p-5 text-sm text-slate-600">Solo un administrador del despacho puede elegir las materias y los avisos por correo.</p>;
  return (
    <form className="tarjeta space-y-5 p-5" onSubmit={(e) => { e.preventDefault(); api.put("/novedades/preferencias", p).then(onListo).catch((x) => onError(x.message)); }}>
      <div><h2 className="font-bold text-marino">Materias que sigue su despacho</h2>
        <div className="mt-2 flex flex-wrap gap-2">{r.materias.map((x: any) => (
          <label key={x.clave} className={`cursor-pointer rounded-full px-3 py-1.5 text-sm ring-1 ${p.materias.includes(x.clave) ? "bg-turquesa-50 font-semibold text-turquesa-800 ring-turquesa" : "bg-white ring-crema-300"}`}>
            <input type="checkbox" className="sr-only" checked={p.materias.includes(x.clave)} onChange={() => alterna("materias", x.clave)} />{x.nombre}</label>))}</div></div>
      <div><h2 className="font-bold text-marino">Estados donde litiga</h2>
        <div className="mt-2 flex flex-wrap gap-2">{r.estados.map((x: any) => (
          <label key={x.clave} className={`cursor-pointer rounded-full px-3 py-1 text-xs ring-1 ${p.estados.includes(x.clave) ? "bg-turquesa-50 font-semibold text-turquesa-800 ring-turquesa" : "bg-white ring-crema-300"}`}>
            <input type="checkbox" className="sr-only" checked={p.estados.includes(x.clave)} onChange={() => alterna("estados", x.clave)} />{x.nombre}</label>))}</div></div>
      <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={p.correo_diario} onChange={(e) => setP({ ...p, correo_diario: e.target.checked })} />
        <span>Enviar cada mañana a los administradores un correo con las publicaciones de estas materias (solo si hubo novedades).</span></label>
      <button className="btn-turquesa">Guardar</button>
    </form>
  );
}
