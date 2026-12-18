"use client";
import RedesSociales from "@/components/RedesSociales";
import Link from "next/link";
import { useEffect, useState } from "react";
import CalculadorasNav from "@/components/CalculadorasNav";
import { BotonTema } from "@/components/Tema";
import Logo from "@/components/Logo";
import { mxn } from "@/lib/api";
import { CONTRATAR } from "@/lib/cta";

const PERIODOS = [["diario", "al día"], ["semanal", "a la semana"], ["quincenal", "a la quincena"], ["mensual", "al mes"]];
const NOMBRE: Record<string, string> = { diario: "al día", semanal: "a la semana", quincenal: "a la quincena", mensual: "al mes" };
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

function Campo({ e, children, ayuda }: { e: string; children: React.ReactNode; ayuda?: string }) {
  return <label className="block"><span className="etiqueta">{e}</span>{children}{ayuda && <span className="mt-0.5 block text-xs text-slate-500">{ayuda}</span>}</label>;
}

/** Calculadora pública de sueldo bruto ↔ neto (ISR, subsidio para el empleo e IMSS). No guarda nada. */
export default function SueldoNeto() {
  const hoy = new Date();
  const [f, setF] = useState({ monto: "", sentido: "bruto_a_neto", periodo: "mensual", anio: String(Math.min(2027, Math.max(2026, hoy.getFullYear()))),
    mes: String(hoy.getMonth() + 1), zona: "general", anios_servicio: "1" });
  const [res, setRes] = useState<any>(null);
  const [error, setError] = useState("");
  const pon = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const listo = Number(f.monto) > 0;
  useEffect(() => {
    if (!listo) { setRes(null); return; }
    const t = setTimeout(async () => {
      try {
        const r = await fetch("/api/publico/sueldo-neto", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ...f, anio: Number(f.anio), mes: Number(f.mes), anios_servicio: Math.max(1, Number(f.anios_servicio) || 1) }) });
        const j = await r.json();
        if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "Revise los datos.");
        setRes(j); setError("");
      } catch (e: any) { setRes(null); setError(e.message); }
    }, 350);
    return () => clearTimeout(t);
  }, [f, listo]);
  const aBruto = f.sentido === "neto_a_bruto";

  return (
    <div className="min-h-screen bg-crema">
      <header className="border-b border-crema-300 bg-white/70 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <div className="flex items-center gap-3"><BotonTema /><Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link></div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Herramienta gratuita · ISR, subsidio e IMSS · 2026 y 2027</p>
        <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Calculadora de sueldo bruto y neto</h1>
        <CalculadorasNav />
        <p className="mt-4 max-w-3xl text-slate-600">Vea cuánto le llega después de ISR, subsidio para el empleo y cuotas del IMSS, o qué sueldo bruto pedir para recibir el neto que quiere. Usa la tarifa del ISR 2026, el salario mínimo 2027 y las cuotas obreras de la Ley del Seguro Social.</p>
        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_440px]">
          <section className="tarjeta h-fit space-y-4 p-6">
            <div className="flex w-fit rounded-xl bg-crema p-1 ring-1 ring-crema-300" role="radiogroup" aria-label="Qué quiere calcular">
              {[["bruto_a_neto", "Tengo el bruto → neto"], ["neto_a_bruto", "Quiero un neto → bruto"]].map(([k, t]) => (
                <button key={k} type="button" role="radio" aria-checked={f.sentido === k} onClick={() => setF({ ...f, sentido: k })}
                  className={`rounded-lg px-4 py-2 text-sm font-semibold ${f.sentido === k ? "bg-marino text-white" : "text-slate-600"}`}>{t}</button>))}
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Campo e={aBruto ? "Sueldo neto que quiere recibir" : "Sueldo bruto"} ayuda={aBruto ? "Lo que quiere que le depositen." : "Lo que dice su contrato, antes de descuentos."}>
                <div className="flex gap-2"><input inputMode="decimal" className="campo flex-1" placeholder="p. ej. 20000" value={f.monto} onChange={pon("monto")} />
                  <select className="campo w-36" value={f.periodo} onChange={pon("periodo")} aria-label="Periodo">{PERIODOS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></div></Campo>
              <Campo e="Año y mes"><div className="flex gap-2">
                <select className="campo w-28" value={f.anio} onChange={pon("anio")} aria-label="Año"><option value="2026">2026</option><option value="2027">2027</option></select>
                <select className="campo flex-1" value={f.mes} onChange={pon("mes")} aria-label="Mes">{MESES.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}</select></div></Campo>
              <Campo e="Zona"><select className="campo" value={f.zona} onChange={pon("zona")}>
                <option value="general">Resto del país</option><option value="frontera">Zona Libre de la Frontera Norte</option></select></Campo>
              <Campo e="Años trabajando con ese patrón" ayuda="Cambia las vacaciones y, con ellas, la cuota del IMSS."><input inputMode="numeric" className="campo" value={f.anios_servicio} onChange={pon("anios_servicio")} /></Campo>
            </div>
            <div className="rounded-2xl bg-crema/60 p-4 text-sm text-slate-600">
              <p className="font-bold text-marino">Con qué se calcula</p>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                <li>ISR: tarifa mensual del art. 96 LISR (Anexo 8 de la RMF 2026).</li>
                <li>Subsidio para el empleo: 15.02 % de la UMA mensual si gana hasta $11,492.66 al mes (15.59 % en enero de 2026).</li>
                <li>IMSS: cuotas obreras de la LSS sobre su salario base de cotización, con aguinaldo de 15 días y prima vacacional de 25 %.</li>
                <li>Salario mínimo 2027: $348.12 diarios ($462.91 en la frontera norte). Quien gana solo el mínimo no paga ISR ni cuotas del IMSS.</li>
              </ul></div>
            <div className="rounded-2xl bg-turquesa-50 p-4 text-sm text-marino">
              <p className="font-bold">¿Lleva asuntos laborales?</p>
              <p className="mt-1 text-slate-600">En Nomira revisa recibos de nómina quincena por quincena y detecta descuentos de más.</p>
              <Link href={CONTRATAR} className="mt-2 inline-block font-semibold text-turquesa-700 underline">Ver planes y precios →</Link>
            </div>
          </section>
          <aside className="lg:sticky lg:top-4 lg:self-start">
            <div className="tarjeta space-y-4 p-6" aria-live="polite">
              <div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">{aBruto ? `Sueldo bruto que debe pedir ${NOMBRE[f.periodo]}` : `Sueldo neto ${NOMBRE[f.periodo]}`}</p>
                <p className="text-4xl font-black text-marino" data-prueba="resultado">{res ? mxn(aBruto ? res.bruto.periodo : res.neto.periodo) : "—"}</p>
                {res && <p className="text-xs text-slate-500">Descuentos: {res.tasa_efectiva} % del bruto</p>}</div>
              {!listo && <p className="text-sm text-slate-500">Capture el sueldo para ver el cálculo.</p>}
              {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>}
              {res && <>
                <dl className="space-y-1.5 text-sm">
                  <div className="flex justify-between gap-3"><dt>Sueldo bruto</dt><dd className="font-semibold">{mxn(res.bruto.periodo)}</dd></div>
                  {Number(res.isr.subsidio) > 0 && <div className="flex justify-between gap-3"><dt>ISR (tarifa)</dt><dd>−{mxn((Number(res.isr.tarifa) * Number(res.bruto.periodo) / Number(res.bruto.mensual)).toFixed(2))}</dd></div>}
                  {Number(res.isr.subsidio) > 0 && <div className="flex justify-between gap-3 text-emerald-700"><dt>Subsidio para el empleo</dt><dd>+{mxn((Number(res.isr.subsidio) * Number(res.bruto.periodo) / Number(res.bruto.mensual)).toFixed(2))}</dd></div>}
                  <div className="flex justify-between gap-3"><dt>ISR retenido</dt><dd className="font-semibold text-red-700">−{mxn(res.isr.retencion_periodo)}</dd></div>
                  <div className="flex justify-between gap-3"><dt>Cuotas IMSS</dt><dd className="font-semibold text-red-700">−{mxn(res.imss.total_periodo)}</dd></div>
                  <div className="flex justify-between gap-3 border-t border-crema-300 pt-1.5 text-base"><dt className="font-bold">Neto</dt><dd className="font-black text-emerald-700">{mxn(res.neto.periodo)}</dd></div>
                </dl>
                <p className="text-xs text-slate-500">Al mes: bruto {mxn(res.bruto.mensual)} → neto {mxn(res.neto.mensual)}. Al año, unos {mxn(res.neto.anual_aprox)} netos sin aguinaldo ni prima vacacional.</p>
                {res.imss.detalle.length > 0 && <details className="text-sm"><summary className="cursor-pointer font-semibold text-turquesa-700">Ver las cuotas del IMSS (al mes)</summary>
                  <p className="mt-1 text-xs text-slate-500">Salario base de cotización: {mxn(res.imss.sbc)} diarios (factor {res.imss.factor}).</p>
                  <ul className="mt-1 space-y-1">{res.imss.detalle.map((x: any) => <li key={x.concepto} className="flex justify-between gap-3 text-xs"><span>{x.concepto} ({x.porcentaje} %) · {x.fundamento}</span><b>{mxn(x.importe)}</b></li>)}</ul></details>}
                {res.avisos?.length > 0 && <ul className="space-y-1 rounded-xl bg-amber-50 p-3 text-xs text-amber-900">{res.avisos.map((a: string) => <li key={a}>• {a}</li>)}</ul>}
                <p className="text-xs text-slate-500">{res.nota}</p>
              </>}
              <p className="text-xs text-slate-500">Estimación informativa; no es asesoría fiscal. Aplica a trabajadores del apartado A con un solo patrón. No guardamos lo que capture.</p>
            </div>
          </aside>
        </div>
        <div className="mt-10 flex justify-center print:hidden"><RedesSociales /></div>
      </main>
    </div>
  );
}
