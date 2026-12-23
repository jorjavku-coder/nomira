"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { mxn } from "@/lib/api";

/** Planes de empresa (por número de trabajadores) leídos del catálogo público; si los precios no están publicados, no se muestra. */
export default function PreciosEmpresa() {
  const [planes, setPlanes] = useState<any[] | null>(null);
  useEffect(() => {
    fetch("/api/precios").then((r) => (r.ok ? r.json() : null))
      .then((c) => setPlanes((c?.paquetes || []).filter((p: any) => p.segmento === "empresa")))
      .catch(() => setPlanes([]));
  }, []);
  if (!planes || !planes.length) return null;
  return (
    <section className="mt-14" aria-labelledby="precios-emp">
      <h2 id="precios-emp" className="font-marca text-2xl font-extrabold text-marino">Un precio según tus trabajadores</h2>
      <p className="mt-1 text-slate-600">Todo incluido: no pagas por módulo. Tus trabajadores no cuentan como usuarios; cada uno entra con su portal.</p>
      <div className="mt-5 grid gap-4 sm:grid-cols-3">
        {planes.map((p) => (
          <Link key={p.id} href={`/precios?para=empresa&plan=${p.clave}`} className={`tarjeta relative block p-5 transition hover:-translate-y-0.5 hover:shadow-md ${p.destacado ? "border-turquesa ring-1 ring-turquesa" : ""}`}>
            {p.destacado && <span className="absolute -top-2.5 left-4 rounded-full bg-turquesa px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-white">Recomendado</span>}
            <p className="font-bold text-marino">{p.nombre}</p>
            <p className="text-sm font-semibold text-turquesa-700">Hasta {p.max_trabajadores} trabajadores</p>
            <p className="mt-2"><span className="font-marca text-3xl font-extrabold text-marino">{mxn(p.precio_mensual).replace(/\.00$/, "")}</span>
              <span className="text-sm text-slate-500"> /mes + IVA</span></p>
            <p className="mt-1 text-xs text-slate-500">{p.usuarios} personas administrando · equivale a ${Math.round(Number(p.precio_mensual) / p.max_trabajadores)} por trabajador</p>
          </Link>))}
      </div>
      <p className="mt-3 text-sm text-slate-600">¿Más trabajadores o varias razones sociales? <a href="#informes" className="font-semibold text-turquesa-700 underline">Pide tu cotización</a>.</p>
    </section>
  );
}
