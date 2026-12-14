"use client";
import Link from "next/link";
import { useState } from "react";
import { mxn } from "@/lib/api";

/** Reporte en palabras sencillas del diagnóstico de jornada, en dos versiones: para la empresa y para el trabajador.
 *  Todo sale de lo capturado y del cálculo del servidor; no se guarda nada. Orientativo, no sustituye a un abogado. */

export type TurnoR = { trabaja: boolean; entrada: string; salida: string; comida: string };
const DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
const TIPOS: Record<string, string> = { diurna: "diurna", mixta: "mixta", nocturna: "nocturna" };
const n = (v: any) => Number(v) || 0;
const h = (v: number) => { const r = Math.round(v * 100) / 100; return `${r.toLocaleString("es-MX")} ${r === 1 ? "hora" : "horas"}`; };
const hora12 = (t: string) => { const [a, b] = t.split(":").map(Number); const s = a >= 12 ? "p. m." : "a. m."; return `${((a + 11) % 12) + 1}:${String(b).padStart(2, "0")} ${s}`; };

/** «Lunes a viernes de 9:00 a. m. a 6:00 p. m. (60 min de comida)», agrupando días seguidos con el mismo horario. */
function resumenHorario(turnos: TurnoR[]): string[] {
  const grupos: { de: number; a: number; t: TurnoR }[] = [];
  turnos.forEach((t, i) => {
    if (!t.trabaja) return;
    const g = grupos[grupos.length - 1];
    if (g && g.a === i - 1 && g.t.entrada === t.entrada && g.t.salida === t.salida && g.t.comida === t.comida) g.a = i;
    else grupos.push({ de: i, a: i, t });
  });
  return grupos.map(({ de, a, t }) => {
    const dias = de === a ? DIAS[de] : a === de + 1 ? `${DIAS[de]} y ${DIAS[a].toLowerCase()}` : `${DIAS[de]} a ${DIAS[a].toLowerCase()}`;
    const comida = n(t.comida) ? ` (${n(t.comida)} min de comida)` : " (sin tiempo de comida)";
    return `${dias}: de ${hora12(t.entrada)} a ${hora12(t.salida)}${comida}`;
  });
}

type Props = {
  res: any; total: number; horas: string[]; turnos: TurnoR[] | null; salePorComida: boolean; tipo: string; personas: number;
};

export default function ReporteJornada({ res, total, horas, turnos, salePorComida, tipo, personas }: Props) {
  const [para, setPara] = useState<"empresa" | "trabajador">("empresa");
  const anios: any[] = res.anios;
  const falla = anios.find((f) => !f.cumple);
  const ultimo = anios[anios.length - 1];
  const extraFinal = n(ultimo.horas_extra);
  const dias = horas.filter((x) => n(x) > 0).length;
  const comidaSem = turnos && !salePorComida ? turnos.reduce((s, t) => s + (t.trabaja ? n(t.comida) : 0), 0) / 60 : 0;
  const sabado = n(horas[5]);
  const minutosPorDia = dias ? Math.ceil((extraFinal * 60) / dias) : 0;
  const avisosExtra: string[] = (res.avisos || []).filter((a: string) => !/menores de 18|registrar electrónicamente/.test(a));
  const triples = anios.some((f) => n(f.triples) > 0);

  const veredicto = !falla
    ? { tono: "bien", texto: `Su horario de ${h(total)} a la semana cumple con la jornada máxima en todos los años, hasta 2030.` }
    : falla.anio === anios[0].anio
      ? { tono: "mal", texto: `Hoy su horario de ${h(total)} a la semana ya pasa del máximo legal de ${falla.jornada_maxima} horas. Las horas de más son horas extra y deben pagarse.` }
      : { tono: "atencion", texto: `Hoy cumple, pero desde ${falla.anio} su horario de ${h(total)} a la semana pasa del máximo (${falla.jornada_maxima} horas). Para 2030 sobran ${h(extraFinal)} cada semana.` };

  const bueno: string[] = [];
  const malo: string[] = [];
  anios.filter((f) => f.cumple).length && bueno.push(`Cumple en ${anios.filter((f) => f.cumple).map((f) => f.anio).join(", ")}.`);
  if (dias <= 6) bueno.push("Tiene al menos un día de descanso a la semana.");
  else malo.push("No tiene día de descanso: la ley exige al menos uno por cada seis días trabajados.");
  if (turnos && salePorComida && turnos.some((t) => t.trabaja && n(t.comida) > 0)) bueno.push("La comida no cuenta como trabajo porque la persona puede salir a comer.");
  if (comidaSem > 0) malo.push(`La persona no puede salir a comer, así que esas ${h(comidaSem)} a la semana cuentan como tiempo trabajado.`);
  anios.filter((f) => !f.cumple).forEach((f) => malo.push(`En ${f.anio} el máximo es ${f.jornada_maxima} horas: sobran ${h(n(f.horas_extra))} por semana${n(f.triples) ? `, ${h(n(f.triples))} de ellas al triple` : ""}.`));
  malo.push(...avisosExtra);

  const imprimir = () => {
    document.body.classList.add("solo-reporte");
    const quitar = () => { document.body.classList.remove("solo-reporte"); window.removeEventListener("afterprint", quitar); };
    window.addEventListener("afterprint", quitar);
    window.print();
  };

  return (
    <section id="reporte-jornada" className="tarjeta overflow-hidden" aria-label="Reporte explicado">
      <style>{`@media print { body.solo-reporte * { visibility: hidden !important; } body.solo-reporte #reporte-jornada, body.solo-reporte #reporte-jornada * { visibility: visible !important; }
        body.solo-reporte #reporte-jornada { position: absolute; inset: 0 auto auto 0; width: 100%; box-shadow: none; border: 0; } }`}</style>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-crema-300 bg-crema/60 p-3 print:hidden">
        <div className="flex rounded-xl bg-white p-1 text-sm ring-1 ring-crema-300" role="radiogroup" aria-label="Reporte para">
          {([["empresa", "Para la empresa"], ["trabajador", "Para el trabajador"]] as const).map(([k, t]) => (
            <button key={k} type="button" role="radio" aria-checked={para === k} onClick={() => setPara(k)}
              className={`rounded-lg px-3 py-1.5 font-semibold ${para === k ? "bg-marino text-white" : "text-slate-600"}`}>{t}</button>))}
        </div>
        <button type="button" className="btn-sec px-3 py-1.5 text-sm" onClick={imprimir}>Imprimir o guardar en PDF</button>
      </div>
      <div className="space-y-5 p-5 text-sm leading-relaxed text-slate-700">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Reporte {para === "empresa" ? "para la empresa" : "para el trabajador"} · jornada de 2026 a 2030</p>
          <p className={`mt-2 rounded-xl p-3 font-semibold ${veredicto.tono === "bien" ? "bg-emerald-50 text-emerald-900" : veredicto.tono === "mal" ? "bg-red-50 text-red-900" : "bg-amber-50 text-amber-900"}`}>{veredicto.texto}</p>
        </div>

        <div><h3 className="font-bold text-marino">El horario revisado</h3>
          {turnos ? <ul className="mt-1 list-disc pl-5">{resumenHorario(turnos).map((x) => <li key={x}>{x}</li>)}</ul>
            : <p className="mt-1">{horas.map((x, i) => n(x) > 0 ? `${DIAS[i]}: ${h(n(x))}` : null).filter(Boolean).join(" · ")}</p>}
          <p className="mt-1">Total: <b>{h(total)} a la semana</b>, jornada {TIPOS[tipo] || tipo}{personas > 1 ? `, ${personas.toLocaleString("es-MX")} personas con este horario` : ""}.</p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div><h3 className="font-bold text-emerald-800">✓ Lo que está bien</h3>
            {bueno.length ? <ul className="mt-1 list-disc space-y-1 pl-5">{bueno.map((x) => <li key={x}>{x}</li>)}</ul> : <p className="mt-1 text-slate-500">—</p>}</div>
          <div><h3 className="font-bold text-red-800">✗ Lo que hay que atender</h3>
            {malo.length ? <ul className="mt-1 list-disc space-y-1 pl-5">{malo.map((x) => <li key={x}>{x}</li>)}</ul> : <p className="mt-1 text-slate-500">Nada por ahora.</p>}</div>
        </div>

        {para === "empresa" ? <div><h3 className="font-bold text-marino">Qué hacer</h3>
          <ol className="mt-1 list-decimal space-y-1.5 pl-5">
            {extraFinal > 0 && <li><b>Ajustar el horario antes de {falla.anio}.</b> Para llegar a {ultimo.jornada_maxima} horas en 2030 hay que quitar {h(extraFinal)} por semana:
              {dias ? ` por ejemplo, salir unos ${minutosPorDia} minutos antes (o entrar más tarde) cada día que se trabaja` : ""}
              {sabado > 0 && sabado >= extraFinal ? ", o dejar de trabajar el sábado" : ""}. Puede hacerlo poco a poco, al ritmo de cada año.</li>}
            {comidaSem > 0 && <li><b>Dejar salir a comer.</b> Si la persona puede salir del centro de trabajo, la comida no cuenta como trabajo y el total baja a {h(total - comidaSem)} a la semana.</li>}
            {extraFinal > 0 && <li><b>Si mantiene el horario, pague las horas extra.</b> Se pagan al doble{triples ? " y, las que pasan del límite semanal, al triple" : ""}.
              En {ultimo.anio} costarían {mxn(ultimo.costo_semanal)} a la semana por persona ({mxn(personas > 1 ? ultimo.costo_anual_total : ultimo.costo_anual)} al año{personas > 1 ? " por todas" : ""}). No pagarlas puede terminar en una demanda.</li>}
            <li><b>Registre la entrada y salida de cada persona</b> en un sistema electrónico: es obligatorio desde el 1 de enero de 2027.</li>
            <li><b>Ponga el horario por escrito</b> en el contrato o el reglamento interior, con los días de descanso.</li>
            <li>Las personas menores de 18 años no pueden trabajar horas extra.</li>
            <li>Antes de cambiar horarios o sueldos, revíselo con su abogado laboral.</li>
          </ol></div>
          : <div><h3 className="font-bold text-marino">Qué puede hacer usted</h3>
            <ol className="mt-1 list-decimal space-y-1.5 pl-5">
              {falla ? <li><b>Las horas de más son horas extra y se las deben pagar</b> al doble{triples ? " (y al triple las que pasan del límite semanal)" : ""}.
                Con su sueldo, en {falla.anio} serían {mxn(falla.costo_semanal)} a la semana.</li>
                : <li><b>Su horario está dentro de la ley.</b> Si un día le piden quedarse más tiempo, esas horas son extra y se pagan aparte.</li>}
              {comidaSem > 0 && <li><b>Si no lo dejan salir a comer, ese tiempo cuenta como trabajado</b> ({h(comidaSem)} a la semana en su caso).</li>}
              <li><b>Guarde pruebas de su horario:</b> anote cada día a qué hora entra y sale, y conserve mensajes, correos o fotos del checador. Desde 2027 su patrón debe llevar un registro electrónico; puede pedirle una copia.</li>
              <li><b>Hable primero con su patrón o con Recursos Humanos</b> y pida por escrito su horario y el pago de las horas extra.</li>
              <li><b>No deje pasar el tiempo:</b> por regla general, el pago de horas extra se puede reclamar hasta un año después de que se trabajaron.</li>
              <li>Si no se resuelve, un abogado laboral o la Procuraduría de la Defensa del Trabajo (gratuita) puede orientarle.{" "}
                <Link href="/calculadora-finiquito" className="font-semibold text-turquesa-700 underline print:no-underline">Calcule su finiquito y pida que un abogado revise su caso</Link>.</li>
            </ol></div>}

        <p className="border-t border-crema-300 pt-3 text-xs text-slate-500">Reporte orientativo hecho con los datos capturados en nomirasoft.com/calculadora-jornada; Nomira no guarda nada.
          No es asesoría legal: confírmelo con un abogado. Valor de la hora usado: {mxn(res.valor_hora)}. Fundamento: {res.fundamento}</p>
      </div>
    </section>
  );
}
