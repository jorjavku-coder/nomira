"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { DIVISOR_SALARIO } from "@/components/liquidaciones";
import CalculadorasNav from "@/components/CalculadorasNav";
import Logo from "@/components/Logo";
import { mxn } from "@/lib/api";
import { CONTRATAR, DEMO, FUNDADOR, TEXTO_CONTRATAR, TEXTO_DEMO } from "@/lib/cta";

const DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
const PERIODOS = [["diario", "al día"], ["semanal", "a la semana"], ["quincenal", "a la quincena"], ["mensual", "al mes"]];
const JORNADAS = [["diurna", "Diurna (6:00 a 20:00)"], ["mixta", "Mixta"], ["nocturna", "Nocturna (20:00 a 6:00)"]];

function Campo({ e, children, ayuda }: { e: string; children: React.ReactNode; ayuda?: string }) {
  return <label className="block"><span className="etiqueta">{e}</span>{children}{ayuda && <span className="mt-0.5 block text-xs text-slate-500">{ayuda}</span>}</label>;
}

/** Calculadora pública (sin sesión): no guarda nada. El cálculo lo hace el servidor con el motor de liquidaciones. */
export default function CalculadoraJornada() {
  const [horas, setHoras] = useState<string[]>(["8", "8", "8", "8", "8", "8", "0"]);
  const [salario, setSalario] = useState("");
  const [periodo, setPeriodo] = useState("mensual");
  const [tipo, setTipo] = useState("diurna");
  const [personas, setPersonas] = useState("1");
  const [res, setRes] = useState<any>(null);
  const [error, setError] = useState("");
  const diario = Number(salario) > 0 ? Math.round((Number(salario) / DIVISOR_SALARIO[periodo]) * 100) / 100 : 0;
  const total = horas.reduce((s, h) => s + (Number(h) > 0 ? Number(h) : 0), 0);
  const datos = useMemo(() => ({
    horas_dia: horas.map((h) => (Number(h) > 0 ? String(Number(h)) : "0")), tipo_jornada: tipo, salario_diario: diario.toFixed(2),
    trabajadores: Math.min(100000, Math.max(1, Math.floor(Number(personas) || 1))),
  }), [horas, tipo, diario, personas]);
  useEffect(() => {
    if (!(diario > 0)) { setRes(null); return; }
    const t = setTimeout(async () => {
      try {
        const r = await fetch("/api/publico/jornada", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) });
        const j = await r.json();
        if (!r.ok) { setError(typeof j.detail === "string" ? j.detail : "Revise los datos."); setRes(null); return; }
        setError(""); setRes(j);
      } catch { setError("No se pudo calcular. Intente de nuevo."); }
    }, 350);
    return () => clearTimeout(t);
  }, [datos, diario]);
  const pon = (i: number) => (e: React.ChangeEvent<HTMLInputElement>) => setHoras(horas.map((h, j) => (j === i ? e.target.value : h)));
  const varias = datos.trabajadores > 1;

  return (
    <div className="min-h-screen bg-crema">
      <header className="border-b border-crema-300 bg-white/70 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10 print:py-2">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Herramienta gratuita · Reforma laboral de 2026 · jornada de 2027 a 2030</p>
        <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">¿Cumple mi empresa con las 46 horas?</h1>
        <CalculadorasNav />
        <p className="mt-2 max-w-3xl text-slate-600 print:hidden">Desde el 1 de enero de 2027 la jornada máxima baja a 46 horas a la semana, y seguirá bajando hasta 40 en 2030. Capture el horario de una semana normal y verá, año por año, si cumple, cuántas horas extra genera y cuánto cuestan.</p>
        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_480px] print:block">
          <section className="tarjeta h-fit space-y-5 p-6 print:hidden" aria-label="Datos del horario">
            <div>
              <p className="etiqueta">Horas trabajadas cada día</p>
              <div className="mt-1 grid grid-cols-4 gap-2 sm:grid-cols-7">
                {DIAS.map((d, i) => (
                  <label key={d} className="block text-center"><span className="block text-xs font-semibold text-slate-600">{d.slice(0, 3)}</span>
                    <input inputMode="decimal" aria-label={`Horas del ${d}`} className="campo mt-1 px-1 text-center" value={horas[i]} onChange={pon(i)} /></label>))}
              </div>
              <p className="mt-1 text-xs text-slate-500">Total: <b className="text-marino">{Math.round(total * 100) / 100} horas</b> a la semana. Sin contar el tiempo de comida si la persona puede salir del centro de trabajo.</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Campo e="Sueldo" ayuda={diario && periodo !== "diario" ? `= ${mxn(diario.toFixed(2))} diarios (${periodo} ÷ ${DIVISOR_SALARIO[periodo]})` : "Sueldo ordinario, sin descuentos."}>
                <div className="flex gap-2"><input inputMode="decimal" className="campo flex-1" placeholder="p. ej. 12000" value={salario} onChange={(e) => setSalario(e.target.value)} />
                  <select className="campo w-36" value={periodo} onChange={(e) => setPeriodo(e.target.value)} aria-label="Periodo del sueldo">{PERIODOS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></div></Campo>
              <Campo e="Tipo de jornada"><select className="campo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
                {JORNADAS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></Campo>
              <Campo e="Personas con este horario" ayuda="Para ver el costo de toda la plantilla."><input inputMode="numeric" className="campo" value={personas} onChange={(e) => setPersonas(e.target.value)} /></Campo>
            </div>
            <p className="rounded-xl bg-crema p-3 text-xs text-slate-600">No guardamos nada de lo que capture. Es una estimación orientativa: el pago de horas extra sigue la regla de la calculadora de Nomira (dentro del límite semanal al doble y el excedente al triple, arts. 66 a 68 LFT). Confírmelo con su abogado.</p>
          </section>

          <section className="space-y-4" aria-live="polite" aria-label="Resultado">
            {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
            {!res && !error && <div className="tarjeta p-6 text-sm text-slate-500">Capture el sueldo para ver el resultado.</div>}
            {res && <>
              <div className="tarjeta overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-marino text-left text-white"><tr><th className="px-3 py-2">Año</th><th className="px-3 py-2">Máximo</th><th className="px-3 py-2">Extra</th><th className="px-3 py-2 text-right">{varias ? "Costo al año (todos)" : "Costo al año"}</th></tr></thead>
                  <tbody>{res.anios.map((f: any) => (
                    <tr key={f.anio} className="border-t border-crema-300 align-top">
                      <td className="px-3 py-2 font-bold text-marino">{f.anio}</td>
                      <td className="px-3 py-2">{f.jornada_maxima} h</td>
                      <td className="px-3 py-2">{f.cumple ? <span className="font-semibold text-turquesa-700">Cumple</span>
                        : <span><b className="text-red-700">{Number(f.horas_extra)} h</b><span className="block text-xs text-slate-500">{Number(f.dobles)} dobles{Number(f.triples) > 0 ? ` · ${Number(f.triples)} triples` : ""}</span></span>}</td>
                      <td className="px-3 py-2 text-right font-semibold">{f.cumple ? "—" : mxn(varias ? f.costo_anual_total : f.costo_anual)}
                        {!f.cumple && <span className="block text-xs font-normal text-slate-500">{mxn(f.costo_semanal)} a la semana por persona</span>}</td>
                    </tr>))}</tbody>
                </table>
              </div>
              <div className="tarjeta space-y-2 p-5 text-sm">
                <p className="font-semibold text-marino">Tome en cuenta</p>
                <ul className="list-disc space-y-1 pl-5 text-slate-600">{res.avisos.map((a: string) => <li key={a}>{a}</li>)}</ul>
                <p className="pt-1 text-xs text-slate-500">Valor de la hora: {mxn(res.valor_hora)}. Fundamento: {res.fundamento}</p>
              </div>
              <div className="tarjeta bg-marino p-5 text-sm text-white print:hidden">
                <p className="font-semibold">¿Es abogado o despacho?</p>
                <p className="mt-1 text-white/80">Con Nomira calcula liquidaciones con la jornada de cada año, lleva los plazos de sus juicios y recibe cada mañana lo que publica el DOF en sus materias.</p>
                <div className="mt-3 flex flex-wrap gap-2"><Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link>
                  <Link href="/novedades-legales" className="rounded-full border border-white/30 px-4 py-2 font-semibold hover:bg-white/10">Ver reformas 2027</Link>
                  <button type="button" onClick={() => window.print()} className="rounded-full border border-white/30 px-4 py-2 font-semibold hover:bg-white/10">Imprimir</button></div>
              </div>
            </>}
          </section>
        </div>
      </main>
    </div>
  );
}
