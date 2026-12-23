"use client";
import Link from "next/link";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import Shell from "@/components/Shell";
import { Chip } from "@/components/rh";
import { Aviso, Modal } from "@/components/ui";
import { api, fecha, hoyLocal } from "@/lib/api";

const ESTADO: Record<string, [string, string]> = {
  vencida: ["Vencida", "bg-red-100 text-red-800"],
  revisar: ["Por revisar", "bg-marino-50 text-marino"],
  por_vencer: ["Por vencer", "bg-amber-100 text-amber-800"],
  pendiente: ["Pendiente", "bg-slate-100 text-slate-600"],
  cumplida: ["Cumplida", "bg-emerald-100 text-emerald-800"],
  no_aplica: ["No aplica", "bg-slate-100 text-slate-400"],
};
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
type Filtro = "pendientes" | "cumplidas" | "todas";

function cuando(t: any): string {
  if (t.estado === "cumplida") return `Cumplida el ${fecha(t.cumplida_en)}`;
  if (t.estado === "no_aplica") return "Marcada como «no aplica»";
  if (t.estado === "revisar") return "Ya es obligatoria: confirme que esté hecha";
  if (t.dias < 0) return `Venció hace ${-t.dias} ${t.dias === -1 ? "día" : "días"}`;
  if (t.dias === 0) return "Vence hoy";
  if (t.dias === 1) return "Vence mañana";
  return `Vence en ${t.dias} días`;
}

function Perfil({ cal, onGuardado }: { cal: any; onGuardado: () => void }) {
  const p = cal.perfil;
  const [f, setF] = useState({ trabajadores: p.trabajadores_capturados ?? "", tipo_persona: p.tipo_persona, servicios_especializados: p.servicios_especializados,
    repse_fecha: p.repse_fecha || "", nom035_ultima: p.nom035_ultima || "" });
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);
  async function guardar(e: React.FormEvent) {
    e.preventDefault(); setError(""); setEnviando(true);
    try {
      await api.put(`/rh/cumplimiento/perfil/${cal.empresa.id}`, { ...f, trabajadores: f.trabajadores === "" ? null : Number(f.trabajadores),
        repse_fecha: f.servicios_especializados && f.repse_fecha ? f.repse_fecha : null, nom035_ultima: f.nom035_ultima || null });
      onGuardado();
    } catch (x: any) { setError(x.message); } finally { setEnviando(false); }
  }
  return (
    <form onSubmit={guardar} className="space-y-4">
      <p className="text-sm text-slate-600">Con estos datos Nomira decide qué obligaciones le tocan a <b>{cal.empresa.nombre}</b> y cuándo vencen.</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm"><span className="etiqueta">¿Cuántos trabajadores tiene?</span>
          <input className="campo" type="number" min={0} inputMode="numeric" value={f.trabajadores} placeholder={`${p.trabajadores_rh} (los dados de alta en RH)`}
            onChange={(e) => setF({ ...f, trabajadores: e.target.value })} />
          <span className="mt-1 block text-xs text-slate-500">Déjelo vacío para usar los empleados activos de RH ({p.trabajadores_rh}). La NOM-035 cuenta por centro de trabajo.</span></label>
        <label className="block text-sm"><span className="etiqueta">La empresa es</span>
          <select className="campo" value={f.tipo_persona} onChange={(e) => setF({ ...f, tipo_persona: e.target.value })}>
            <option value="moral">Persona moral (sociedad)</option><option value="fisica">Persona física con actividad empresarial</option></select></label>
        <label className="block text-sm"><span className="etiqueta">Última identificación de riesgos de la NOM-035 (si ya la hizo)</span>
          <input className="campo" type="date" max={hoyLocal()} value={f.nom035_ultima} onChange={(e) => setF({ ...f, nom035_ultima: e.target.value })} /></label>
        <div className="text-sm">
          <label className="flex items-start gap-2"><input type="checkbox" className="mt-1 accent-turquesa" checked={f.servicios_especializados}
            onChange={(e) => setF({ ...f, servicios_especializados: e.target.checked })} />
            <span>Presta servicios u obras especializadas a otras empresas (tiene o necesita REPSE)</span></label>
          {f.servicios_especializados && <label className="mt-2 block"><span className="etiqueta">Fecha en que le otorgaron (o renovaron) el REPSE</span>
            <input className="campo" type="date" max={hoyLocal()} value={f.repse_fecha} onChange={(e) => setF({ ...f, repse_fecha: e.target.value })} /></label>}
        </div>
      </div>
      <Aviso>{error}</Aviso>
      <button className="btn-turquesa" disabled={enviando}>{enviando ? "Guardando…" : "Guardar y armar el calendario"}</button>
    </form>
  );
}

function Detalle({ t, cal, onCambio, onCerrar }: { t: any; cal: any; onCambio: () => void; onCerrar: () => void }) {
  const [nota, setNota] = useState(t.nota || "");
  const [cumplida, setCumplida] = useState(hoyLocal());
  const [error, setError] = useState(""); const [ok, setOk] = useState("");
  const editar = cal.puede_editar;
  async function hacer(f: () => Promise<any>, msg: string) {
    setError(""); setOk("");
    try { await f(); setOk(msg); onCambio(); } catch (x: any) { setError(x.message); }
  }
  const put = (cuerpo: any, msg: string) => hacer(() => api.put(`/rh/cumplimiento/tareas/${t.id}`, cuerpo), msg);
  async function subir(e: React.ChangeEvent<HTMLInputElement>) {
    const a = e.target.files?.[0]; e.target.value = "";
    if (!a) return;
    const d = new FormData(); d.append("archivo", a);
    await hacer(() => api.subir(`/rh/cumplimiento/tareas/${t.id}/evidencias`, d), "Evidencia guardada.");
  }
  async function ver(id: number) {
    try { const { blob } = await api.blob(`/rh/cumplimiento/evidencias/${id}`); window.open(URL.createObjectURL(blob), "_blank", "noopener"); }
    catch (x: any) { setError(x.message); }
  }
  return (
    <Modal titulo={t.titulo} onCerrar={onCerrar} ancho="max-w-2xl">
      <div className="space-y-4 p-5 text-sm">
        <div className="flex flex-wrap items-center gap-2"><Chip e={ESTADO[t.estado]} /><span className="font-semibold text-marino">{cuando(t)}</span>
          {t.estado !== "revisar" && <span className="text-slate-500">· Fecha límite: {fecha(t.vence)}</span>}</div>
        {t.que_hacer && <div><p className="etiqueta">Qué hay que hacer</p><p className="text-slate-700">{t.que_hacer}</p></div>}
        {t.evidencia && <div><p className="etiqueta">Qué guardar como prueba</p><p className="text-slate-700">{t.evidencia}</p></div>}
        {t.fundamento && <div className="rounded-lg bg-crema p-3"><p className="etiqueta">Fundamento{t.autoridad ? ` · ${t.autoridad}` : ""}</p><p className="text-slate-600">{t.fundamento}</p></div>}

        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block"><span className="etiqueta">Responsable</span>
            <select className="campo" disabled={!editar} value={t.responsable_id || ""} onChange={(e) => put(e.target.value ? { responsable_id: Number(e.target.value) } : { quitar_responsable: true }, "Responsable guardado.")}>
              <option value="">Los administradores</option>{cal.equipo.map((x: any) => <option key={x.id} value={x.id}>{x.nombre}</option>)}</select>
            <span className="mt-1 block text-xs text-slate-500">Recibe el aviso en el celular 15, 7 y 1 día antes.</span></label>
          <label className="block"><span className="etiqueta">Nota</span>
            <textarea className="campo" rows={2} disabled={!editar} value={nota} maxLength={4000} onChange={(e) => setNota(e.target.value)}
              onBlur={() => nota !== (t.nota || "") && put({ nota }, "Nota guardada.")} /></label>
        </div>

        <div>
          <p className="etiqueta">Evidencias ({t.evidencias.length})</p>
          {t.evidencias.length === 0 && <p className="text-slate-500">Aún no hay archivos. Suba el acuse, el acta o el recibo (PDF, JPG o PNG, hasta 10 MB).</p>}
          <ul className="divide-y divide-crema-300">{t.evidencias.map((e: any) => (
            <li key={e.id} className="flex items-center justify-between gap-2 py-1.5">
              <button className="truncate text-left font-semibold text-turquesa-700 underline" onClick={() => ver(e.id)}>{e.nombre}</button>
              {editar && <button className="text-xs text-red-700 hover:underline" onClick={() => hacer(() => api.borrar(`/rh/cumplimiento/evidencias/${e.id}`), "Archivo quitado.")}>Quitar</button>}
            </li>))}</ul>
          {editar && <label className="btn-sec mt-2 inline-flex cursor-pointer">Subir evidencia<input type="file" className="sr-only" accept="application/pdf,image/jpeg,image/png" onChange={subir} /></label>}
        </div>

        <Aviso>{error}</Aviso><Aviso tipo="ok">{ok}</Aviso>
        {editar && <div className="flex flex-wrap items-end gap-2 border-t border-crema-300 pt-4">
          {t.estado === "cumplida" || t.estado === "no_aplica"
            ? <button className="btn-sec" onClick={() => put({ estado: "pendiente" }, "Se reabrió.")}>Reabrir</button>
            : <>
              <label className="block"><span className="etiqueta">Se cumplió el</span>
                <input type="date" className="campo py-1.5" max={hoyLocal()} value={cumplida} onChange={(e) => setCumplida(e.target.value)} /></label>
              <button className="btn-turquesa" onClick={() => put({ estado: "cumplida", cumplida_en: cumplida }, "¡Listo! Quedó como cumplida.")}>Marcar como cumplida</button>
              <button className="btn-sec" onClick={() => put({ estado: "no_aplica" }, "Marcada como «no aplica».")}>No aplica</button>
            </>}
        </div>}
      </div>
    </Modal>
  );
}

function NuevaPropia({ cal, onListo, onCerrar }: { cal: any; onListo: () => void; onCerrar: () => void }) {
  const [f, setF] = useState({ titulo: "", descripcion: "", repeticion: "anual", primera_fecha: "" });
  const [error, setError] = useState("");
  async function guardar(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try { await api.post("/rh/cumplimiento/propias", { ...f, empresa_id: cal.empresa.id, descripcion: f.descripcion || null }); onListo(); }
    catch (x: any) { setError(x.message); }
  }
  return (
    <Modal titulo="Agregar una obligación propia" onCerrar={onCerrar}>
      <form onSubmit={guardar} className="space-y-3 p-5 text-sm">
        <p className="text-slate-600">Por ejemplo: licencia de funcionamiento, protección civil, renovación de un contrato o de un seguro.</p>
        <label className="block"><span className="etiqueta">Nombre</span><input className="campo" required minLength={3} maxLength={200} value={f.titulo} onChange={(e) => setF({ ...f, titulo: e.target.value })} /></label>
        <label className="block"><span className="etiqueta">Qué hay que hacer (opcional)</span><textarea className="campo" rows={2} maxLength={2000} value={f.descripcion} onChange={(e) => setF({ ...f, descripcion: e.target.value })} /></label>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block"><span className="etiqueta">Se repite</span>
            <select className="campo" value={f.repeticion} onChange={(e) => setF({ ...f, repeticion: e.target.value })}>
              {Object.entries(cal.repeticiones).map(([k, v]: any) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label className="block"><span className="etiqueta">{f.repeticion === "unica" ? "Fecha límite" : "Primera fecha límite"}</span>
            <input className="campo" type="date" required value={f.primera_fecha} onChange={(e) => setF({ ...f, primera_fecha: e.target.value })} /></label>
        </div>
        <Aviso>{error}</Aviso>
        <button className="btn-turquesa">Agregar al calendario</button>
      </form>
    </Modal>
  );
}

function Cumplimiento() {
  const sp = useSearchParams();
  const [empresa, setEmpresa] = useState(sp.get("empresa") || "");
  const [cal, setCal] = useState<any>(null);
  const [error, setError] = useState("");
  const [filtro, setFiltro] = useState<Filtro>("pendientes");
  const [abierta, setAbierta] = useState<number | null>(null);
  const [verPerfil, setVerPerfil] = useState(false);
  const [nueva, setNueva] = useState(false);
  const cargar = useCallback(() => {
    api.get(`/rh/cumplimiento${empresa ? `?empresa=${empresa}` : ""}`).then((r) => { setCal(r); setError(""); }).catch((e) => setError(e.message));
  }, [empresa]);
  useEffect(() => { cargar(); }, [cargar]);

  const visibles = useMemo(() => (cal?.tareas || []).filter((t: any) =>
    filtro === "todas" ? true : filtro === "cumplidas" ? ["cumplida", "no_aplica"].includes(t.estado) : ["vencida", "revisar", "por_vencer", "pendiente"].includes(t.estado)), [cal, filtro]);
  const grupos = useMemo(() => {
    const g: [string, any[]][] = [];
    const orden = (t: any) => (t.estado === "vencida" ? 0 : t.estado === "revisar" ? 1 : 2);
    for (const t of [...visibles].sort((a: any, b: any) => orden(a) - orden(b))) {
      const [a, mes] = t.vence.split("-");
      const clave = t.estado === "vencida" ? "Vencidas" : t.estado === "revisar" ? "Revise que ya estén hechas" : `${MESES[Number(mes) - 1]} ${a}`;
      const ult = g[g.length - 1];
      if (ult && ult[0] === clave) ult[1].push(t); else g.push([clave, [t]]);
    }
    return g;
  }, [visibles]);

  if (!cal) return <Shell><Aviso>{error}</Aviso>{!error && <p className="text-sm text-slate-500">Cargando…</p>}</Shell>;
  const r = cal.resumen;
  const detalle = cal.tareas.find((t: any) => t.id === abierta);
  const sinPerfil = !cal.perfil.configurado;
  return (
    <Shell>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div><p className="text-xs font-bold uppercase tracking-[0.14em] text-turquesa-700"><Link href="/rh" className="hover:underline">Recursos humanos</Link></p>
          <h1 className="text-3xl font-extrabold text-marino">Calendario de cumplimiento</h1>
          <p className="mt-1 max-w-3xl text-sm text-slate-500">Las obligaciones laborales y de seguridad social de la empresa, con su fecha límite, su fundamento y la evidencia de que se cumplieron. Le avisamos al celular antes de que venzan.</p></div>
        <div className="flex flex-wrap items-center gap-2">
          {cal.empresas.length > 1 && <select className="campo w-auto py-1.5 text-sm" aria-label="Empresa" value={cal.empresa.id} onChange={(e) => setEmpresa(e.target.value)}>
            {cal.empresas.map((x: any) => <option key={x.id} value={x.id}>{x.nombre}{x.propia ? " (propia)" : ""}</option>)}</select>}
          {cal.puede_editar && <button className="btn-sec" onClick={() => setVerPerfil(true)}>Datos de la empresa</button>}
          {cal.puede_editar && <button className="btn-turquesa" onClick={() => setNueva(true)}>+ Obligación propia</button>}
        </div>
      </div>
      <div className="mb-4 space-y-2"><Aviso>{error}</Aviso>
        {sinPerfil && <Aviso tipo="alerta">Primero cuéntenos de la empresa (trabajadores, tipo de persona y REPSE) para armar su calendario completo. {cal.puede_editar &&
          <button className="font-semibold underline" onClick={() => setVerPerfil(true)}>Capturar datos</button>}</Aviso>}</div>

      <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
        {([["vencida", "Vencidas", "text-red-700"], ["revisar", "Por revisar", "text-marino"], ["por_vencer", "Vencen en 15 días", "text-amber-700"], ["pendiente", "Más adelante", "text-marino"], ["cumplida", "Cumplidas", "text-emerald-700"]] as const).map(([k, t, c]) => (
          <div key={k} className="tarjeta p-4"><p className={`text-3xl font-extrabold ${c}`}>{r[k]}</p><p className="text-sm text-slate-500">{t}</p></div>))}
      </div>

      <div className="mb-3 flex flex-wrap gap-2" role="tablist">
        {([["pendientes", "Por cumplir"], ["cumplidas", "Cumplidas"], ["todas", "Todas"]] as [Filtro, string][]).map(([k, t]) => (
          <button key={k} role="tab" aria-selected={filtro === k} onClick={() => setFiltro(k)}
            className={`rounded-full px-4 py-2 text-sm font-semibold ${filtro === k ? "bg-marino text-white" : "bg-crema text-marino hover:bg-crema-300"}`}>{t}</button>))}
      </div>

      {grupos.length === 0 && <div className="tarjeta p-6 text-sm text-slate-500">{filtro === "cumplidas" ? "Todavía no hay obligaciones cumplidas." : "No hay obligaciones por cumplir. 🎉"}</div>}
      <div className="space-y-5">{grupos.map(([g, ts]) => (
        <section key={g} aria-label={g}>
          <h2 className={`mb-2 text-xs font-bold uppercase tracking-wider ${g === "Vencidas" ? "text-red-700" : "text-slate-500"}`}>{g}</h2>
          <ul className="tarjeta divide-y divide-crema-300 overflow-hidden">{ts.map((t: any) => (
            <li key={t.id}><button className="flex w-full flex-wrap items-center gap-3 px-4 py-3 text-left hover:bg-crema/60" onClick={() => setAbierta(t.id)}>
              <span className="w-16 shrink-0 text-center">{t.estado === "revisar" ? <span className="text-2xl" aria-hidden>📋</span> : <>
                <span className="block text-xl font-extrabold leading-none text-marino">{t.vence.slice(8)}</span>
                <span className="text-[11px] uppercase text-slate-500">{MESES[Number(t.vence.slice(5, 7)) - 1].slice(0, 3)}</span></>}</span>
              <span className="min-w-0 flex-1"><span className="block font-semibold text-marino">{t.titulo}</span>
                <span className="block text-xs text-slate-500">{cuando(t)}{t.autoridad ? ` · ${t.autoridad}` : ""}{t.responsable ? ` · ${t.responsable}` : ""}{t.evidencias.length ? ` · 📎 ${t.evidencias.length}` : ""}</span></span>
              <Chip e={ESTADO[t.estado]} />
            </button></li>))}</ul>
        </section>))}</div>

      <details className="tarjeta mt-6 p-4 text-sm">
        <summary className="cursor-pointer font-semibold text-marino">Qué obligaciones revisa Nomira y por qué</summary>
        <ul className="mt-3 space-y-1">{cal.aplicables.map((a: any) => (
          <li key={a.clave} className={a.aplica ? "text-slate-700" : "text-slate-400"}>{a.aplica ? "✓" : "—"} {a.titulo}{a.motivo ? ` · ${a.motivo}` : ""}</li>))}</ul>
        <p className="mt-3 text-xs text-slate-500">Calendario de apoyo con las obligaciones laborales y de seguridad social más comunes, según la ley vigente al {cal.revisado}. No sustituye la revisión de su abogado o contador ni incluye obligaciones fiscales, estatales o municipales: agréguelas como «obligación propia».</p>
      </details>

      {verPerfil && <Modal titulo="Datos de la empresa" onCerrar={() => setVerPerfil(false)} ancho="max-w-2xl"><div className="p-5">
        <Perfil cal={cal} onGuardado={() => { setVerPerfil(false); cargar(); }} /></div></Modal>}
      {nueva && <NuevaPropia cal={cal} onCerrar={() => setNueva(false)} onListo={() => { setNueva(false); cargar(); }} />}
      {detalle && <Detalle key={detalle.id} t={detalle} cal={cal} onCambio={cargar} onCerrar={() => setAbierta(null)} />}
    </Shell>
  );
}

export default function Pagina() {
  return <Suspense><Cumplimiento /></Suspense>;
}
