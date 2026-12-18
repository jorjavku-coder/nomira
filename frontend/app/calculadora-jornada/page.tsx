"use client";
import RedesSociales from "@/components/RedesSociales";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { DIVISOR_SALARIO } from "@/components/liquidaciones";
import CalculadorasNav from "@/components/CalculadorasNav";
import ReporteJornada from "@/components/ReporteJornada";
import { BotonTema } from "@/components/Tema";
import Logo from "@/components/Logo";
import { mxn } from "@/lib/api";
import { CONTRATAR, FUNDADOR, TEXTO_CONTRATAR } from "@/lib/cta";

const DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
const PERIODOS = [["diario", "al día"], ["semanal", "a la semana"], ["quincenal", "a la quincena"], ["mensual", "al mes"]];
const JORNADAS = [["diurna", "Diurna (6:00 a 20:00)"], ["mixta", "Mixta"], ["nocturna", "Nocturna (20:00 a 6:00)"]];


type Turno = { trabaja: boolean; entrada: string; salida: string; comida: string };
const INICIAL: Turno[] = DIAS.map((_, i) => ({ trabaja: i < 6, entrada: "09:00", salida: i === 5 ? "14:00" : "18:00", comida: i === 5 ? "0" : "60" }));
const aMin = (h: string) => { const [a, b] = (h || "0:0").split(":").map(Number); return (a || 0) * 60 + (b || 0); };

/** Minutos de un turno; si la salida es antes que la entrada, el turno cruza la medianoche. */
function minutosTurno(t: Turno) {
  if (!t.trabaja || !t.entrada || !t.salida) return 0;
  let d = aMin(t.salida) - aMin(t.entrada);
  if (d <= 0) d += 24 * 60;
  return d;
}

/** Minutos del turno entre las 20:00 y las 6:00 (periodo nocturno, art. 60 LFT). */
function minutosNocturnos(t: Turno) {
  const ini = aMin(t.entrada), dur = minutosTurno(t);
  let n = 0;
  for (let m = 0; m < dur; m++) { const h = (ini + m) % 1440; if (h >= 1200 || h < 360) n++; }
  return n;
}

/** Tipo de jornada según el horario (art. 60 LFT): mixta si el periodo nocturno es menor de 3½ horas. */
function tipoSegunHorario(ts: Turno[]) {
  const dias = ts.filter((t) => minutosTurno(t) > 0);
  if (!dias.length) return "diurna";
  const noct = dias.map(minutosNocturnos);
  if (noct.every((n) => n === 0)) return "diurna";
  if (dias.every((t, i) => noct[i] === minutosTurno(t))) return "nocturna";
  return noct.some((n) => n >= 210) ? "nocturna" : "mixta";
}

function Campo({ e, children, ayuda }: { e: string; children: React.ReactNode; ayuda?: string }) {
  return <label className="block"><span className="etiqueta">{e}</span>{children}{ayuda && <span className="mt-0.5 block text-xs text-slate-500">{ayuda}</span>}</label>;
}

/** Calculadora pública (sin sesión): no guarda nada. El cálculo lo hace el servidor con el motor de liquidaciones. */
export default function CalculadoraJornada() {
  const [modo, setModo] = useState<"horario" | "horas">("horario");
  const [turnos, setTurnos] = useState<Turno[]>(INICIAL);
  const [salePorComida, setSalePorComida] = useState(true);
  const [horasManual, setHorasManual] = useState<string[]>(["8", "8", "8", "8", "8", "8", "0"]);
  // Con horario: horas efectivas = salida − entrada − comida. La comida solo se descuenta si la persona puede salir
  // del centro de trabajo; si no, cuenta como tiempo efectivo (art. 64 LFT).
  const horas = useMemo(() => (modo === "horas" ? horasManual : turnos.map((t) => {
    const m = minutosTurno(t) - (salePorComida ? Math.max(0, Number(t.comida) || 0) : 0);
    return String(Math.max(0, Math.round((m / 60) * 100) / 100));
  })), [modo, horasManual, turnos, salePorComida]);
  const tipoSugerido = useMemo(() => tipoSegunHorario(turnos), [turnos]);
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
  const pon = (i: number) => (e: React.ChangeEvent<HTMLInputElement>) => setHorasManual(horasManual.map((h, j) => (j === i ? e.target.value : h)));
  const ponTurno = (i: number, k: keyof Turno, v: string | boolean) => setTurnos(turnos.map((t, j) => (j === i ? { ...t, [k]: v } : t)));
  const copiarLunes = () => setTurnos(turnos.map((t, i) => (i === 0 || !t.trabaja ? t : { ...t, entrada: turnos[0].entrada, salida: turnos[0].salida, comida: turnos[0].comida })));
  useEffect(() => { if (modo === "horario") setTipo(tipoSugerido); }, [modo, tipoSugerido]);
  const varias = datos.trabajadores > 1;

  return (
    <div className="min-h-screen bg-crema">
      <header className="border-b border-crema-300 bg-white/70 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <div className="flex items-center gap-3"><BotonTema /><Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link></div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10 print:py-2">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Herramienta gratuita · Reforma laboral de 2026 · jornada de 2027 a 2030</p>
        <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">¿Cumple mi empresa con las 46 horas?</h1>
        <CalculadorasNav />
        <p className="mt-2 max-w-3xl text-slate-600 print:hidden">Desde el 1 de enero de 2027 la jornada máxima baja a 46 horas a la semana, y seguirá bajando hasta 40 en 2030. Capture la hora de entrada, de salida y el tiempo de comida de una semana normal y verá, año por año, si cumple, cuántas horas extra genera y cuánto cuestan.</p>
        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_480px] print:block">
          <section className="tarjeta h-fit space-y-5 p-6 print:hidden" aria-label="Datos del horario">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="etiqueta">Horario de una semana normal</p>
                <div className="flex rounded-xl bg-crema p-1 text-xs" role="radiogroup" aria-label="Cómo capturar el horario">
                  {([["horario", "Entrada, salida y comida"], ["horas", "Solo horas por día"]] as const).map(([k, t]) => (
                    <button key={k} type="button" role="radio" aria-checked={modo === k} onClick={() => setModo(k)}
                      className={`rounded-lg px-3 py-1.5 font-semibold ${modo === k ? "bg-white text-marino shadow-sm" : "text-slate-500"}`}>{t}</button>))}</div>
              </div>
              {modo === "horario" ? <>
                <div className="mt-2 overflow-x-auto">
                  <table className="w-full min-w-[30rem] text-sm">
                    <thead><tr className="text-left text-xs text-slate-500"><th className="py-1 pr-2">Día</th><th className="px-1">Entrada</th><th className="px-1">Salida</th>
                      <th className="px-1">Comida (min)</th><th className="pl-2 text-right">Horas</th></tr></thead>
                    <tbody>{DIAS.map((d, i) => { const t = turnos[i]; return (
                      <tr key={d} className={`border-t border-crema-300 ${t.trabaja ? "" : "text-slate-400"}`}>
                        <td className="py-1.5 pr-2"><label className="flex items-center gap-2 font-semibold"><input type="checkbox" className="h-4 w-4 accent-turquesa" checked={t.trabaja}
                          onChange={(e) => ponTurno(i, "trabaja", e.target.checked)} aria-label={`Trabaja el ${d}`} />{d.slice(0, 3)}</label></td>
                        <td className="px-1"><input type="time" className="campo px-2 py-1.5" disabled={!t.trabaja} value={t.entrada} aria-label={`Entrada del ${d}`} onChange={(e) => ponTurno(i, "entrada", e.target.value)} /></td>
                        <td className="px-1"><input type="time" className="campo px-2 py-1.5" disabled={!t.trabaja} value={t.salida} aria-label={`Salida del ${d}`} onChange={(e) => ponTurno(i, "salida", e.target.value)} /></td>
                        <td className="px-1"><input inputMode="numeric" className="campo w-20 px-2 py-1.5 text-center" disabled={!t.trabaja} value={t.comida} aria-label={`Minutos de comida del ${d}`} onChange={(e) => ponTurno(i, "comida", e.target.value.replace(/\D/g, ""))} /></td>
                        <td className="pl-2 text-right font-semibold text-marino">{t.trabaja ? horas[i] : "—"}</td>
                      </tr>); })}</tbody>
                  </table>
                </div>
                <button type="button" className="mt-2 text-xs font-semibold text-turquesa-700 underline" onClick={copiarLunes}>Usar el horario del lunes en todos los días marcados</button>
                <label className="mt-3 flex items-start gap-2 text-sm text-slate-700"><input type="checkbox" className="mt-0.5 h-4 w-4 accent-turquesa" checked={salePorComida} onChange={(e) => setSalePorComida(e.target.checked)} />
                  <span>La persona puede salir del centro de trabajo a comer. <span className="block text-xs text-slate-500">Si no puede salir, la comida cuenta como tiempo trabajado (art. 64 LFT) y no se descuenta.</span></span></label>
              </> : <>
                <div className="mt-2 grid grid-cols-4 gap-2 sm:grid-cols-7">
                  {DIAS.map((d, i) => (
                    <label key={d} className="block text-center"><span className="block text-xs font-semibold text-slate-600">{d.slice(0, 3)}</span>
                      <input inputMode="decimal" aria-label={`Horas del ${d}`} className="campo mt-1 px-1 text-center" value={horasManual[i]} onChange={pon(i)} /></label>))}
                </div>
                <p className="mt-1 text-xs text-slate-500">Sin contar el tiempo de comida si la persona puede salir del centro de trabajo.</p>
              </>}
              <p className="mt-2 text-sm">Total: <b className="text-marino">{Math.round(total * 100) / 100} horas</b> a la semana.</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Campo e="Sueldo" ayuda={diario && periodo !== "diario" ? `= ${mxn(diario.toFixed(2))} diarios (${periodo} ÷ ${DIVISOR_SALARIO[periodo]})` : "Sueldo ordinario, sin descuentos."}>
                <div className="flex gap-2"><input inputMode="decimal" className="campo flex-1" placeholder="p. ej. 12000" value={salario} onChange={(e) => setSalario(e.target.value)} />
                  <select className="campo w-36" value={periodo} onChange={(e) => setPeriodo(e.target.value)} aria-label="Periodo del sueldo">{PERIODOS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></div></Campo>
              <Campo e="Tipo de jornada" ayuda={modo === "horario" ? (tipo === tipoSugerido ? "Calculada con su horario (art. 60 LFT); puede cambiarla." : "Su horario indica jornada " + tipoSugerido + ".") : undefined}><select className="campo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
                {JORNADAS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></Campo>
              <Campo e="Personas con este horario" ayuda="Para ver el costo de toda la plantilla."><input inputMode="numeric" className="campo" value={personas} onChange={(e) => setPersonas(e.target.value)} /></Campo>
            </div>
            <p className="rounded-xl bg-crema p-3 text-xs text-slate-600">No guardamos su horario ni su sueldo; si pide el reporte, usamos su correo solo para enviárselo. Es una estimación orientativa: el pago de horas extra sigue la regla de la calculadora de Nomira (dentro del límite semanal al doble y el excedente al triple, arts. 66 a 68 LFT). Confírmelo con su abogado.</p>
          </section>

          <section className="space-y-4" aria-live="polite" aria-label="Resultado">
            {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
            {!res && !error && <div className="tarjeta p-6 text-sm text-slate-500">Capture el sueldo para ver el resultado.</div>}
            {res && <>
              <div className="tarjeta overflow-hidden">
                <p className="border-b border-crema-300 px-4 py-3 text-sm text-slate-600">Su horario: <b className="text-marino">{Math.round(total * 100) / 100} horas a la semana</b>.
                  Cada fila es un año: el máximo que permite la ley y, si se pasa, cuántas horas extra son y cuánto cuestan.</p>
                <table className="w-full text-sm">
                  <thead className="bg-marino text-left text-white"><tr><th className="px-3 py-2">Año</th><th className="px-3 py-2">Máximo legal</th><th className="px-3 py-2">Horas extra por semana</th><th className="px-3 py-2 text-right">{varias ? "Costo extra al año (todos)" : "Costo extra al año"}</th></tr></thead>
                  <tbody>{res.anios.map((f: any) => (
                    <tr key={f.anio} className="border-t border-crema-300 align-top">
                      <td className="px-3 py-2 font-bold text-marino">{f.anio}</td>
                      <td className="px-3 py-2">{f.jornada_maxima} h</td>
                      <td className="px-3 py-2">{f.cumple ? <span className="font-semibold text-turquesa-700">Cumple</span>
                        : <span><b className="text-red-700">{Number(f.horas_extra)} h</b><span className="block text-xs text-slate-500">{Number(f.dobles)} h al doble{Number(f.triples) > 0 ? ` · ${Number(f.triples)} h al triple` : ""}</span></span>}</td>
                      <td className="px-3 py-2 text-right font-semibold">{f.cumple ? "—" : mxn(varias ? f.costo_anual_total : f.costo_anual)}
                        {!f.cumple && <span className="block text-xs font-normal text-slate-500">{mxn(f.costo_semanal)} a la semana por persona</span>}</td>
                    </tr>))}</tbody>
                </table>
              </div>
              {(() => {
                const falla = res.anios.find((x: any) => !x.cumple);
                const ultimo = res.anios[res.anios.length - 1];
                const t = !falla ? "Cumple con la jornada máxima en todos los años, hasta 2030."
                  : falla.anio === res.anios[0].anio ? `Ya pasa del máximo legal de ${falla.jornada_maxima} horas: las horas de más son horas extra.`
                  : `Hoy cumple, pero desde ${falla.anio} pasa del máximo. Para 2030 ${Number(ultimo.horas_extra) === 1 ? "sobra 1 hora" : `sobran ${Number(ultimo.horas_extra)} horas`} cada semana.`;
                return <p className={`rounded-xl p-3 text-sm font-semibold ${!falla ? "bg-emerald-50 text-emerald-900" : falla.anio === res.anios[0].anio ? "bg-red-50 text-red-900" : "bg-amber-50 text-amber-900"}`}>{t}</p>;
              })()}
              <ReporteJornada datos={datos} turnos={modo === "horario" ? turnos : null} salePorComida={salePorComida} />
              <div className="tarjeta bg-marino p-5 text-sm text-white print:hidden">
                <p className="font-semibold">¿Es abogado o despacho?</p>
                <p className="mt-1 text-white/80">Con Nomira calcula liquidaciones con la jornada de cada año, lleva los plazos de sus juicios y recibe cada mañana lo que publica el DOF en sus materias.</p>
                <div className="mt-3 flex flex-wrap gap-2"><Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link>
                  <Link href="/novedades-legales" className="rounded-full border border-white/30 px-4 py-2 font-semibold hover:bg-white/10">Ver reformas 2027</Link></div>
              </div>
            </>}
          </section>
        </div>
        <div className="mt-10 flex justify-center print:hidden"><RedesSociales /></div>
      </main>
    </div>
  );
}
