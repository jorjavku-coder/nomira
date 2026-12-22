"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { Aviso, Modal } from "@/components/ui";
import { api, fecha, hoyLocal } from "@/lib/api";

const sumarDias = (iso: string, n: number) => { const d = new Date(`${iso}T12:00:00`); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };
const corto = (iso: string) => { const [, mm, dd] = iso.split("-"); return `${dd}/${mm}`; };

function Marcas({ emp, lunes, editar, onCambio, onCerrar }: { emp: any; lunes: string; editar: boolean; onCambio: () => void; onCerrar: () => void }) {
  const [lista, setLista] = useState<any[] | null>(null);
  const [f, setF] = useState({ tipo: "entrada", fecha: hoyLocal() > sumarDias(lunes, 6) ? sumarDias(lunes, 6) : hoyLocal(), hora: "09:00", motivo: "" });
  const [anular, setAnular] = useState<any>(null);
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState(""); const [ok, setOk] = useState("");
  const cargar = useCallback(() => api.get(`/rh/asistencias/empleado/${emp.id}?desde=${lunes}&hasta=${sumarDias(lunes, 7)}`)
    .then((r) => setLista(r.marcas)).catch((e) => setError(e.message)), [emp.id, lunes]);
  useEffect(() => { cargar(); }, [cargar]);
  async function hacer(fn: () => Promise<any>, msg: string) {
    setError(""); setOk("");
    try { await fn(); setOk(msg); cargar(); onCambio(); } catch (e: any) { setError(e.message); }
  }
  return (
    <Modal titulo={`Marcas de ${emp.nombre}`} onCerrar={onCerrar} ancho="max-w-2xl">
      <div className="space-y-4 p-5 text-sm">
        {lista === null ? <p className="text-slate-500">Cargando…</p> : lista.length === 0 ? <p className="text-slate-500">Sin marcas esta semana.</p> :
          <ul className="divide-y divide-crema-300">{lista.map((x) => (
            <li key={x.id} className={`flex flex-wrap items-center gap-2 py-2 ${x.anulada ? "text-slate-400 line-through decoration-slate-300" : ""}`}>
              <span className="w-24 font-semibold text-marino">{fecha(x.fecha)}</span><span className="w-12 font-mono">{x.hora}</span>
              <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${x.tipo === "entrada" ? "bg-emerald-100 text-emerald-800" : "bg-marino-50 text-marino"}`}>{x.tipo === "entrada" ? "Entrada" : "Salida"}</span>
              <span className="text-xs text-slate-500">{x.origen === "manual" ? `Capturó ${x.registrado_por || "RH"}: ${x.motivo}` : "Desde su celular"}</span>
              {x.anulada && <span className="basis-full text-xs no-underline">Anulada por {x.anulada_por || "RH"}: {x.anulada_motivo}</span>}
              {editar && !x.anulada && <button className="ml-auto text-xs text-red-700 hover:underline" onClick={() => { setAnular(x); setMotivo(""); }}>Anular</button>}
            </li>))}</ul>}
        {anular && <div className="rounded-lg border border-red-200 bg-red-50 p-3">
          <p className="font-semibold text-red-800">Anular la {anular.tipo} de las {anular.hora} del {fecha(anular.fecha)}</p>
          <p className="text-xs text-red-800">La marca no se borra: queda tachada y con su motivo en el Excel.</p>
          <input className="campo mt-2" placeholder="Motivo (obligatorio)" maxLength={300} value={motivo} onChange={(e) => setMotivo(e.target.value)} />
          <div className="mt-2 flex gap-2"><button className="btn-turquesa" disabled={motivo.trim().length < 5}
            onClick={() => hacer(() => api.post(`/rh/asistencias/marcas/${anular.id}/anular`, { motivo }), "Marca anulada.").then(() => setAnular(null))}>Anular</button>
            <button className="btn-sec" onClick={() => setAnular(null)}>Cancelar</button></div>
        </div>}
        {editar && <form className="rounded-lg bg-crema p-3" onSubmit={(e) => { e.preventDefault(); hacer(() => api.post("/rh/asistencias/marcas", { ...f, empleado_id: emp.id }), "Marca agregada."); }}>
          <p className="etiqueta">Agregar una marca (olvido, falla del celular, trabajo fuera)</p>
          <div className="grid gap-2 sm:grid-cols-4">
            <select className="campo" value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value })}><option value="entrada">Entrada</option><option value="salida">Salida</option></select>
            <input className="campo" type="date" max={hoyLocal()} value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} required />
            <input className="campo" type="time" value={f.hora} onChange={(e) => setF({ ...f, hora: e.target.value })} required />
            <button className="btn-turquesa">Agregar</button>
          </div>
          <input className="campo mt-2" placeholder="Motivo (obligatorio, queda en el registro)" minLength={5} maxLength={300} required value={f.motivo} onChange={(e) => setF({ ...f, motivo: e.target.value })} />
        </form>}
        <Aviso>{error}</Aviso><Aviso tipo="ok">{ok}</Aviso>
      </div>
    </Modal>
  );
}

export default function Asistencias() {
  const [empresa, setEmpresa] = useState("");
  const [lunes, setLunes] = useState("");
  const [s, setS] = useState<any>(null);
  const [error, setError] = useState("");
  const [abierto, setAbierto] = useState<any>(null);
  const cargar = useCallback(() => {
    const q = new URLSearchParams(); if (empresa) q.set("empresa", empresa); if (lunes) q.set("lunes", lunes);
    api.get(`/rh/asistencias/semana?${q}`).then((r) => { setS(r); setError(""); }).catch((e) => setError(e.message));
  }, [empresa, lunes]);
  useEffect(() => { cargar(); }, [cargar]);
  async function excel() {
    try { await api.descargar(`/rh/asistencias/excel?desde=${s.lunes}&hasta=${sumarDias(s.lunes, 6)}${empresa ? `&empresa=${empresa}` : ""}`, "asistencias.xlsx"); }
    catch (e: any) { setError(e.message); }
  }
  async function excelMes() {
    const fin = s.hoy, ini = `${fin.slice(0, 7)}-01`;
    try { await api.descargar(`/rh/asistencias/excel?desde=${ini}&hasta=${fin}${empresa ? `&empresa=${empresa}` : ""}`, "asistencias.xlsx"); }
    catch (e: any) { setError(e.message); }
  }
  if (!s) return <Shell><Aviso>{error}</Aviso>{!error && <p className="text-sm text-slate-500">Cargando…</p>}</Shell>;
  const actual = s.lunes === sumarDias(s.hoy, -((new Date(`${s.hoy}T12:00:00`).getDay() + 6) % 7));
  return (
    <Shell>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div><p className="text-xs font-bold uppercase tracking-[0.14em] text-turquesa-700"><Link href="/rh" className="hover:underline">Recursos humanos</Link></p>
          <h1 className="text-3xl font-extrabold text-marino">Asistencias</h1>
          <p className="mt-1 max-w-3xl text-sm text-slate-500">Registro electrónico de entrada y salida que la ley pide desde el 1 de enero de 2027 (art. 132, fr. XXXIV LFT). Cada trabajador marca desde su portal en el celular; RH puede capturar o corregir con motivo, y nada se borra.</p></div>
        <div className="flex flex-wrap items-center gap-2">
          {s.empresas.length > 1 && <select className="campo w-auto py-1.5 text-sm" aria-label="Empresa" value={s.empresa.id} onChange={(e) => setEmpresa(e.target.value)}>
            {s.empresas.map((x: any) => <option key={x.id} value={x.id}>{x.nombre}</option>)}</select>}
          <button className="btn-sec" onClick={excel}>Excel de la semana</button>
          <button className="btn-sec" onClick={excelMes}>Excel del mes</button>
        </div>
      </div>
      <div className="mb-4 space-y-2"><Aviso>{error}</Aviso></div>

      <div className="tarjeta mb-4 flex flex-wrap items-center gap-x-6 gap-y-2 border-l-4 border-l-turquesa p-4 text-sm">
        <p><b className="text-marino">Jornada máxima en {s.anio}: {s.jornada_maxima} h a la semana</b></p>
        <p className="text-slate-600">Baja a {s.reforma.map((r: any) => `${r.maxima} h (${r.anio})`).join(" · ")}, sin bajar sueldos.</p>
        <Link href="/calculadora-jornada" className="font-semibold text-turquesa-700 underline">Simular horarios</Link>
      </div>

      <div className="mb-3 flex flex-wrap items-center gap-2">
        <button className="btn-sec" onClick={() => setLunes(sumarDias(s.lunes, -7))} aria-label="Semana anterior">←</button>
        <p className="font-semibold text-marino">Semana del {fecha(s.lunes)} al {fecha(sumarDias(s.lunes, 6))}</p>
        <button className="btn-sec" onClick={() => setLunes(sumarDias(s.lunes, 7))} disabled={actual} aria-label="Semana siguiente">→</button>
        {!actual && <button className="text-sm font-semibold text-turquesa-700 underline" onClick={() => setLunes("")}>Esta semana</button>}
      </div>

      {s.empleados.length === 0 ? <div className="tarjeta p-6 text-sm text-slate-500">No hay empleados activos en esta empresa. <Link href="/rh" className="font-semibold text-turquesa-700 underline">Dé de alta a su personal</Link> y mándeles su portal para que marquen.</div> :
        <div className="tarjeta overflow-x-auto">
          <table className="w-full min-w-[56rem] text-sm">
            <thead><tr className="border-b border-crema-300 text-left text-xs uppercase text-slate-500">
              <th className="p-3">Trabajador</th>{s.dias.map((d: any) => <th key={d.fecha} className="p-3 text-center">{d.nombre.slice(0, 3)}<span className="block font-normal normal-case">{corto(d.fecha)}</span></th>)}
              <th className="p-3 text-right">Total</th><th className="p-3 text-right">Extra</th><th className="p-3 text-right">Con 40 h (2030)</th></tr></thead>
            <tbody className="divide-y divide-crema-300">{s.empleados.map((e: any) => {
              const extra = Number(e.extra), en2030 = e.reforma[e.reforma.length - 1];
              return (
                <tr key={e.id} className="cursor-pointer hover:bg-crema/60" onClick={() => setAbierto(e)}>
                  <td className="p-3"><span className="font-semibold text-marino">{e.nombre}</span>{e.puesto && <span className="block text-xs text-slate-500">{e.puesto}</span>}</td>
                  {e.dias.map((d: any) => (
                    <td key={d.fecha} className={`p-3 text-center ${d.incompleto ? "bg-amber-50" : ""}`} title={d.turnos.map((t: any) => `${t.entrada || "?"}–${t.salida || "?"}`).join(", ")}>
                      {d.incompleto ? <span className="text-xs font-semibold text-amber-800">Sin salida</span> : Number(d.horas) > 0 ?
                        <span className={d.mas_de_12 ? "font-bold text-red-700" : "text-marino"}>{Number(d.horas).toFixed(1)}{d.turnos.some((t: any) => t.manual) ? "*" : ""}</span> : <span className="text-slate-300">—</span>}
                    </td>))}
                  <td className="p-3 text-right font-bold text-marino">{Number(e.total).toFixed(1)}</td>
                  <td className={`p-3 text-right ${extra > 0 ? "font-bold text-red-700" : "text-slate-400"}`}>{extra > 0 ? `${extra.toFixed(1)} h` : "—"}
                    {Number(e.triples) > 0 && <span className="block text-xs font-normal">{Number(e.triples).toFixed(1)} h al triple</span>}</td>
                  <td className={`p-3 text-right ${Number(en2030.extra) > 0 ? "text-amber-700" : "text-slate-400"}`}>{Number(en2030.extra) > 0 ? `+${Number(en2030.extra).toFixed(1)} h` : "Cumple"}</td>
                </tr>);
            })}</tbody>
          </table>
          <p className="border-t border-crema-300 p-3 text-xs text-slate-500">Horas entre entrada y salida (si la comida se toma fuera del centro de trabajo, se marca salida y entrada). * = incluye una marca capturada por RH. En rojo: más de 12 horas en un día o tiempo extra de la semana. «Con 40 h» muestra cuánto rebasaría el mismo horario cuando la jornada baje a 40 horas. Toque a un trabajador para ver, agregar o anular marcas.</p>
        </div>}

      {abierto && <Marcas emp={abierto} lunes={s.lunes} editar={s.puede_editar} onCambio={cargar} onCerrar={() => setAbierto(null)} />}
    </Shell>
  );
}
