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

function Campo({ e, children, ayuda }: { e: string; children: React.ReactNode; ayuda?: string }) {
  return <label className="block"><span className="etiqueta">{e}</span>{children}{ayuda && <span className="mt-0.5 block text-xs text-slate-500">{ayuda}</span>}</label>;
}

/** Calculadora pública de aguinaldo (art. 87 LFT). No guarda nada: el servidor calcula y responde. */
export default function Aguinaldo() {
  const [f, setF] = useState({ salario: "", periodo: "mensual", anio: "2026", completo: "si", fecha_ingreso: "", dias_aguinaldo: "15" });
  const [res, setRes] = useState<any>(null);
  const [error, setError] = useState("");
  const pon = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const listo = Number(f.salario) > 0 && (f.completo === "si" || !!f.fecha_ingreso);
  useEffect(() => {
    if (!listo) { setRes(null); return; }
    const t = setTimeout(async () => {
      try {
        const cuerpo: any = { salario: f.salario, periodo: f.periodo, anio: Number(f.anio), dias_aguinaldo: Number(f.dias_aguinaldo) >= 15 ? f.dias_aguinaldo : "15" };
        if (f.completo !== "si") cuerpo.fecha_ingreso = f.fecha_ingreso;
        const r = await fetch("/api/publico/aguinaldo", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
        const j = await r.json();
        if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "Revise los datos.");
        setRes(j); setError("");
      } catch (e: any) { setRes(null); setError(e.message); }
    }, 350);
    return () => clearTimeout(t);
  }, [f, listo]);

  return (
    <div className="min-h-screen bg-crema">
      <header className="border-b border-crema-300 bg-white/70 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <div className="flex items-center gap-3"><BotonTema /><Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link></div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Herramienta gratuita · Art. 87 LFT · ISR 2026 y 2027</p>
        <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Calculadora de aguinaldo</h1>
        <CalculadorasNav />
        <p className="mt-4 max-w-3xl text-slate-600">La ley da por lo menos <b>15 días de salario</b>, que se pagan antes del 20 de diciembre. Si no trabajó el año completo, le toca la parte proporcional. Vea cuánto es, cuánto está libre de impuestos y cuánto le retendrían de ISR.</p>
        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_420px]">
          <section className="tarjeta h-fit space-y-4 p-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <Campo e="Sueldo" ayuda="Lo que gana sin descuentos.">
                <div className="flex gap-2"><input inputMode="decimal" className="campo flex-1" placeholder="p. ej. 15000" value={f.salario} onChange={pon("salario")} />
                  <select className="campo w-36" value={f.periodo} onChange={pon("periodo")} aria-label="Periodo del sueldo">{PERIODOS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></div></Campo>
              <Campo e="Año"><select className="campo" value={f.anio} onChange={pon("anio")}><option value="2026">2026</option><option value="2027">2027</option></select></Campo>
              <Campo e="¿Trabajó todo el año?"><select className="campo" value={f.completo} onChange={pon("completo")}>
                <option value="si">Sí, todo el año</option><option value="no">No, entré durante el año</option></select></Campo>
              {f.completo !== "si" && <Campo e="Fecha de ingreso"><input type="date" className="campo" value={f.fecha_ingreso} onChange={pon("fecha_ingreso")} /></Campo>}
              <Campo e="Días de aguinaldo" ayuda="Ley: 15. Ponga más si su contrato da más."><input inputMode="numeric" className="campo" value={f.dias_aguinaldo} onChange={pon("dias_aguinaldo")} /></Campo>
            </div>
            <div className="rounded-2xl bg-crema/60 p-4 text-sm text-slate-600">
              <p className="font-bold text-marino">Lo que dice la ley</p>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                <li>Mínimo 15 días de salario, pagados antes del 20 de diciembre (art. 87 LFT).</li>
                <li>Si renunció o lo despidieron, también le toca la parte proporcional.</li>
                <li>Están libres de ISR hasta 30 UMA; sobre el resto se retiene impuesto (art. 93 fr. XIV LISR).</li>
                <li>Las propuestas de subir el aguinaldo a 30 días siguen en el Congreso: hoy no son obligatorias.</li>
              </ul></div>
            <div className="rounded-2xl bg-turquesa-50 p-4 text-sm text-marino">
              <p className="font-bold">¿Es abogado o lleva la nómina de un despacho?</p>
              <p className="mt-1 text-slate-600">En Nomira calcula finiquitos y liquidaciones con cada concepto y su artículo, y revisa recibos de nómina quincena por quincena.</p>
              <Link href={CONTRATAR} className="mt-2 inline-block font-semibold text-turquesa-700 underline">Ver planes y precios →</Link>
            </div>
          </section>
          <aside className="lg:sticky lg:top-4 lg:self-start">
            <div className="tarjeta space-y-4 p-6" aria-live="polite">
              <div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Aguinaldo bruto</p>
                <p className="text-4xl font-black text-marino" data-prueba="aguinaldo">{res ? mxn(res.bruto) : "—"}</p>
                {res && <p className="text-xs text-slate-500">{res.operacion}</p>}</div>
              {!listo && <p className="text-sm text-slate-500">Capture su sueldo para ver el cálculo.</p>}
              {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>}
              {res && <>
                <div className="rounded-2xl bg-emerald-50 p-4"><p className="text-xs font-bold uppercase tracking-wider text-emerald-800">Le llega aproximadamente</p>
                  <p className="text-3xl font-black text-emerald-800">{mxn(res.neto)}</p></div>
                <dl className="space-y-1.5 text-sm">
                  <div className="flex justify-between gap-3"><dt>Días que le tocan</dt><dd className="font-semibold">{res.dias_a_pagar} de {res.dias_aguinaldo}</dd></div>
                  <div className="flex justify-between gap-3"><dt>Exento de ISR (30 UMA de {mxn(res.uma)})</dt><dd className="font-semibold">{mxn(res.exento)}</dd></div>
                  <div className="flex justify-between gap-3"><dt>Gravado</dt><dd className="font-semibold">{mxn(res.gravado)}</dd></div>
                  <div className="flex justify-between gap-3 border-t border-crema-300 pt-1.5"><dt>ISR estimado</dt><dd className="font-semibold text-red-700">−{mxn(res.isr.retencion)}</dd></div>
                </dl>
                {Number(res.gravado) > 0 && <p className="text-xs text-slate-500">El patrón puede retener con el art. 96 LISR ({mxn(res.isr.art96)}) o con el art. 174 de su reglamento ({mxn(res.isr.art174)}); mostramos la que retiene menos.</p>}
                <p className="text-sm text-marino">Se paga {res.fecha_limite}.</p>
                {res.avisos?.length > 0 && <ul className="space-y-1 rounded-xl bg-amber-50 p-3 text-xs text-amber-900">{res.avisos.map((a: string) => <li key={a}>• {a}</li>)}</ul>}
              </>}
              <p className="text-xs text-slate-500">Estimación informativa conforme a la LFT y la LISR vigentes; no es asesoría jurídica ni fiscal. Aplica a trabajadores del apartado A. No guardamos lo que capture.</p>
            </div>
          </aside>
        </div>
        <div className="mt-10 flex justify-center print:hidden"><RedesSociales /></div>
      </main>
    </div>
  );
}
