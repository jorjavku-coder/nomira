"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import CalculadorasNav from "@/components/CalculadorasNav";
import { BotonTema } from "@/components/Tema";
import Logo from "@/components/Logo";
import QuieroAbogado from "@/components/QuieroAbogado";
import RedesSociales from "@/components/RedesSociales";
import { mxn } from "@/lib/api";
import { CONTRATAR } from "@/lib/cta";

/** Simulador público de pensión IMSS (Ley 73) con o sin Modalidad 40. El servidor calcula; no se guarda nada. */

const ANIO = new Date().getFullYear();
const ANIOS = Array.from({ length: 6 }, (_, i) => String(ANIO + i));

function Campo({ e, children, ayuda }: { e: string; children: React.ReactNode; ayuda?: string }) {
  return <label className="block"><span className="etiqueta">{e}</span>{children}{ayuda && <span className="mt-0.5 block text-xs text-slate-500">{ayuda}</span>}</label>;
}

export default function PensionImss() {
  const [f, setF] = useState({ semanas: "", salario: "", periodo: "diario", edad: "65", anio: ANIOS[0], esposa: false, hijos: "0", padres: "0" });
  const [m40, setM40] = useState({ activa: false, salario: "", semanas: "260", inscrito: "no", ultimo: "" });
  const [res, setRes] = useState<any>(null);
  const [error, setError] = useState("");
  const [ver, setVer] = useState(false);
  const pon = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const ponM = (k: keyof typeof m40) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setM40({ ...m40, [k]: e.target.value });
  const diario = f.periodo === "mensual" ? Number(f.salario) / 30.4 : Number(f.salario);
  const listo = Number(f.semanas) >= 0 && f.semanas !== "" && diario > 0;
  const datos = useMemo(() => {
    if (!listo) return null;
    const d: any = { semanas: Number(f.semanas), salario_promedio: diario.toFixed(2), edad: Number(f.edad), anio: Number(f.anio),
      esposa: f.esposa, hijos: Number(f.hijos) || 0, padres: Number(f.padres) || 0 };
    if (m40.activa && Number(m40.salario) > 0 && Number(m40.semanas) > 0)
      d.modalidad40 = { salario_diario: m40.salario, semanas: Number(m40.semanas), inscrito_antes: m40.inscrito === "si",
        ultimo_sbc: m40.inscrito === "si" || !Number(m40.ultimo) ? null : m40.ultimo };
    return d;
  }, [f, m40, listo, diario]);
  useEffect(() => {
    if (!datos) { setRes(null); return; }
    const t = setTimeout(async () => {
      try {
        const r = await fetch("/api/publico/pension-imss", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) });
        const j = await r.json();
        if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "Revise los datos.");
        setRes(j); setError("");
      } catch (e: any) { setRes(null); setError(e.message); }
    }, 400);
    return () => clearTimeout(t);
  }, [datos]);
  const a = res?.actual;
  const m = res?.modalidad40;

  return (
    <div className="min-h-screen bg-crema">
      <header className="border-b border-crema-300 bg-white/70 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <div className="flex items-center gap-3"><BotonTema /><Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link></div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Herramienta gratuita · Ley del Seguro Social de 1973 · Reglas de Modalidad 40 de octubre de 2026</p>
        <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Simulador de pensión IMSS (Ley 73) y Modalidad 40</h1>
        <CalculadorasNav />
        <p className="mt-4 max-w-3xl text-slate-600">Si empezó a cotizar al IMSS <b>antes del 1 de julio de 1997</b>, su pensión se calcula con la Ley 73: depende de sus
          semanas, de su salario promedio de los últimos 5 años (250 semanas) y de su edad. Vea cuánto le tocaría y cuánto subiría con la Modalidad 40.</p>
        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_440px]">
          <section className="tarjeta h-fit space-y-4 p-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <Campo e="Semanas cotizadas" ayuda="Están en su constancia de semanas del IMSS."><input inputMode="numeric" className="campo" placeholder="p. ej. 1200" value={f.semanas} onChange={pon("semanas")} /></Campo>
              <Campo e="Salario promedio de los últimos 5 años" ayuda="El salario con el que cotizó, no el neto.">
                <div className="flex gap-2"><input inputMode="decimal" className="campo flex-1" placeholder={f.periodo === "diario" ? "p. ej. 600" : "p. ej. 18000"} value={f.salario} onChange={pon("salario")} />
                  <select className="campo w-32" value={f.periodo} onChange={pon("periodo")} aria-label="Periodo del salario"><option value="diario">al día</option><option value="mensual">al mes</option></select></div></Campo>
              <Campo e="Edad al pensionarse" ayuda="60 a 64: cesantía (75 % a 95 %). 65 o más: vejez (100 %).">
                <select className="campo" value={f.edad} onChange={pon("edad")}>{[60, 61, 62, 63, 64, 65].map((x) => <option key={x} value={x}>{x} años{x === 65 ? " o más" : ""}</option>)}</select></Campo>
              <Campo e="Año en que se pensiona"><select className="campo" value={f.anio} onChange={pon("anio")}>{ANIOS.map((x) => <option key={x}>{x}</option>)}</select></Campo>
            </div>
            <fieldset className="rounded-2xl bg-crema/60 p-4"><legend className="px-1 text-sm font-bold text-marino">Familia (asignaciones)</legend>
              <div className="grid gap-3 sm:grid-cols-3">
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" className="h-4 w-4 accent-turquesa" checked={f.esposa} onChange={(e) => setF({ ...f, esposa: e.target.checked })} />Esposa(o) o concubina(o)</label>
                <Campo e="Hijos con derecho" ayuda="Menores de 16, o hasta 25 si estudian."><input inputMode="numeric" className="campo" value={f.hijos} onChange={pon("hijos")} /></Campo>
                <Campo e="Padres que dependen de usted" ayuda="Solo cuentan si no hay esposa ni hijos."><select className="campo" value={f.padres} onChange={pon("padres")}><option>0</option><option>1</option><option>2</option></select></Campo>
              </div></fieldset>
            <fieldset className="rounded-2xl border border-turquesa/30 bg-turquesa-50/50 p-4">
              <label className="flex items-center gap-2 font-bold text-marino"><input type="checkbox" className="h-4 w-4 accent-turquesa" checked={m40.activa} onChange={(e) => setM40({ ...m40, activa: e.target.checked })} />
                Simular Modalidad 40</label>
              <p className="mt-1 text-xs text-slate-600">Seguir cotizando por su cuenta con un salario más alto para subir el promedio.</p>
              {m40.activa && <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <Campo e="Salario diario en Modalidad 40"><input inputMode="decimal" className="campo" placeholder="p. ej. 1500" value={m40.salario} onChange={ponM("salario")} /></Campo>
                <Campo e="¿Cuánto tiempo?"><select className="campo" value={m40.semanas} onChange={ponM("semanas")}>
                  {[["52", "1 año"], ["104", "2 años"], ["156", "3 años"], ["208", "4 años"], ["260", "5 años"]].map(([v, t]) => <option key={v} value={v}>{t} ({v} semanas)</option>)}</select></Campo>
                <Campo e="¿Ya estaba inscrito antes del 22 de octubre de 2026?"><select className="campo" value={m40.inscrito} onChange={ponM("inscrito")}>
                  <option value="no">No, me inscribiría ahora</option><option value="si">Sí, ya estaba inscrito</option></select></Campo>
                {m40.inscrito === "no" && <Campo e="Su último salario diario registrado en el IMSS" ayuda="Desde oct 2026 solo se puede cotizar hasta ese salario más una UMA.">
                  <input inputMode="decimal" className="campo" placeholder="p. ej. 650" value={m40.ultimo} onChange={ponM("ultimo")} /></Campo>}
              </div>}
            </fieldset>
            <div className="rounded-2xl bg-turquesa-50 p-4 text-sm text-marino">
              <p className="font-bold">¿Es abogado o asesor de pensiones?</p>
              <p className="mt-1 text-slate-600">En Nomira lleva cada trámite de AFORE y pensión con checklist, folios y portal para que su cliente suba sus papeles.</p>
              <Link href={CONTRATAR} className="mt-2 inline-block font-semibold text-turquesa-700 underline">Ver planes y precios →</Link>
            </div>
          </section>
          <aside className="space-y-4 lg:sticky lg:top-4 lg:self-start">
            <div className="tarjeta space-y-4 p-6" aria-live="polite">
              {!listo && <p className="text-sm text-slate-500">Capture sus semanas y su salario promedio para ver el cálculo.</p>}
              {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>}
              {a && <>
                <div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Pensión estimada {m ? "sin Modalidad 40" : ""}</p>
                  <p className="text-4xl font-black text-marino" data-prueba="pension">{a.tiene_derecho ? mxn(a.pension_mensual) : "Sin derecho aún"}</p>
                  <p className="text-xs text-slate-500">{a.tiene_derecho ? `al mes, a los ${a.edad} años (${a.tipo}), en ${a.anio}` : `Le faltan ${a.faltan_semanas} semanas para llegar a 500.`}</p></div>
                {m && <div className="rounded-2xl bg-emerald-50 p-4">
                  <p className="text-xs font-bold uppercase tracking-wider text-emerald-800">Con Modalidad 40</p>
                  <p className="text-3xl font-black text-emerald-800">{m.resultado.tiene_derecho ? mxn(m.resultado.pension_mensual) : "Sin derecho aún"}</p>
                  {Number(m.aumento_mensual) > 0 && <p className="text-sm text-emerald-900">+{mxn(m.aumento_mensual)} al mes</p>}
                  <dl className="mt-2 space-y-1 text-sm text-slate-700">
                    <div className="flex justify-between gap-3"><dt>Salario en Modalidad 40</dt><dd className="font-semibold">{mxn(m.salario_diario)} diarios</dd></div>
                    <div className="flex justify-between gap-3"><dt>Nuevo salario promedio</dt><dd className="font-semibold">{mxn(m.salario_promedio_nuevo)}</dd></div>
                    <div className="flex justify-between gap-3"><dt>Costo total ({m.meses} meses)</dt><dd className="font-semibold">{mxn(m.costo_total)}</dd></div>
                    {m.costo_por_anio.map((x: any) => <div key={x.anio} className="flex justify-between gap-3 text-xs text-slate-500"><dt>{x.anio}: {x.meses} meses al {x.cuota_pct} %</dt><dd>{mxn(x.pago_mensual)} al mes</dd></div>)}
                    {m.meses_para_recuperar && <div className="flex justify-between gap-3 border-t border-emerald-200 pt-1"><dt>Recupera lo invertido en</dt>
                      <dd className="font-semibold">{m.meses_para_recuperar} meses ({(m.meses_para_recuperar / 12).toFixed(1)} años)</dd></div>}
                  </dl></div>}
                {a.tiene_derecho && <div><p className="text-sm font-bold text-marino">Según la edad en que se pensione</p>
                  <table className="mt-1 w-full text-sm"><tbody>{res.por_edad.map((x: any) => (
                    <tr key={x.edad} className={`border-t border-crema-300 ${String(x.edad) === f.edad ? "font-bold text-marino" : ""}`}>
                      <td className="py-1">{x.edad} años</td><td className="py-1 text-slate-500">{x.factor} %</td><td className="py-1 text-right">{mxn(x.pension_mensual)}</td></tr>))}</tbody></table></div>}
                {a.tiene_derecho && <button type="button" className="text-sm font-semibold text-turquesa-700 underline" onClick={() => setVer(!ver)}>{ver ? "Ocultar" : "Ver"} la operación paso a paso</button>}
                {ver && a.tiene_derecho && <ol className="space-y-1.5 text-sm">{a.pasos.map((p: any) => <li key={p.concepto} className="rounded-lg bg-crema/60 p-2">
                  <div className="flex justify-between gap-2 font-semibold text-marino"><span>{p.concepto}</span><span>{p.valor}</span></div>
                  <p className="text-xs text-slate-500">{p.detalle}</p></li>)}</ol>}
                {res.avisos?.length > 0 && <ul className="space-y-1 rounded-xl bg-amber-50 p-3 text-xs text-amber-900">{res.avisos.map((x: string) => <li key={x}>• {x}</li>)}</ul>}
              </>}
              <p className="text-xs text-slate-500">Estimación orientativa; no es asesoría jurídica. El IMSS calcula la pensión con su historial oficial de semanas y salarios.
                {res ? ` Fundamento: ${res.fundamento}` : ""} No guardamos lo que capture.</p>
            </div>
            {a && <QuieroAbogado pension={datos} />}
          </aside>
        </div>
        <div className="mt-10 flex justify-center print:hidden"><RedesSociales /></div>
      </main>
    </div>
  );
}
