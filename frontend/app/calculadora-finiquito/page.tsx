"use client";
import RedesSociales from "@/components/RedesSociales";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Avisos, Desglose, DIVISOR_SALARIO, Escenarios, Neto, Resumen } from "@/components/liquidaciones";
import CalculadorasNav from "@/components/CalculadorasNav";
import { BotonTema } from "@/components/Tema";
import Logo from "@/components/Logo";
import QuieroAbogado from "@/components/QuieroAbogado";
import { mxn } from "@/lib/api";
import { CONTRATAR, FUNDADOR, TEXTO_CONTRATAR } from "@/lib/cta";

const CAUSAS = [["despido_injustificado", "Despido injustificado"], ["renuncia", "Renuncia voluntaria"], ["rescision_trabajador", "Rescisión por causa del patrón"],
  ["despido_justificado", "Despido justificado"], ["mutuo_acuerdo", "Mutuo acuerdo o fin de contrato"]];
const PERIODOS = [["diario", "al día"], ["semanal", "a la semana"], ["quincenal", "a la quincena"], ["mensual", "al mes"]];

const INICIAL = {
  fecha_ingreso: "", fecha_baja: "", causa: "despido_injustificado", salario: "", periodo: "mensual", zona: "general", fecha_calculo: "", veinte: "auto",
  aguinaldo_dias: "15", prima_vacacional_pct: "25", dias_pendientes_pago: "", vacaciones_tomadas_actual: "", vacaciones_ultimo_anio: false,
  vacaciones_anteriores_dias: "", percepciones_variables: "", otras_prestaciones_diarias: "", horas_semana: "", tipo_jornada: "diurna",
};

function Campo({ e, children, ayuda }: { e: string; children: React.ReactNode; ayuda?: string }) {
  return <label className="block"><span className="etiqueta">{e}</span>{children}{ayuda && <span className="mt-0.5 block text-xs text-slate-500">{ayuda}</span>}</label>;
}

const n0 = (v: string) => (Number(v) > 0 ? v : "0");

/** Calculadora pública (sin sesión): no guarda nada. El cálculo lo hace el servidor con el mismo motor del módulo. */
export default function Calculadora() {
  const [f, setF] = useState(INICIAL);
  const [afinar, setAfinar] = useState(false);
  const [res, setRes] = useState<any>(null);
  const [error, setError] = useState("");
  const [copiado, setCopiado] = useState(false);
  const diario = Number(f.salario) > 0 ? Math.round((Number(f.salario) / DIVISOR_SALARIO[f.periodo]) * 100) / 100 : 0;
  const listo = !!(f.fecha_ingreso && f.fecha_baja && diario > 0);
  const datos = useMemo(() => {
    // Horas extra: se toma el último año antes de la baja (lo que no ha prescrito, art. 516).
    let horas_extra: any[] = [];
    if (Number(f.horas_semana) > 0 && f.fecha_baja && f.fecha_ingreso) {
      const baja = new Date(f.fecha_baja + "T00:00:00");
      const hace = new Date(baja); hace.setFullYear(baja.getFullYear() - 1); hace.setDate(hace.getDate() + 1);
      const desde = new Date(Math.max(hace.getTime(), new Date(f.fecha_ingreso + "T00:00:00").getTime()));
      horas_extra = [{ desde: desde.toISOString().slice(0, 10), hasta: f.fecha_baja, horas_semana: f.horas_semana }];
    }
    return {
      fecha_ingreso: f.fecha_ingreso, fecha_baja: f.fecha_baja, causa: f.causa, salario_diario: diario.toFixed(2), zona: f.zona,
      ...(f.fecha_calculo ? { fecha_calculo: f.fecha_calculo } : {}), incluir_20_dias: f.veinte === "auto" ? null : f.veinte === "si",
      aguinaldo_dias: Number(f.aguinaldo_dias) >= 15 ? f.aguinaldo_dias : "15", prima_vacacional_pct: Number(f.prima_vacacional_pct) >= 25 ? f.prima_vacacional_pct : "25",
      dias_pendientes_pago: n0(f.dias_pendientes_pago), vacaciones_tomadas_actual: n0(f.vacaciones_tomadas_actual),
      vacaciones_anteriores_dias: n0(f.vacaciones_anteriores_dias), vacaciones_ultimo_anio: f.vacaciones_ultimo_anio,
      percepciones_variables: n0(f.percepciones_variables), otras_prestaciones_diarias: n0(f.otras_prestaciones_diarias),
      tipo_jornada: f.tipo_jornada, horas_extra, con_escenarios: true, calcular_isr: true,
    };
  }, [f, diario]);
  useEffect(() => {
    if (!listo) { setRes(null); return; }
    const t = setTimeout(async () => {
      try {
        const r = await fetch("/api/publico/finiquito", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) });
        const j = await r.json();
        if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "Revise los datos.");
        setRes(j); setError("");
      } catch (e: any) { setRes(null); setError(e.message); }
    }, 400);
    return () => clearTimeout(t);
  }, [datos, listo]);
  const pon = (k: keyof typeof INICIAL) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const despido = f.causa === "despido_injustificado";

  async function copiar() {
    if (!res) return;
    const lineas = [`Cálculo de ${res.causa_nombre.toLowerCase()} (estimación, LFT)`, `Antigüedad: ${res.antiguedad.anios} años · Salario diario ${mxn(res.salarios.diario)} · Integrado ${mxn(res.salarios.integrado)}`];
    for (const s of res.secciones) for (const c of s.conceptos) lineas.push(`- ${c.concepto}: ${mxn(c.importe)}`);
    lineas.push(`Total bruto: ${mxn(res.total)}`);
    if (res.isr) lineas.push(`Neto estimado después de ISR: ${mxn(res.isr.neto)}`);
    lineas.push("Calculado en nomirasoft.com/calculadora-finiquito");
    try { await navigator.clipboard.writeText(lineas.join("\n")); setCopiado(true); setTimeout(() => setCopiado(false), 2500); } catch {}
  }

  return (
    <div className="min-h-screen bg-crema">
      <header className="border-b border-crema-300 bg-white/70 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <div className="flex items-center gap-3"><BotonTema /><Link href={CONTRATAR} className="btn-turquesa">Contratar Nomira</Link></div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10 print:py-2">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Herramienta gratuita · Ley Federal del Trabajo · actualizada 2026 y 2027</p>
        <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Calculadora de finiquito y liquidación</h1>
        <CalculadorasNav />
        <p className="mt-2 max-w-3xl text-slate-600 print:hidden">Capture las fechas y el sueldo. Verá cada concepto con su operación y su artículo, cuánto recibiría después de ISR y cuánto daría el caso según cómo terminó la relación. No guardamos lo que capture, salvo que usted pida que un abogado revise su caso.</p>
        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_440px] print:block">
          <section className="tarjeta h-fit space-y-4 p-6 print:hidden">
            <div className="grid gap-4 sm:grid-cols-2">
              <Campo e="Fecha de ingreso"><input type="date" className="campo" value={f.fecha_ingreso} onChange={pon("fecha_ingreso")} /></Campo>
              <Campo e="Fecha de baja o despido"><input type="date" className="campo" value={f.fecha_baja} onChange={pon("fecha_baja")} /></Campo>
              <Campo e="Sueldo" ayuda={diario && f.periodo !== "diario" ? `= ${mxn(diario.toFixed(2))} diarios (${f.periodo} ÷ ${DIVISOR_SALARIO[f.periodo]})` : "Lo que gana sin descuentos de ISR ni IMSS."}>
                <div className="flex gap-2"><input inputMode="decimal" className="campo flex-1" placeholder="p. ej. 15000" value={f.salario} onChange={pon("salario")} />
                  <select className="campo w-36" value={f.periodo} onChange={pon("periodo")} aria-label="Periodo del sueldo">{PERIODOS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></div></Campo>
              <Campo e="¿Cómo terminó la relación?"><select className="campo" value={f.causa} onChange={pon("causa")}>
                {CAUSAS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></Campo>
              <Campo e="Zona"><select className="campo" value={f.zona} onChange={pon("zona")}>
                <option value="general">Resto del país</option><option value="frontera">Zona Libre de la Frontera Norte</option></select></Campo>
              {(despido || f.causa === "rescision_trabajador") && <Campo e="20 días por año"><select className="campo" value={f.veinte} onChange={pon("veinte")}>
                <option value="auto">{despido ? "No incluir" : "Incluir"}</option><option value={despido ? "si" : "no"}>{despido ? "Incluir (negativa a reinstalar)" : "No incluir"}</option></select></Campo>}
              {despido && <Campo e="Calcular salarios caídos al" ayuda="Vacío: hoy."><input type="date" className="campo" value={f.fecha_calculo} onChange={pon("fecha_calculo")} /></Campo>}
            </div>

            <button type="button" className="text-sm font-semibold text-turquesa-700 underline" onClick={() => setAfinar(!afinar)} aria-expanded={afinar}>
              {afinar ? "Ocultar detalles" : "Afinar el cálculo: vacaciones, prestaciones, comisiones y horas extra"}</button>
            {afinar && <div className="space-y-4 rounded-2xl bg-crema/60 p-4">
              <div><p className="text-sm font-bold text-marino">Prestaciones</p>
                <div className="mt-2 grid gap-3 sm:grid-cols-3">
                  <Campo e="Días de aguinaldo" ayuda="Ley: 15. Ponga más si su contrato da más."><input inputMode="decimal" className="campo" value={f.aguinaldo_dias} onChange={pon("aguinaldo_dias")} /></Campo>
                  <Campo e="Prima vacacional %" ayuda="Ley: 25 %."><input inputMode="decimal" className="campo" value={f.prima_vacacional_pct} onChange={pon("prima_vacacional_pct")} /></Campo>
                  <Campo e="Vales u otras prestaciones (diario)" ayuda="Vales de despensa, fondo de ahorro, bono fijo ÷ días."><input inputMode="decimal" className="campo" value={f.otras_prestaciones_diarias} onChange={pon("otras_prestaciones_diarias")} placeholder="0" /></Campo>
                  <Campo e="Comisiones o bonos variables" ayuda="Lo que cobró en los últimos 30 días (art. 89)."><input inputMode="decimal" className="campo" value={f.percepciones_variables} onChange={pon("percepciones_variables")} placeholder="0" /></Campo>
                  <Campo e="Días trabajados que no le pagaron"><input inputMode="decimal" className="campo" value={f.dias_pendientes_pago} onChange={pon("dias_pendientes_pago")} placeholder="0" /></Campo>
                </div></div>
              <div><p className="text-sm font-bold text-marino">Vacaciones</p>
                <div className="mt-2 grid gap-3 sm:grid-cols-2">
                  <Campo e="Días que ya tomó desde su último aniversario"><input inputMode="decimal" className="campo" value={f.vacaciones_tomadas_actual} onChange={pon("vacaciones_tomadas_actual")} placeholder="0" /></Campo>
                  <Campo e="Otros días de años anteriores sin tomar"><input inputMode="decimal" className="campo" value={f.vacaciones_anteriores_dias} onChange={pon("vacaciones_anteriores_dias")} placeholder="0" /></Campo>
                </div>
                <label className="mt-2 flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={f.vacaciones_ultimo_anio} onChange={(e) => setF({ ...f, vacaciones_ultimo_anio: e.target.checked })} />
                  <span>No tomé las vacaciones de mi último año completo</span></label></div>
              <div><p className="text-sm font-bold text-marino">Horas extra del último año</p>
                <div className="mt-2 grid gap-3 sm:grid-cols-2">
                  <Campo e="Horas que trabajaba a la semana" ayuda="Si pasa de la jornada legal (48 h diurna), se pagan dobles y triples."><input inputMode="decimal" className="campo" value={f.horas_semana} onChange={pon("horas_semana")} placeholder="p. ej. 56" /></Campo>
                  <Campo e="Tipo de jornada"><select className="campo" value={f.tipo_jornada} onChange={pon("tipo_jornada")}>
                    <option value="diurna">Diurna</option><option value="mixta">Mixta</option><option value="nocturna">Nocturna</option></select></Campo>
                </div></div>
            </div>}

            <QuieroAbogado calculo={res ? datos : null} />
            <div className="rounded-2xl bg-turquesa-50 p-4 text-sm text-marino">
              <p className="font-bold">¿Es abogado y lleva casos laborales?</p>
              <p className="mt-1 text-slate-600">En Nomira guarda cada cálculo, lo liga al asunto y al cliente, agrega varios periodos de horas extra con la reforma de 40 horas, registra la propuesta de convenio y la imprime con su logotipo.</p>
              <Link href={CONTRATAR} className="mt-2 inline-block font-semibold text-turquesa-700 underline">Ver planes y precios →</Link>
            </div>
          </section>
          <aside className="lg:sticky lg:top-4 lg:self-start">
            <div className="tarjeta space-y-4 p-6 print:shadow-none print:ring-0" aria-live="polite">
              <div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Total bruto estimado</p>
                <p className="text-4xl font-black text-marino" data-prueba="total">{res ? mxn(res.total) : "—"}</p>
                {res && <p className="text-xs text-slate-500">{res.causa_nombre}</p>}</div>
              {!listo && <p className="text-sm text-slate-500">Capture las fechas y el sueldo para ver el cálculo.</p>}
              {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>}
              {res && <>
                <Neto r={res} />
                <Resumen r={res} />
                <Desglose r={res} />
                <div className="print:hidden"><Escenarios r={res} onElegir={(causa, veinte) => setF({ ...f, causa, veinte: veinte === null ? "auto" : veinte ? (causa === "despido_injustificado" ? "si" : "auto") : (causa === "despido_injustificado" ? "auto" : "no") })} /></div>
                <Avisos avisos={res.avisos} />
                <div className="flex flex-wrap gap-2 print:hidden">
                  <button type="button" className="btn-sec flex-1" onClick={() => window.print()}>Imprimir o guardar PDF</button>
                  <button type="button" className="btn-sec flex-1" onClick={copiar}>{copiado ? "¡Copiado!" : "Copiar resumen"}</button>
                </div>
              </>}
              <p className="text-xs text-slate-500">Estimación informativa conforme a la LFT y la LISR vigentes; no es asesoría jurídica ni fiscal. Consulte a su abogado.
                Aplica a trabajadores del apartado A (Ley Federal del Trabajo), en todo el país; el personal al servicio del Estado (apartado B) y de los gobiernos estatales y municipales se rige por otras leyes.</p>
            </div>
          </aside>
        </div>
        <div className="mt-10 flex justify-center print:hidden"><RedesSociales /></div>
      </main>
    </div>
  );
}
