"use client";
import { useState } from "react";
import { api, fecha, mxn } from "@/lib/api";

/** Dictamen de la institución (opcional) y su comparación con el total de los recibos. */
export default function Dictamen({ eid, dic, editor, onCambio }: { eid: string; dic: any; editor: boolean; onCambio: () => void }) {
  const [abierto, setAbierto] = useState(false);
  const [f, setF] = useState({ monto: "", institucion: "ISSEMYM", fecha: "", folio: "", nota: "" });
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const editar = () => {
    setF(dic ? { monto: dic.monto, institucion: dic.institucion || "", fecha: dic.fecha || "", folio: dic.folio || "", nota: dic.nota || "" }
      : { monto: "", institucion: "ISSEMYM", fecha: "", folio: "", nota: "" });
    setError(""); setAbierto(true);
  };
  async function guardar(quitar = false) {
    setOcupado(true); setError("");
    try {
      const monto = quitar ? null : f.monto.replace(/[$,\s]/g, "");
      if (!quitar && !(Number(monto) > 0)) throw new Error("Escriba el monto del dictamen, por ejemplo 650000.");
      await api.put(`/expedientes/${eid}/dictamen`, { monto, institucion: f.institucion || null, fecha: f.fecha || null, folio: f.folio || null, nota: f.nota || null });
      setAbierto(false); onCambio();
    } catch (e: any) { setError(e.message); } finally { setOcupado(false); }
  }

  if (abierto) return (
    <section className="tarjeta mt-4 p-5">
      <h2 className="font-semibold text-marino">Dictamen de la institución</h2>
      <p className="mb-3 text-sm text-slate-600">Escriba el monto que dictaminó la institución. Nomira lo compara con el total de los recibos y lo pone en el informe.</p>
      {error && <p className="mb-2 rounded-lg bg-red-50 p-2 text-sm text-red-800" role="alert">{error}</p>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label className="block"><span className="etiqueta">Monto dictaminado (MXN)</span>
          <input className="campo" inputMode="decimal" placeholder="650000.00" value={f.monto} onChange={(e) => setF({ ...f, monto: e.target.value })} autoFocus /></label>
        <label className="block"><span className="etiqueta">Institución</span>
          <input className="campo" value={f.institucion} onChange={(e) => setF({ ...f, institucion: e.target.value })} placeholder="ISSEMYM" /></label>
        <label className="block"><span className="etiqueta">Fecha del dictamen (opcional)</span>
          <input className="campo" type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label className="block"><span className="etiqueta">Número o folio (opcional)</span>
          <input className="campo" value={f.folio} onChange={(e) => setF({ ...f, folio: e.target.value })} /></label>
        <label className="block sm:col-span-2 lg:col-span-4"><span className="etiqueta">Nota para el informe (opcional)</span>
          <input className="campo" value={f.nota} onChange={(e) => setF({ ...f, nota: e.target.value })} placeholder="Ej.: dictamen de pensión por jubilación; incluye sueldo base y gratificaciones." /></label>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        <button className="btn-primario" disabled={ocupado} onClick={() => guardar()}>Guardar y comparar</button>
        <button className="btn-sec" onClick={() => setAbierto(false)}>Cancelar</button>
        {dic && <button className="btn-peligro ml-auto" disabled={ocupado} onClick={() => guardar(true)}>Quitar dictamen</button>}
      </div>
    </section>);

  if (!dic) return editor ? (
    <button onClick={editar} className="mt-4 flex w-full items-center gap-3 rounded-2xl border-2 border-dashed border-crema-300 bg-white/60 p-4 text-left transition hover:border-turquesa">
      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-turquesa-50 text-xl text-turquesa-700">⚖</span>
      <span><b className="text-marino">¿Tiene el dictamen de la institución?</b> <span className="text-sm text-slate-600">(opcional) Escriba el monto que dictaminó el ISSEMYM u otra institución y compárelo con lo que dicen los recibos.</span></span>
    </button>) : null;

  const a = Number(dic.monto), b = Number(dic.total_recibos), tope = Math.max(a, b, 1);
  const color = dic.sentido === "mayor" ? "text-emerald-700" : dic.sentido === "menor" ? "text-red-700" : "text-marino";
  const fondo = dic.sentido === "mayor" ? "border-emerald-200 bg-emerald-50" : dic.sentido === "menor" ? "border-red-200 bg-red-50" : "border-crema-300 bg-white";
  return (
    <section className="tarjeta mt-4 p-5" data-prueba="dictamen">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-semibold text-marino">Comparativo con el dictamen de {dic.institucion}
          <span className="ml-2 text-xs font-normal text-slate-500">{[dic.folio && `Folio ${dic.folio}`, dic.fecha && fecha(dic.fecha)].filter(Boolean).join(" · ")}</span></h2>
        {editor && <button className="btn-sec" onClick={editar}>Cambiar</button>}
      </div>
      <div className="grid gap-3 md:grid-cols-3">
        <div className="rounded-xl border border-crema-300 p-3"><div className="etiqueta">Dictamen {dic.institucion}</div><div className="font-marca text-xl font-extrabold text-slate-700">{mxn(dic.monto)}</div></div>
        <div className="rounded-xl border border-crema-300 p-3"><div className="etiqueta">Según los recibos {dic.provisional && "(provisional)"}</div><div className="font-marca text-xl font-extrabold text-marino">{mxn(dic.total_recibos)}</div></div>
        <div className={`rounded-xl border p-3 ${fondo}`}><div className="etiqueta">Diferencia</div>
          <div className={`font-marca text-xl font-extrabold ${color}`}>{dic.sentido === "mayor" ? "+" : dic.sentido === "menor" ? "−" : ""}{mxn(dic.diferencia_abs)}
            {dic.porcentaje && <span className="ml-1 text-sm font-semibold">({dic.porcentaje.replace("-", "−")}%)</span>}</div></div>
      </div>
      <div className="mt-4 space-y-2 text-xs">
        {[[`Dictamen ${dic.institucion}`, a, "bg-slate-400"], ["Según recibos", b, "bg-turquesa"]].map(([t, v, c]: any) => (
          <div key={t} className="flex items-center gap-2"><span className="w-32 shrink-0 text-slate-600">{t}</span>
            <div className="h-4 flex-1 rounded bg-crema-200"><div className={`h-4 rounded ${c}`} style={{ width: `${(v / tope) * 100}%` }} /></div></div>))}
      </div>
      <p className={`mt-3 text-sm font-semibold ${color}`}>
        {dic.sentido === "igual" ? `El monto de los recibos coincide con el dictamen.`
          : dic.sentido === "mayor" ? `Según los recibos, al trabajador le corresponden ${mxn(dic.diferencia_abs)} más de lo que dictaminó ${dic.institucion}.`
          : `Según los recibos, el monto es ${mxn(dic.diferencia_abs)} menor al dictaminado. Revise si el dictamen incluye conceptos o periodos que no están en el catálogo o en los recibos.`}</p>
      {dic.nota && <p className="mt-1 text-xs text-slate-600">Nota: {dic.nota}</p>}
      <p className="mt-2 text-xs text-slate-500">La comparación vale si el dictamen y el catálogo cubren los mismos conceptos y el mismo periodo. Sale completa en «Informe PDF con comparativo», con su logotipo o el nombre de su despacho.</p>
    </section>);
}
