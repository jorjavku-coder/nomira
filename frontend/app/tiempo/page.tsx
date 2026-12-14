"use client";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import Shell from "@/components/Shell";
import { Aviso, Modal } from "@/components/ui";
import { api, mxn } from "@/lib/api";

/** Registro de horas: cronómetro que vive en el servidor (sigue aunque cierre la pestaña), captura manual y cobro al
 *  cliente en un clic (se vuelve un honorario en Clientes y cobranza). */

const hoyISO = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/Mexico_City" });
const duracion = (min: number) => { const h = Math.floor(min / 60), m = min % 60; return h ? `${h} h ${String(m).padStart(2, "0")} min` : `${m} min`; };
const reloj = (seg: number) => [Math.floor(seg / 3600), Math.floor((seg % 3600) / 60), seg % 60].map((x) => String(x).padStart(2, "0")).join(":");
const fecha = (iso: string) => new Date(iso + "T12:00:00").toLocaleDateString("es-MX", { day: "numeric", month: "short" });

type Form = { descripcion: string; asunto_id: string; cliente_id: string; tarifa_hora: string; facturable: boolean; fecha: string; horas: string; minutos: string };
const VACIO: Form = { descripcion: "", asunto_id: "", cliente_id: "", tarifa_hora: "", facturable: true, fecha: "", horas: "", minutos: "" };

function Campos({ f, setF, asuntos, clientes, manual, conFecha = true }: { f: Form; setF: (f: Form) => void; asuntos: any[]; clientes: any[]; manual: boolean; conFecha?: boolean }) {
  const s = (k: keyof Form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <label className="block sm:col-span-2"><span className="etiqueta">¿Qué está haciendo?</span>
        <input className="campo" required minLength={2} maxLength={300} placeholder="Ej. Redactar contestación de demanda" value={f.descripcion} onChange={s("descripcion")} /></label>
      <label className="block"><span className="etiqueta">Asunto (opcional)</span>
        <select className="campo" value={f.asunto_id} onChange={s("asunto_id")}>
          <option value="">— Sin asunto —</option>
          {asuntos.map((a) => <option key={a.id} value={a.id}>{a.titulo}{a.numero ? ` · ${a.numero}` : ""}</option>)}</select></label>
      <label className="block"><span className="etiqueta">Cliente {f.asunto_id ? "(si no, el del asunto)" : "(opcional)"}</span>
        <select className="campo" value={f.cliente_id} onChange={s("cliente_id")}>
          <option value="">— {f.asunto_id ? "El del asunto" : "Sin cliente"} —</option>
          {clientes.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}</select></label>
      {manual && <>
        {conFecha && <label className="block"><span className="etiqueta">Fecha</span><input type="date" className="campo" required max={hoyISO()} value={f.fecha} onChange={s("fecha")} /></label>}
        <div className="grid grid-cols-2 gap-2">
          <label className="block"><span className="etiqueta">Horas</span><input type="number" min={0} max={24} className="campo" value={f.horas} onChange={s("horas")} /></label>
          <label className="block"><span className="etiqueta">Minutos</span><input type="number" min={0} max={59} className="campo" value={f.minutos} onChange={s("minutos")} /></label></div>
      </>}
      <label className="block"><span className="etiqueta">Tarifa por hora (opcional)</span>
        <input type="number" min={0} step="0.01" className="campo" placeholder="Ej. 1200" value={f.tarifa_hora} onChange={s("tarifa_hora")} /></label>
      <label className="mt-6 flex items-center gap-2 text-sm"><input type="checkbox" className="h-4 w-4 accent-turquesa" checked={f.facturable}
        onChange={(e) => setF({ ...f, facturable: e.target.checked })} />Se cobra al cliente (facturable)</label>
    </div>);
}

const cuerpo = (f: Form) => ({ descripcion: f.descripcion.trim(), asunto_id: f.asunto_id ? Number(f.asunto_id) : null,
  cliente_id: f.cliente_id ? Number(f.cliente_id) : null, tarifa_hora: f.tarifa_hora || null, facturable: f.facturable });

export default function Tiempo() {
  const [r, setR] = useState<any>(null);
  const [act, setAct] = useState<any>(null);
  const [asuntos, setAsuntos] = useState<any[]>([]);
  const [clientes, setClientes] = useState<any[]>([]);
  const [f, setF] = useState<Form>(VACIO);
  const [manual, setManual] = useState<Form | null>(null);
  const [editar, setEditar] = useState<any>(null);
  const [sel, setSel] = useState<number[]>([]);
  const [soloPend, setSoloPend] = useState(false);
  const [usuario, setUsuario] = useState("");
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [seg, setSeg] = useState(0);
  const [desfase, setDesfase] = useState(0);

  const cargar = useCallback(() => {
    const p = new URLSearchParams();
    if (soloPend) p.set("pendientes", "true");
    if (usuario) p.set("usuario_id", usuario);
    api.get(`/tiempo?${p}`).then(setR).catch((e) => setError(e.message));
    api.get("/tiempo/activo").then((a) => {
      setAct(a.activo); setDesfase(Date.parse(a.servidor) - Date.now());
      if (a.ultima_tarifa) setF((x) => (x.tarifa_hora ? x : { ...x, tarifa_hora: a.ultima_tarifa }));
    }).catch(() => {});
  }, [soloPend, usuario]);
  useEffect(() => { cargar(); }, [cargar]);
  useEffect(() => {
    api.get("/agenda/asuntos").then(setAsuntos).catch(() => {});
    api.get("/clientes?estado=activo").then((x) => setClientes(x.clientes || [])).catch(() => {});
  }, []);
  useEffect(() => {  // el reloj en pantalla; la hora real la lleva el servidor
    if (!act) { setSeg(0); return; }
    const t = () => setSeg(Math.max(0, Math.floor((Date.now() + desfase - Date.parse(act.inicio)) / 1000)));
    t(); const i = setInterval(t, 1000); return () => clearInterval(i);
  }, [act, desfase]);

  async function hacer(fn: () => Promise<any>, msg?: string) {
    setError(""); setOk(""); setOcupado(true);
    try { await fn(); if (msg) setOk(msg); cargar(); } catch (e: any) { setError(e.message); } finally { setOcupado(false); }
  }
  const iniciar = (e: React.FormEvent) => { e.preventDefault(); hacer(async () => { await api.post("/tiempo/iniciar", cuerpo(f)); setF({ ...VACIO, tarifa_hora: f.tarifa_hora }); }); };
  const detener = () => hacer(() => api.post(`/tiempo/${act.id}/detener`, {}), "Tiempo guardado.");
  const guardarManual = (e: React.FormEvent) => {
    e.preventDefault();
    const min = (Number(manual!.horas) || 0) * 60 + (Number(manual!.minutos) || 0);
    if (min < 1) { setError("Escriba cuánto tiempo trabajó."); return; }
    hacer(async () => { await api.post("/tiempo", { ...cuerpo(manual!), fecha: manual!.fecha, minutos: min }); setManual(null); }, "Tiempo registrado.");
  };
  const guardarEdicion = (e: React.FormEvent) => {
    e.preventDefault();
    const min = (Number(editar.f.horas) || 0) * 60 + (Number(editar.f.minutos) || 0);
    hacer(async () => { await api.put(`/tiempo/${editar.id}`, { ...cuerpo(editar.f), minutos: editar.corriendo ? null : min || null }); setEditar(null); }, "Cambios guardados.");
  };

  const regs: any[] = r?.registros || [];
  const cobrables = useMemo(() => regs.filter((x) => !x.corriendo && !x.cobrado && x.facturable && x.tarifa_hora && x.cliente_id), [regs]);
  const elegidos = regs.filter((x) => sel.includes(x.id));
  const clienteSel = new Set(elegidos.map((x) => x.cliente_id));
  const totalSel = elegidos.reduce((a, x) => a + Number(x.importe || 0), 0);
  const cobrar = () => hacer(async () => {
    const res = await api.post("/tiempo/cobrar", { ids: sel });
    setSel([]); setOk(`Listo: se cargaron ${mxn(res.monto)} a la cuenta del cliente («${res.concepto}»). Cóbrelo desde Clientes y cobranza.`);
  });
  const usuarios: [number, string][] = useMemo(() => Array.from(new Map(regs.map((x) => [x.usuario_id, x.usuario] as [number, string])).entries()), [regs]);

  return (
    <Shell>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div><p className="text-xs font-bold uppercase tracking-[0.14em] text-turquesa-700">Mi despacho</p>
          <h1 className="text-3xl font-extrabold text-marino">Registro de horas</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500">Prenda el cronómetro cuando empiece a trabajar en un asunto. Sigue corriendo aunque cierre la página o cambie al celular.
            Las horas con tarifa se cobran al cliente en un clic.</p></div>
        <div className="flex flex-wrap gap-2">
          {r?.ve_todo && <Link href="/reportes" className="btn-sec">Reportes del despacho</Link>}
          <button className="btn-sec" onClick={() => setManual({ ...VACIO, fecha: hoyISO(), tarifa_hora: f.tarifa_hora })}>+ Registrar tiempo pasado</button></div>
      </div>
      <div className="mb-4 space-y-2"><Aviso>{error}</Aviso><Aviso tipo="ok">{ok}</Aviso></div>

      {act ? <section className="tarjeta mb-5 flex flex-wrap items-center justify-between gap-4 border-2 border-turquesa p-5">
        <div><p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Corriendo</p>
          <p className="font-marca text-4xl font-extrabold tabular-nums text-marino" aria-live="off">{reloj(seg)}</p>
          <p className="mt-1 text-sm text-slate-600"><b>{act.descripcion}</b>{act.asunto ? ` · ${act.asunto}` : ""}{act.cliente ? ` · ${act.cliente}` : ""}</p></div>
        <button className="btn-turquesa px-6 py-3 text-base" disabled={ocupado} onClick={detener}>■ Detener y guardar</button>
      </section>
        : <form onSubmit={iniciar} className="tarjeta mb-5 p-5">
          <h2 className="mb-3 font-bold text-marino">Empezar a contar</h2>
          <Campos f={f} setF={setF} asuntos={asuntos} clientes={clientes} manual={false} />
          <button className="btn-turquesa mt-4 px-6 py-2.5" disabled={ocupado}>▶ Iniciar cronómetro</button>
        </form>}

      {r && <div className="mb-5 grid gap-3 sm:grid-cols-3">
        <div className="tarjeta p-4"><p className="text-xs font-semibold uppercase text-slate-500">Últimos 30 días</p><p className="mt-1 text-2xl font-extrabold text-marino">{duracion(r.totales.minutos)}</p>
          <p className="text-xs text-slate-500">{duracion(r.totales.minutos_facturables)} facturables</p></div>
        <div className="tarjeta p-4"><p className="text-xs font-semibold uppercase text-slate-500">Sin cobrar</p><p className="mt-1 text-2xl font-extrabold text-marino">{duracion(r.totales.minutos_sin_cobrar)}</p>
          <p className="text-xs text-slate-500">Horas facturables que aún no pasan al cliente</p></div>
        <div className="tarjeta p-4"><p className="text-xs font-semibold uppercase text-slate-500">Importe sin cobrar</p><p className="mt-1 text-2xl font-extrabold text-turquesa-700">{mxn(r.totales.importe_sin_cobrar)}</p>
          <p className="text-xs text-slate-500">Solo las que tienen tarifa</p></div>
      </div>}

      <div className="tarjeta overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-crema-300 p-3">
          <div className="flex flex-wrap items-center gap-2">
            <button onClick={() => setSoloPend(false)} className={`rounded-full px-3 py-1.5 text-sm font-semibold ${!soloPend ? "bg-marino text-white" : "bg-crema text-slate-600"}`}>Todo</button>
            <button onClick={() => setSoloPend(true)} className={`rounded-full px-3 py-1.5 text-sm font-semibold ${soloPend ? "bg-marino text-white" : "bg-crema text-slate-600"}`}>Por cobrar</button>
            {r?.ve_todo && usuarios.length > 1 && <select className="campo w-auto py-1.5 text-sm" value={usuario} onChange={(e) => setUsuario(e.target.value)} aria-label="Abogado">
              <option value="">Todo el despacho</option>{usuarios.map(([id, n]) => <option key={id} value={id}>{n}</option>)}</select>}
          </div>
          {sel.length > 0 && <div className="flex flex-wrap items-center gap-3 text-sm">
            <span><b>{sel.length}</b> seleccionado(s) · <b>{mxn(totalSel.toFixed(2))}</b></span>
            {clienteSel.size > 1 ? <span className="text-amber-700">Elija tiempo de un solo cliente</span>
              : <button className="btn-turquesa" disabled={ocupado} onClick={cobrar}>Cobrar al cliente</button>}</div>}
        </div>
        {r && (regs.length ? <div className="overflow-x-auto"><table className="w-full text-sm">
          <thead className="bg-crema/60 text-left text-xs uppercase tracking-wide text-slate-500"><tr>
            <th className="w-8 px-3 py-2"><span className="sr-only">Elegir</span></th><th className="px-3 py-2">Fecha</th><th className="px-3 py-2">Trabajo</th>
            {r.ve_todo && <th className="px-3 py-2">Abogado</th>}<th className="px-3 py-2 text-right">Tiempo</th><th className="px-3 py-2 text-right">Importe</th><th className="px-3 py-2"></th></tr></thead>
          <tbody className="divide-y divide-crema-200">{regs.map((x) => {
            const puede = cobrables.some((c) => c.id === x.id);
            return <tr key={x.id} className={x.corriendo ? "bg-turquesa-50/50" : ""}>
              <td className="px-3 py-2">{puede && <input type="checkbox" className="h-4 w-4 accent-turquesa" aria-label={`Elegir ${x.descripcion}`}
                checked={sel.includes(x.id)} onChange={(e) => setSel(e.target.checked ? [...sel, x.id] : sel.filter((i) => i !== x.id))} />}</td>
              <td className="whitespace-nowrap px-3 py-2 text-slate-600">{fecha(x.fecha)}</td>
              <td className="px-3 py-2"><span className="font-semibold text-marino">{x.descripcion}</span>
                <span className="block text-xs text-slate-500">{[x.asunto, x.cliente].filter(Boolean).join(" · ") || "Sin asunto ni cliente"}</span></td>
              {r.ve_todo && <td className="px-3 py-2 text-slate-600">{x.usuario}</td>}
              <td className="whitespace-nowrap px-3 py-2 text-right tabular-nums">{x.corriendo ? <span className="font-semibold text-turquesa-700">corriendo</span> : duracion(x.minutos)}</td>
              <td className="whitespace-nowrap px-3 py-2 text-right tabular-nums">{x.cobrado ? <span className="text-emerald-700">✓ cobrado</span>
                : !x.facturable ? <span className="text-slate-400">no se cobra</span> : x.importe && Number(x.importe) > 0 ? mxn(x.importe)
                : x.corriendo ? "" : <span className="text-xs text-amber-700">{x.tarifa_hora ? "sin cliente" : "sin tarifa"}</span>}</td>
              <td className="whitespace-nowrap px-3 py-2 text-right">{!x.cobrado && <button className="text-xs font-semibold text-turquesa-700 underline"
                onClick={() => setEditar({ id: x.id, corriendo: x.corriendo, f: { descripcion: x.descripcion, asunto_id: x.asunto_id ? String(x.asunto_id) : "",
                  cliente_id: x.cliente_id ? String(x.cliente_id) : "", tarifa_hora: x.tarifa_hora || "", facturable: x.facturable, fecha: x.fecha,
                  horas: String(Math.floor(x.minutos / 60)), minutos: String(x.minutos % 60) } })}>Editar</button>}</td>
            </tr>; })}</tbody></table></div>
          : <p className="p-8 text-center text-sm text-slate-500">{soloPend ? "No hay horas pendientes de cobrar." : "Aún no registra tiempo. Prenda el cronómetro arriba o registre un tiempo pasado."}</p>)}
      </div>
      <p className="mt-3 text-xs text-slate-500">Para cobrar: elija horas terminadas de un mismo cliente, con tarifa, y pulse «Cobrar al cliente». Se crea un honorario en su cuenta y desde ahí manda la liga de pago, el recibo o la factura.</p>

      {manual && <Modal titulo="Registrar tiempo pasado" onCerrar={() => setManual(null)}>
        <form onSubmit={guardarManual} className="space-y-4"><Campos f={manual} setF={setManual} asuntos={asuntos} clientes={clientes} manual />
          <button className="btn-turquesa w-full py-2.5" disabled={ocupado}>Guardar</button></form></Modal>}
      {editar && <Modal titulo="Editar tiempo" onCerrar={() => setEditar(null)}>
        <form onSubmit={guardarEdicion} className="space-y-4"><Campos f={editar.f} setF={(nf) => setEditar({ ...editar, f: nf })} asuntos={asuntos} clientes={clientes} manual={!editar.corriendo} conFecha={false} />
          <div className="flex gap-2"><button className="btn-turquesa flex-1 py-2.5" disabled={ocupado}>Guardar cambios</button>
            <button type="button" className="btn-sec" disabled={ocupado} onClick={() => hacer(async () => { await api.borrar(`/tiempo/${editar.id}`); setEditar(null); }, "Registro borrado.")}>Borrar</button></div>
        </form></Modal>}
    </Shell>
  );
}
