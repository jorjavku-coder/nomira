"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { mxn } from "@/lib/api";

/** Reporte explicado de la calculadora de jornada. Gratis, a cambio de nombre y correo: el servidor recalcula, arma
 *  el reporte (empresa o trabajador), lo manda por correo y lo devuelve para verlo aquí. Si la persona lo pide y lo
 *  autoriza, un despacho de la red de Nomira de su estado la contacta. */

export type TurnoR = { trabaja: boolean; entrada: string; salida: string; comida: string };

type Props = { datos: any; turnos: TurnoR[] | null; salePorComida: boolean };

export default function ReporteJornada({ datos, turnos, salePorComida }: Props) {
  const [perfil, setPerfil] = useState<"empresa" | "trabajador">("empresa");
  const [f, setF] = useState({ nombre: "", email: "", telefono: "", estado: "", sitio_web: "" });
  const [acepta, setAcepta] = useState(false);
  const [abogado, setAbogado] = useState(false);
  const [contacto, setContacto] = useState(false);
  const [estados, setEstados] = useState<[string, string][]>([]);
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState("");
  const [r, setR] = useState<any>(null);
  useEffect(() => {  // los mismos estados que usa la red de abogados
    fetch("/api/publico/abogados?estado=CMX").then((x) => x.json()).then((j) => j.estados && setEstados(Object.entries(j.estados) as [string, string][])).catch(() => {});
  }, []);
  const clave = JSON.stringify(datos);
  useEffect(() => { setR(null); }, [clave]);  // si cambia el horario, el reporte anterior ya no aplica
  const s = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });

  async function pedir(e: React.FormEvent) {
    e.preventDefault();
    setError(""); setOcupado(true);
    try {
      const res = await fetch("/api/publico/jornada/reporte", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
        ...datos, perfil, nombre: f.nombre, email: f.email, telefono: f.telefono || null, acepta, sitio_web: f.sitio_web || null,
        turnos: turnos ? turnos.map((t) => ({ trabaja: t.trabaja, entrada: t.entrada, salida: t.salida, comida: Number(t.comida) || 0 })) : null,
        sale_a_comer: salePorComida, quiere_abogado: abogado, estado: abogado ? f.estado || null : null, acepta_contacto: abogado && contacto }) });
      const j = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(typeof j.detail === "string" ? j.detail : "No se pudo enviar. Revise los datos.");
      setR(j);
    } catch (err: any) { setError(err.message); } finally { setOcupado(false); }
  }

  const imprimir = () => {
    document.body.classList.add("solo-reporte");
    const quitar = () => { document.body.classList.remove("solo-reporte"); window.removeEventListener("afterprint", quitar); };
    window.addEventListener("afterprint", quitar);
    window.print();
  };

  if (!r?.reporte) return (
    <form onSubmit={pedir} className="tarjeta space-y-3 p-5 text-sm print:hidden" aria-label="Pedir el reporte explicado">
      <div><p className="font-bold text-marino">Reciba su reporte explicado, gratis</p>
        <p className="mt-0.5 text-slate-600">En palabras sencillas: qué está bien, qué hay que atender y qué hacer. Se lo mandamos por correo y lo ve aquí mismo.</p></div>
      <div className="flex rounded-xl bg-crema p-1" role="radiogroup" aria-label="El reporte es para">
        {([["empresa", "Soy empresa o patrón"], ["trabajador", "Soy trabajador"]] as const).map(([k, t]) => (
          <button key={k} type="button" role="radio" aria-checked={perfil === k} onClick={() => setPerfil(k)}
            className={`flex-1 rounded-lg px-3 py-1.5 font-semibold ${perfil === k ? "bg-white text-marino shadow-sm" : "text-slate-500"}`}>{t}</button>))}
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        <label className="block"><span className="etiqueta">Su nombre</span><input className="campo" required minLength={2} maxLength={120} autoComplete="name" value={f.nombre} onChange={s("nombre")} /></label>
        <label className="block"><span className="etiqueta">Correo</span><input className="campo" type="email" required autoComplete="email" value={f.email} onChange={s("email")} /></label>
        <label className="block sm:col-span-2"><span className="etiqueta">WhatsApp (opcional)</span><input className="campo" inputMode="tel" autoComplete="tel" maxLength={30} value={f.telefono} onChange={s("telefono")} /></label>
        <input className="hidden" tabIndex={-1} autoComplete="off" aria-hidden value={f.sitio_web} onChange={s("sitio_web")} />
      </div>
      <label className="flex items-start gap-2"><input type="checkbox" className="mt-0.5 h-4 w-4 accent-turquesa" checked={abogado} onChange={(e) => setAbogado(e.target.checked)} />
        <span><b className="text-marino">Quiero que un abogado revise mi caso</b> <span className="block text-xs text-slate-500">Un despacho de la red de Nomira de su estado le contacta. Sin compromiso.</span></span></label>
      {abogado && <div className="space-y-2 rounded-xl bg-crema p-3">
        <label className="block"><span className="etiqueta">Su estado</span><select className="campo" required value={f.estado} onChange={s("estado")}>
          <option value="">Elija…</option>{estados.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
        <label className="flex items-start gap-2 text-xs"><input type="checkbox" required className="mt-0.5 h-4 w-4 accent-turquesa" checked={contacto} onChange={(e) => setContacto(e.target.checked)} />
          <span>Autorizo que Nomira comparta mi nombre, mis datos de contacto y el resumen de este cálculo con un despacho de su red para que me contacte.</span></label>
      </div>}
      <label className="flex items-start gap-2 text-xs text-slate-600"><input type="checkbox" required className="mt-0.5 h-4 w-4 accent-turquesa" checked={acepta} onChange={(e) => setAcepta(e.target.checked)} />
        <span>Acepto el <Link href="/legal/privacidad" target="_blank" className="font-semibold text-turquesa-700 underline">Aviso de privacidad</Link>: usarán mi correo para enviarme este reporte. No me mandarán publicidad.</span></label>
      {error && <p role="alert" className="rounded-xl bg-red-50 p-3 text-red-700">{error}</p>}
      <button className="btn-turquesa w-full py-2.5" disabled={ocupado}>{ocupado ? "Preparando su reporte…" : "Ver y recibir mi reporte"}</button>
    </form>
  );

  const rep = r.reporte;
  const tono = rep.veredicto.tono === "bien" ? "bg-emerald-50 text-emerald-900" : rep.veredicto.tono === "mal" ? "bg-red-50 text-red-900" : "bg-amber-50 text-amber-900";
  return (
    <section id="reporte-jornada" className="tarjeta overflow-hidden" aria-label="Reporte explicado">
      <style>{`@media print { body.solo-reporte * { visibility: hidden !important; } body.solo-reporte #reporte-jornada, body.solo-reporte #reporte-jornada * { visibility: visible !important; }
        body.solo-reporte #reporte-jornada { position: absolute; inset: 0 auto auto 0; width: 100%; box-shadow: none; border: 0; } }`}</style>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-crema-300 bg-crema/60 p-3 text-sm print:hidden">
        <span className="font-semibold text-emerald-800">{r.enviado ? `✓ También se lo mandamos a ${f.email}` : "No pudimos mandarlo por correo; puede imprimirlo o guardarlo aquí."}</span>
        <button type="button" className="btn-sec px-3 py-1.5" onClick={imprimir}>Imprimir o guardar en PDF</button>
      </div>
      <div className="space-y-5 p-5 text-sm leading-relaxed text-slate-700">
        {r.abogado && <p className={`rounded-xl p-3 print:hidden ${r.abogado.asignado ? "bg-turquesa-50 text-marino" : "bg-amber-50 text-amber-900"}`}>{r.abogado.asignado
          ? <>Listo: <b>{r.abogado.despacho}</b> recibió su caso y le contactará pronto.</>
          : <>Su reporte sí se envió, pero en este momento no hay un despacho disponible en su estado. Sus datos no se compartieron.</>}</p>}
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Reporte {rep.perfil === "empresa" ? "para la empresa" : "para el trabajador"} · jornada de 2026 a 2030</p>
          <p className={`mt-2 rounded-xl p-3 font-semibold ${tono}`}>{rep.veredicto.texto}</p>
        </div>
        <div><h3 className="font-bold text-marino">El horario revisado</h3>
          <ul className="mt-1 list-disc pl-5">{rep.horario.map((x: string) => <li key={x}>{x}</li>)}</ul>
          <p className="mt-1">Total: <b>{Number(rep.total).toLocaleString("es-MX")} horas a la semana</b>, jornada {rep.tipo_jornada}{rep.trabajadores > 1 ? `, ${rep.trabajadores.toLocaleString("es-MX")} personas con este horario` : ""}.</p></div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><h3 className="font-bold text-emerald-800">✓ Lo que está bien</h3>
            {rep.bueno.length ? <ul className="mt-1 list-disc space-y-1 pl-5">{rep.bueno.map((x: string) => <li key={x}>{x}</li>)}</ul> : <p className="mt-1 text-slate-500">—</p>}</div>
          <div><h3 className="font-bold text-red-800">✗ Lo que hay que atender</h3>
            {rep.atender.length ? <ul className="mt-1 list-disc space-y-1 pl-5">{rep.atender.map((x: string) => <li key={x}>{x}</li>)}</ul> : <p className="mt-1 text-slate-500">Nada por ahora.</p>}</div>
        </div>
        <div><h3 className="font-bold text-marino">{rep.perfil === "empresa" ? "Qué hacer" : "Qué puede hacer usted"}</h3>
          <ol className="mt-1 list-decimal space-y-1.5 pl-5">{rep.hacer.map((x: any) => <li key={x.titulo}><b>{x.titulo}</b> {x.texto}</li>)}</ol></div>
        {!r.abogado && <p className="print:hidden"><button type="button" className="font-semibold text-turquesa-700 underline" onClick={() => { setR(null); setAbogado(true); }}>
          ¿Quiere que un abogado revise su caso? Pídalo aquí</button></p>}
        <p className="border-t border-crema-300 pt-3 text-xs text-slate-500">Reporte orientativo hecho con los datos capturados en nomirasoft.com/calculadora-jornada.
          No es asesoría legal: confírmelo con un abogado. Valor de la hora usado: {mxn(rep.valor_hora)}. Fundamento: {rep.fundamento}</p>
      </div>
    </section>
  );
}
