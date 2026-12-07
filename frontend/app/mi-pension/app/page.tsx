"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import Logo from "@/components/Logo";
import { mxn } from "@/lib/api";

/** «Mi pensión ISSEMYM»: app del pensionado (cliente final, no despacho). Sesión propia en sessionStorage. */
const CLAVE = "nomira_mi_pension";

async function api(ruta: string, opciones: RequestInit = {}) {
  let sesion = "";
  try { sesion = sessionStorage.getItem(CLAVE) || ""; } catch { /* sin almacenamiento */ }
  const headers: Record<string, string> = { ...(opciones.headers as Record<string, string> || {}) };
  if (sesion) headers["X-Sesion"] = sesion;
  if (opciones.body && !(opciones.body instanceof FormData)) headers["Content-Type"] = "application/json";
  const r = await fetch(`/api/mi-pension${ruta}`, { ...opciones, headers });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) { try { sessionStorage.removeItem(CLAVE); } catch { /* */ } }
  if (!r.ok) throw Object.assign(new Error(typeof j.detail === "string" ? j.detail : "Algo salió mal. Intente de nuevo."), { status: r.status });
  return j;
}

function Aviso({ tipo = "info", children }: { tipo?: "info" | "error" | "ok"; children: React.ReactNode }) {
  const c = tipo === "error" ? "bg-red-50 text-red-800" : tipo === "ok" ? "bg-turquesa/10 text-marino" : "bg-white text-slate-700";
  return <p role={tipo === "error" ? "alert" : "status"} className={`rounded-xl p-4 text-base ${c}`}>{children}</p>;
}

function Entrar({ listo }: { listo: () => void }) {
  const [email, setEmail] = useState("");
  const [acepto, setAcepto] = useState(false);
  const [codigo, setCodigo] = useState("");
  const [enviado, setEnviado] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);
  async function pedir() {
    setError(""); setOcupado(true);
    try { const r = await api("/codigo", { method: "POST", body: JSON.stringify({ email, acepto_privacidad: acepto }) }); setEnviado(r.email); }
    catch (e: any) { setError(e.message); } finally { setOcupado(false); }
  }
  async function verificar() {
    setError(""); setOcupado(true);
    try {
      const r = await api("/verificar", { method: "POST", body: JSON.stringify({ email, codigo }) });
      try { sessionStorage.setItem(CLAVE, r.sesion); } catch { /* */ }
      listo();
    } catch (e: any) { setError(e.message); } finally { setOcupado(false); }
  }
  return (
    <section className="tarjeta mx-auto max-w-lg space-y-4 p-6" aria-label="Entrar">
      <h1 className="font-marca text-2xl font-bold text-marino">Entre a «Mi pensión»</h1>
      {!enviado ? <>
        <label className="block"><span className="etiqueta">Su correo electrónico</span>
          <input type="email" autoComplete="email" className="campo py-3 text-lg" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label className="flex items-start gap-3 text-base"><input type="checkbox" className="mt-1 h-5 w-5" checked={acepto} onChange={(e) => setAcepto(e.target.checked)} />
          <span>Leí y acepto el <Link href="/mi-pension/privacidad" target="_blank" className="underline">aviso de privacidad</Link>.</span></label>
        <button className="btn-turquesa w-full py-3 text-lg" disabled={ocupado || !email} onClick={pedir}>Enviarme mi código</button>
        <p className="text-sm text-slate-500">Si ya tiene cuenta, no necesita volver a marcar la casilla.</p>
      </> : <>
        <Aviso tipo="ok">Le enviamos un código de 6 números a <b>{enviado}</b>. Revise también su carpeta de correo no deseado.</Aviso>
        <label className="block"><span className="etiqueta">Código</span>
          <input inputMode="numeric" autoComplete="one-time-code" className="campo py-3 text-center text-2xl tracking-widest" value={codigo} onChange={(e) => setCodigo(e.target.value.replace(/\D/g, "").slice(0, 6))} /></label>
        <button className="btn-turquesa w-full py-3 text-lg" disabled={ocupado || codigo.length < 6} onClick={verificar}>Entrar</button>
        <button className="w-full text-base text-turquesa-700 underline" onClick={() => { setEnviado(null); setCodigo(""); }}>Usar otro correo o pedir otro código</button>
      </>}
      {error && <Aviso tipo="error">{error}</Aviso>}
    </section>
  );
}

function Organizados({ o, quitar }: { o: any; quitar?: (talonId: number) => void }) {
  const porAnio: Record<number, any[]> = {};
  for (const p of o.periodos) (porAnio[p.anio] = porAnio[p.anio] || []).push(p);
  const anios = Object.keys(porAnio).map(Number).sort();
  if (!o.periodos.length && !o.sin_periodo.length) return null;
  return (
    <div className="space-y-3">
      {anios.map((a) => {
        const tot = o.por_anio.find((x: any) => x.anio === a);
        return (
          <div key={a} className="tarjeta overflow-hidden">
            <div className="flex flex-wrap items-baseline justify-between gap-2 bg-marino px-4 py-2 text-white">
              <p className="font-semibold">{a}</p>
              {tot && <p className="text-sm text-white/80">{tot.talones} {tot.talones === 1 ? "talón" : "talones"} · neto {mxn(tot.neto)} · ISR {mxn(tot.isr)}</p>}
            </div>
            <ul className="divide-y divide-crema-300">{porAnio[a].map((p: any, i: number) => (
              <li key={`${p.talon_id}-${p.pagina}-${i}`} className={`flex flex-wrap items-center justify-between gap-2 px-4 py-3 ${p.duplicado ? "bg-crema/60 text-slate-500" : ""}`}>
                <div>
                  <p className="font-semibold text-marino first-letter:uppercase">{p.etiqueta}</p>
                  <p className="text-sm text-slate-500">{p.archivo}{p.aguinaldo ? " · incluye aguinaldo" : ""}{p.duplicado ? " · repetido: no se cuenta dos veces" : ""}</p>
                </div>
                <div className="text-right text-base">
                  <p>Neto {mxn(p.neto)}</p>
                  {Number(p.isr) > 0 && <p className="text-sm text-red-700">ISR {mxn(p.isr)}</p>}
                  {quitar && <button className="text-sm text-red-700 underline" onClick={() => quitar(p.talon_id)}>Quitar</button>}
                </div>
              </li>))}</ul>
          </div>);
      })}
      {o.faltantes.length > 0 && <Aviso>Faltan talones de: {o.faltantes.join(", ")}. Si los tiene, súbalos para que la revisión quede completa.</Aviso>}
      {o.sin_periodo.length > 0 && <Aviso>No pudimos ubicar el periodo de: {o.sin_periodo.join(", ")}.</Aviso>}
    </div>
  );
}

function Historial() {
  const [o, setO] = useState<any>(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/historial").then(setO).catch((e) => setError(e.message)); }, []);
  if (error) return <Aviso tipo="error">{error}</Aviso>;
  if (!o) return <p>Cargando…</p>;
  return (
    <section className="space-y-3">
      <h2 className="font-marca text-2xl font-bold text-marino">Mi historial de talones</h2>
      <p className="text-base text-slate-600">Todos los talones que ha subido, acomodados por año, mes y quincena.</p>
      {o.periodos.length ? <Organizados o={o} /> : <Aviso>Todavía no ha subido talones.</Aviso>}
    </section>
  );
}

function Informe({ inf }: { inf: any }) {
  return (
    <div className="space-y-4">
      <h2 className="font-marca text-2xl font-bold text-marino">Su informe</h2>
      <div className="space-y-3">{inf.hallazgos.map((h: any, i: number) => (
        <div key={i} className={`rounded-xl border p-4 ${h.nivel === "revisar" ? "border-amber-300 bg-amber-50" : "border-crema-300 bg-white"}`}>
          <p className="font-semibold text-marino">{h.nivel === "revisar" ? "Conviene revisar: " : ""}{h.titulo}</p>
          <p className="mt-1 text-base text-slate-700">{h.texto}</p></div>))}</div>
      {inf.talones.map((t: any, i: number) => (
        <div key={i} className="tarjeta overflow-hidden">
          <p className="bg-marino px-4 py-2 font-semibold text-white">{t.periodo}</p>
          <table className="w-full text-base"><tbody>
            {t.filas.map((f: any, j: number) => (
              <tr key={j} className="border-t border-crema-300"><td className="px-4 py-2 text-slate-500">{f.tipo === "deduccion" ? "Descuento" : "Pago"}</td>
                <td className="px-2 py-2">{f.concepto || f.clave}</td><td className={`px-4 py-2 text-right font-semibold ${f.tipo === "deduccion" ? "text-red-700" : ""}`}>{mxn(f.importe)}</td></tr>))}
            <tr className="border-t-2 border-marino/20"><td colSpan={2} className="px-4 py-2 font-semibold">Neto</td><td className="px-4 py-2 text-right font-bold">{mxn(t.neto)}</td></tr>
          </tbody></table>
        </div>))}
      {inf.no_leidos.length > 0 && <Aviso>No pudimos leer: {inf.no_leidos.join(", ")}.</Aviso>}
      <p className="text-sm text-slate-500">{inf.aviso} Fundamento: {inf.fundamento}</p>
      <button className="rounded-full border border-marino/20 px-5 py-2 font-semibold print:hidden" onClick={() => window.print()}>Imprimir o guardar en PDF</button>
    </div>
  );
}

function Abogado({ rid, listo }: { rid: number; listo: () => void }) {
  const [abierto, setAbierto] = useState(false);
  const [f, setF] = useState({ nombre: "", telefono: "", mensaje: "", autorizo_compartir: false });
  const [error, setError] = useState("");
  const [hecho, setHecho] = useState("");
  async function enviar() {
    setError("");
    try { const r = await api(`/revisiones/${rid}/abogado`, { method: "POST", body: JSON.stringify(f) }); setHecho(r.mensaje); listo(); }
    catch (e: any) { setError(e.message); }
  }
  if (hecho) return <Aviso tipo="ok">{hecho}</Aviso>;
  if (!abierto) return <button className="btn-turquesa px-5 py-3 text-lg print:hidden" onClick={() => setAbierto(true)}>Quiero que un abogado me contacte</button>;
  return (
    <div className="tarjeta space-y-3 p-5 print:hidden">
      <p className="font-semibold text-marino">Un abogado aliado le escribirá o llamará</p>
      <p className="text-base text-slate-600">Es un abogado independiente de Nomira. Sus honorarios los acuerda directamente con él; Nomira no le cobra a usted por este contacto.</p>
      <label className="block"><span className="etiqueta">Su nombre</span><input className="campo py-3 text-lg" value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></label>
      <label className="block"><span className="etiqueta">Teléfono (opcional)</span><input inputMode="tel" className="campo py-3 text-lg" value={f.telefono} onChange={(e) => setF({ ...f, telefono: e.target.value })} /></label>
      <label className="block"><span className="etiqueta">¿Qué le preocupa? (opcional)</span><textarea className="campo min-h-24 text-base" value={f.mensaje} onChange={(e) => setF({ ...f, mensaje: e.target.value })} /></label>
      <label className="flex items-start gap-3 text-base"><input type="checkbox" className="mt-1 h-5 w-5" checked={f.autorizo_compartir} onChange={(e) => setF({ ...f, autorizo_compartir: e.target.checked })} />
        <span>Autorizo que Nomira comparta mi nombre, teléfono, correo y el resumen de este informe con el abogado aliado para que me contacte.</span></label>
      <button className="btn-turquesa w-full py-3 text-lg" disabled={!f.nombre || !f.autorizo_compartir} onClick={enviar}>Enviar</button>
      {error && <Aviso tipo="error">{error}</Aviso>}
    </div>
  );
}

function Revision({ rid, actualizar }: { rid: number; actualizar: () => void }) {
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState("");
  const [subiendo, setSubiendo] = useState(false);
  const cargar = useCallback(async () => { try { setR(await api(`/revisiones/${rid}`)); } catch (e: any) { setError(e.message); } }, [rid]);
  useEffect(() => { cargar(); }, [cargar]);
  useEffect(() => {  // después de pagar, Stripe avisa en segundos: se vuelve a consultar
    if (r?.estado !== "pendiente_pago") return;
    const t = setInterval(cargar, 5000);
    return () => clearInterval(t);
  }, [r?.estado, cargar]);
  async function subir(archivos: FileList | null) {
    if (!archivos) return;
    setError(""); setSubiendo(true);
    for (const a of Array.from(archivos)) {
      const fd = new FormData(); fd.append("archivo", a);
      try { setR(await api(`/revisiones/${rid}/talones`, { method: "POST", body: fd })); } catch (e: any) { setError(`${a.name}: ${e.message}`); }
    }
    setSubiendo(false);
  }
  async function quitar(tid: number) { try { setR(await api(`/revisiones/${rid}/talones/${tid}`, { method: "DELETE" })); } catch (e: any) { setError(e.message); } }
  async function pagar() { setError(""); try { window.location.href = (await api(`/revisiones/${rid}/pagar`, { method: "POST" })).url; } catch (e: any) { setError(e.message); } }
  if (!r) return error ? <Aviso tipo="error">{error}</Aviso> : <p>Cargando…</p>;
  const vp = r.vista_previa;
  const editable = r.estado === "borrador" || r.estado === "incluida";
  return (
    <section className="space-y-5">
      {(r.estado === "borrador" || r.estado === "incluida") && (
        <div className="tarjeta space-y-3 p-5 print:hidden">
          <p className="font-semibold text-marino">{r.tipo === "seguimiento" ? "Suba su talón nuevo" : "Suba sus talones (hasta 6)"}</p>
          <p className="text-base text-slate-600">En PDF o en foto clara, en el orden que sea: Nomira los acomoda por quincena, quita los repetidos y le avisa si falta alguno.</p>
          {editable ? <label className="btn-turquesa inline-block cursor-pointer px-5 py-3 text-lg">{subiendo ? "Leyendo…" : "Elegir archivos"}
            <input type="file" multiple accept="application/pdf,image/jpeg,image/png" className="sr-only" disabled={subiendo} onChange={(e) => subir(e.target.files)} /></label> : null}
          {r.talones.some((t: any) => t.estado !== "leido") && <ul className="space-y-1 text-base">{r.talones.filter((t: any) => t.estado !== "leido").map((t: any) => (
            <li key={t.id} className="flex items-center justify-between gap-2"><span>✗ {t.nombre} — no se pudo leer (no se cobra)</span>
              {r.estado === "borrador" && <button className="text-sm text-red-700 underline" onClick={() => quitar(t.id)}>Quitar</button>}</li>))}</ul>}
        </div>)}
      {r.talones.length > 0 && <Organizados o={r.organizados} quitar={r.estado === "borrador" ? quitar : undefined} />}
      {r.estado === "borrador" && vp.leidos > 0 && (
        <div className="tarjeta space-y-2 p-5">
          <p className="font-semibold text-marino">Vista previa gratis</p>
          <p className="text-base">Leímos {vp.leidos} {vp.leidos === 1 ? "talón" : "talones"}{vp.repetidos ? ` (y ${vp.repetidos} repetido${vp.repetidos === 1 ? "" : "s"} que no se cuenta${vp.repetidos === 1 ? "" : "n"})` : ""}: {vp.periodos.join(", ")}.</p>
          <p className="text-xl">ISR que le retuvieron: <b>{mxn(vp.isr_retenido)}</b>{vp.tiene_aguinaldo ? " (incluye su aguinaldo)" : ""}.</p>
          <p className="text-base text-slate-600">Su informe completo le explica cada descuento, si el ISR corresponde con la ley y qué puede hacer.</p>
          <button className="btn-turquesa w-full py-3 text-lg sm:w-auto sm:px-8" onClick={pagar}>Obtener mi informe por {mxn(r.total)}</button>
          <p className="text-sm text-slate-500">Tarjeta u OXXO, en la página segura de Stripe. IVA incluido.</p>
        </div>)}
      {r.estado === "pendiente_pago" && <Aviso>Estamos esperando la confirmación de su pago. Con tarjeta tarda unos segundos; en OXXO, hasta que el pago se acredite (puede tardar hasta un día hábil). Esta página se actualiza sola.</Aviso>}
      {r.informe && r.informe.talones.length > 0 && <>
        <Informe inf={r.informe} />
        {!r.abogado_solicitado ? <Abogado rid={r.id} listo={() => { cargar(); actualizar(); }} /> : <Aviso tipo="ok">Ya pidió que un abogado lo contacte sobre este informe.</Aviso>}
      </>}
      {error && <Aviso tipo="error">{error}</Aviso>}
    </section>
  );
}

export default function AppPension() {
  const [yo, setYo] = useState<any>(null);
  const [entrar, setEntrar] = useState(false);
  const [rid, setRid] = useState<number | null>(null);
  const [verHistorial, setVerHistorial] = useState(false);
  const [aviso, setAviso] = useState("");
  const [error, setError] = useState("");
  const cargar = useCallback(async () => {
    try { setYo(await api("/yo")); setEntrar(false); } catch (e: any) { if (e.status === 401) setEntrar(true); else setError(e.message); }
  }, []);
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    if (q.get("pago") === "ok") setAviso("Gracias. Estamos confirmando su pago; en cuanto llegue verá su informe aquí.");
    if (q.get("suscripcion") === "ok") setAviso("Gracias. Su suscripción se activará en cuanto Stripe confirme el pago.");
    if (q.get("revision")) setRid(Number(q.get("revision")));
    cargar();
  }, [cargar]);
  async function nueva(tipo: string) {
    setError("");
    try { const r = await api("/revisiones", { method: "POST", body: JSON.stringify({ tipo }) }); setRid(r.id); cargar(); } catch (e: any) { setError(e.message); }
  }
  async function suscribirse() { setError(""); try { window.location.href = (await api("/suscripcion", { method: "POST" })).url; } catch (e: any) { setError(e.message); } }
  async function cancelar() {
    try { setAviso((await api("/suscripcion/cancelar", { method: "POST" })).mensaje); cargar(); } catch (e: any) { setError(e.message); }
  }
  async function borrar() {
    try { await api("/cuenta", { method: "DELETE" }); setYo(null); setEntrar(true); setAviso("Borramos su cuenta y sus talones."); } catch (e: any) { setError(e.message); }
  }
  function salir() { try { sessionStorage.removeItem(CLAVE); } catch { /* */ } setYo(null); setEntrar(true); }
  const [confirmarBorrado, setConfirmarBorrado] = useState(false);

  return (
    <div className="min-h-screen bg-crema text-lg text-marino-900">
      <header className="border-b border-crema-300 bg-white/70 print:hidden">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/mi-pension" aria-label="Mi pensión, inicio"><Logo /></Link>
          {yo && <button className="text-base text-slate-600 underline" onClick={salir}>Salir</button>}
        </div>
      </header>
      <main className="mx-auto max-w-3xl space-y-6 px-5 py-8">
        {aviso && <Aviso tipo="ok">{aviso}</Aviso>}
        {error && <Aviso tipo="error">{error}</Aviso>}
        {entrar && <Entrar listo={cargar} />}
        {yo && <>
          <div className="print:hidden">
            <h1 className="font-marca text-3xl font-bold text-marino">Mi pensión ISSEMYM</h1>
            <p className="text-base text-slate-600">Entró como {yo.email}.</p>
          </div>
          {rid ? <>
            <button className="text-base text-turquesa-700 underline print:hidden" onClick={() => { setRid(null); cargar(); }}>← Mis revisiones</button>
            <Revision rid={rid} actualizar={cargar} />
          </> : verHistorial ? <>
            <button className="text-base text-turquesa-700 underline" onClick={() => setVerHistorial(false)}>← Mis revisiones</button>
            <Historial />
          </> : <>
            <div className="flex flex-wrap gap-3">
              <button className="btn-turquesa px-6 py-3 text-lg" onClick={() => nueva("informe")}>Revisar mis talones</button>
              {yo.revisiones.length > 0 && <button className="rounded-full border border-marino/20 px-6 py-3 font-semibold" onClick={() => setVerHistorial(true)}>Mi historial de talones</button>}
              {yo.suscripcion?.estado === "activa" && <button className="rounded-full border border-marino/20 px-6 py-3 font-semibold" onClick={() => nueva("seguimiento")}>Subir mi talón nuevo (incluido)</button>}
            </div>
            {yo.revisiones.length > 0 && <div className="tarjeta divide-y divide-crema-300">{yo.revisiones.map((r: any) => (
              <button key={r.id} className="flex w-full items-center justify-between px-5 py-4 text-left hover:bg-crema/50" onClick={() => setRid(r.id)}>
                <span>{r.tipo === "seguimiento" ? "Revisión de seguimiento" : "Informe"} · {new Date(r.creado_en).toLocaleDateString("es-MX")}</span>
                <span className="text-base text-slate-500">{({ borrador: "Sin pagar", pendiente_pago: "Pago en proceso", pagada: "Listo", incluida: "Listo" } as any)[r.estado]}</span></button>))}</div>}
            <div className="tarjeta space-y-2 p-5">
              <p className="font-semibold text-marino">Mi pensión al día · {mxn(yo.precios.mensual)} al mes</p>
              {yo.suscripcion ? <>
                <p className="text-base">Estado: {yo.suscripcion.estado === "activa" ? "activa" : "con un pago pendiente"}{yo.suscripcion.cancelar_al_final ? " · termina al final del mes pagado" : ""}.</p>
                {!yo.suscripcion.cancelar_al_final && <button className="text-base text-red-700 underline" onClick={cancelar}>Cancelar suscripción</button>}
              </> : yo.puede_suscribirse ? <>
                <p className="text-base text-slate-600">Suba cada talón nuevo y le decimos si algo cambió. Hasta 4 revisiones al mes. Se cobra con tarjeta cada mes; cancela cuando quiera.</p>
                <button className="btn-turquesa px-5 py-2" onClick={suscribirse}>Suscribirme</button>
              </> : <p className="text-base text-slate-600">Disponible después de su primer informe.</p>}
            </div>
            <details className="tarjeta p-5"><summary className="cursor-pointer font-semibold text-marino">Mis datos</summary>
              <p className="mt-2 text-base text-slate-600">Puede borrar su cuenta, sus talones y lo que leímos de ellos. Si tiene suscripción, se cancela.</p>
              {!confirmarBorrado ? <button className="mt-2 text-base text-red-700 underline" onClick={() => setConfirmarBorrado(true)}>Borrar mi cuenta</button>
                : <div className="mt-2 flex gap-3"><button className="rounded-full bg-red-700 px-4 py-2 font-semibold text-white" onClick={borrar}>Sí, borrar todo</button>
                  <button className="underline" onClick={() => setConfirmarBorrado(false)}>No</button></div>}
            </details>
          </>}
        </>}
        <p className="text-sm text-slate-500 print:hidden">Nomira no es un despacho y no da asesoría legal ni fiscal. <Link href="/mi-pension/privacidad" className="underline">Aviso de privacidad</Link>.</p>
      </main>
    </div>
  );
}
