"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { Aviso } from "@/components/ui";
import { api, mxn } from "@/lib/api";

/** Reportes del despacho para el socio (solo administrador): cobranza, clientes, materias y horas por abogado. */

const hoyISO = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/Mexico_City" });
const inicioMes = () => hoyISO().slice(0, 8) + "01";
const horas = (min: number) => (min / 60).toLocaleString("es-MX", { maximumFractionDigits: 1 }) + " h";
const PERIODOS: [string, () => [string, string]][] = [
  ["Este mes", () => [inicioMes(), hoyISO()]],
  ["Mes pasado", () => { const d = new Date(inicioMes() + "T12:00:00"); d.setDate(0); const f = d.toLocaleDateString("en-CA"); return [f.slice(0, 8) + "01", f]; }],
  ["Este año", () => [hoyISO().slice(0, 5) + "01-01", hoyISO()]],
];

function Cifra({ titulo, valor, nota, alerta }: { titulo: string; valor: string; nota: string; alerta?: boolean }) {
  return <div className="tarjeta p-4"><p className="text-xs font-semibold uppercase text-slate-500">{titulo}</p>
    <p className={`mt-1 text-2xl font-extrabold ${alerta ? "text-red-700" : "text-marino"}`}>{valor}</p><p className="text-xs text-slate-500">{nota}</p></div>;
}

export default function Reportes() {
  const [desde, setDesde] = useState(inicioMes());
  const [hasta, setHasta] = useState(hoyISO());
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    setError("");
    api.get(`/reportes/despacho?desde=${desde}&hasta=${hasta}`).then(setR).catch((e) => setError(e.message));
  }, [desde, hasta]);
  const s = r?.resumen;
  const maxMes = Math.max(1, ...(r?.meses || []).map((x: any) => Math.max(Number(x.cobrado), Number(x.honorarios))));
  return (
    <Shell>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div><p className="text-xs font-bold uppercase tracking-[0.14em] text-turquesa-700">Mi despacho</p>
          <h1 className="text-3xl font-extrabold text-marino">Reportes del despacho</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500">Cuánto cobró, quién le debe, qué materias y clientes le dejan más y las horas de cada abogado. Se arma solo con lo que ya captura.</p></div>
        <button className="btn-sec" onClick={() => api.descargar(`/reportes/despacho.xlsx?desde=${desde}&hasta=${hasta}`, "reporte-despacho.xlsx").catch((e) => setError(e.message))}>Bajar en Excel</button>
      </div>
      <div className="tarjeta mb-5 flex flex-wrap items-end gap-3 p-4">
        <div className="flex flex-wrap gap-1">{PERIODOS.map(([t, fn]) => { const [a, b] = fn(); return (
          <button key={t} onClick={() => { setDesde(a); setHasta(b); }} className={`rounded-full px-3 py-1.5 text-sm font-semibold ${desde === a && hasta === b ? "bg-marino text-white" : "bg-crema text-slate-600"}`}>{t}</button>); })}</div>
        <label className="text-sm"><span className="etiqueta">Desde</span><input type="date" className="campo" value={desde} max={hasta} onChange={(e) => e.target.value && setDesde(e.target.value)} /></label>
        <label className="text-sm"><span className="etiqueta">Hasta</span><input type="date" className="campo" value={hasta} min={desde} max={hoyISO()} onChange={(e) => e.target.value && setHasta(e.target.value)} /></label>
      </div>
      <Aviso>{error}</Aviso>
      {!r && !error && <p className="text-sm text-slate-500">Cargando…</p>}
      {s && <>
        <div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Cifra titulo="Cobrado" valor={mxn(s.cobrado)} nota="Pagos recibidos en el periodo" />
          <Cifra titulo="Honorarios registrados" valor={mxn(s.honorarios_registrados)} nota="Lo que se cargó a clientes en el periodo" />
          <Cifra titulo="Por cobrar hoy" valor={mxn(s.por_cobrar)} nota={`${mxn(s.vencido)} ya vencido · ${s.clientes_con_adeudo} cliente(s)`} alerta={Number(s.vencido) > 0} />
          <Cifra titulo="Horas sin cobrar" valor={horas(s.horas_sin_cobrar_minutos)} nota={`${mxn(s.horas_sin_cobrar_importe)} que puede cobrar`} />
        </div>

        <section className="tarjeta mb-5 p-5"><h2 className="font-bold text-marino">Últimos 6 meses</h2>
          {maxMes <= 1 && <p className="mt-2 text-sm text-slate-500">Aún no hay honorarios ni pagos registrados. Se llenan solos al registrar cobros en Clientes y cobranza.</p>}
          <div className="mt-4 flex h-44 items-end gap-3" role="img" aria-label="Cobrado y honorarios por mes">
            {r.meses.map((x: any) => <div key={x.inicio} className="flex flex-1 flex-col items-center gap-1">
              <div className="flex h-36 w-full items-end justify-center gap-1">
                <div className="w-1/3 rounded-t bg-turquesa" style={{ height: `${(Number(x.cobrado) / maxMes) * 100}%` }} title={`Cobrado ${mxn(x.cobrado)}`} />
                <div className="w-1/3 rounded-t bg-marino/30" style={{ height: `${(Number(x.honorarios) / maxMes) * 100}%` }} title={`Honorarios ${mxn(x.honorarios)}`} /></div>
              <span className="text-xs text-slate-500">{x.mes}</span></div>)}</div>
          <p className="mt-2 flex gap-4 text-xs text-slate-500"><span><span className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-turquesa" />Cobrado</span>
            <span><span className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-marino/30" />Honorarios registrados</span></p></section>

        <div className="grid gap-5 lg:grid-cols-2">
          <section className="tarjeta overflow-hidden"><h2 className="border-b border-crema-300 p-4 font-bold text-marino">Por abogado</h2>
            {r.por_abogado.length ? <table className="w-full text-sm"><thead className="bg-crema/60 text-left text-xs uppercase text-slate-500"><tr>
              <th className="px-4 py-2">Abogado</th><th className="px-4 py-2 text-right">Horas</th><th className="px-4 py-2 text-right">Valor</th><th className="px-4 py-2 text-right">Asuntos</th></tr></thead>
              <tbody className="divide-y divide-crema-200">{r.por_abogado.map((x: any) => <tr key={x.usuario_id}>
                <td className="px-4 py-2 font-semibold text-marino">{x.nombre}</td><td className="px-4 py-2 text-right tabular-nums">{horas(x.minutos)}</td>
                <td className="px-4 py-2 text-right tabular-nums">{mxn(x.importe_horas)}</td><td className="px-4 py-2 text-right">{x.asuntos_activos}</td></tr>)}</tbody></table>
              : <p className="p-4 text-sm text-slate-500">Sin datos.</p>}
            <p className="border-t border-crema-300 p-3 text-xs text-slate-500">Las horas salen del <Link href="/tiempo" className="font-semibold text-turquesa-700 underline">Registro de horas</Link>; los asuntos, de los que tiene a su cargo.</p></section>

          <section className="tarjeta overflow-hidden"><h2 className="border-b border-crema-300 p-4 font-bold text-marino">Por materia</h2>
            {r.por_materia.length ? <table className="w-full text-sm"><thead className="bg-crema/60 text-left text-xs uppercase text-slate-500"><tr>
              <th className="px-4 py-2">Materia</th><th className="px-4 py-2 text-right">Asuntos activos</th><th className="px-4 py-2 text-right">Cobrado</th></tr></thead>
              <tbody className="divide-y divide-crema-200">{r.por_materia.map((x: any) => <tr key={x.materia || "sin"}>
                <td className="px-4 py-2 font-semibold text-marino">{x.nombre}</td><td className="px-4 py-2 text-right">{x.asuntos_activos}</td>
                <td className="px-4 py-2 text-right tabular-nums">{mxn(x.cobrado)}</td></tr>)}</tbody></table>
              : <p className="p-4 text-sm text-slate-500">Sin datos.</p>}
            <p className="border-t border-crema-300 p-3 text-xs text-slate-500">Para que un cobro cuente en su materia, ligue el honorario al asunto al registrarlo.</p></section>
        </div>

        <section className="tarjeta mt-5 overflow-hidden"><h2 className="border-b border-crema-300 p-4 font-bold text-marino">Por cliente</h2>
          {r.por_cliente.length ? <div className="overflow-x-auto"><table className="w-full text-sm"><thead className="bg-crema/60 text-left text-xs uppercase text-slate-500"><tr>
            <th className="px-4 py-2">Cliente</th><th className="px-4 py-2 text-right">Cobrado en el periodo</th><th className="px-4 py-2 text-right">Por cobrar</th><th className="px-4 py-2 text-right">Vencido</th></tr></thead>
            <tbody className="divide-y divide-crema-200">{r.por_cliente.map((x: any) => <tr key={x.cliente_id}>
              <td className="px-4 py-2"><Link href={`/clientes/${x.cliente_id}`} className="font-semibold text-marino hover:underline">{x.cliente}</Link></td>
              <td className="px-4 py-2 text-right tabular-nums">{mxn(x.cobrado)}</td><td className="px-4 py-2 text-right tabular-nums">{mxn(x.por_cobrar)}</td>
              <td className={`px-4 py-2 text-right tabular-nums ${Number(x.vencido) > 0 ? "font-semibold text-red-700" : ""}`}>{mxn(x.vencido)}</td></tr>)}</tbody></table></div>
            : <p className="p-4 text-sm text-slate-500">Sin cobros ni adeudos en el periodo.</p>}</section>
      </>}
    </Shell>
  );
}
