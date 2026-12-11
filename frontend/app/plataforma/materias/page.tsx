"use client";
import { Fragment, useEffect, useState } from "react";
import ShellPlataforma from "@/components/plataforma";
import { Aviso } from "@/components/ui";
import { apiP } from "@/lib/plataforma";

const DIAS: Record<string, string> = { habiles: "días hábiles", naturales: "días naturales", horas: "horas" };

/** Panel de Nomira: catálogo de materias, qué herramientas sirven a cada una y cuántos despachos la eligieron.
 *  Solo cuenta despachos y asuntos; nunca muestra datos de ningún expediente. */
export default function MateriasPanel() {
  const [d, setD] = useState<any>(null);
  const [error, setError] = useState("");
  const [abierta, setAbierta] = useState<string | null>(null);
  useEffect(() => { apiP.get("/materias").then(setD).catch((e) => setError(e.message)); }, []);
  return (
    <ShellPlataforma>
      <h1 className="text-3xl font-extrabold text-marino">Materias jurídicas</h1>
      <p className="mb-4 mt-1 max-w-3xl text-sm text-slate-600">
        El catálogo con el que se organizan los despachos. Cada materia agrupa herramientas (módulos), procedimientos de referencia y plazos legales.
        Las cifras son conteos: no se muestra ningún dato de expedientes.
      </p>
      <Aviso>{error}</Aviso>
      {d && <>
        <div className="mb-4 grid gap-3 sm:grid-cols-3">
          <div className="tarjeta p-4"><div className="text-xs text-slate-500">Materias en el catálogo</div><div className="text-2xl font-extrabold text-marino">{d.materias.length}</div></div>
          <div className="tarjeta p-4"><div className="text-xs text-slate-500">Despachos que ya eligieron sus materias</div><div className="text-2xl font-extrabold text-marino">{d.despachos_que_eligieron}</div></div>
          <div className="tarjeta p-4"><div className="text-xs text-slate-500">Catálogo revisado</div><div className="text-2xl font-extrabold text-marino">{d.revisado}</div></div>
        </div>
        <div className="tarjeta overflow-x-auto">
          <table className="tabla">
            <thead><tr><th>Materia</th><th>Herramientas</th><th className="text-right">Procedimientos</th><th className="text-right">Plazos</th><th className="text-right">Despachos</th><th className="text-right">Asuntos</th><th /></tr></thead>
            <tbody>{d.materias.map((c: any) => (<Fragment key={c.clave}>
              <tr>
                <td><b className="text-marino">{c.nombre}</b>{c.destacada && <span className="mt-0.5 block w-fit whitespace-nowrap rounded-full bg-turquesa-50 px-2 py-0.5 text-[10px] font-semibold text-turquesa-700">En el sitio</span>}</td>
                <td className="text-sm text-slate-600">{c.detalle.modulos.map((x: any) => x.nombre).join(", ") || "Solo las incluidas"}</td>
                <td className="text-right">{c.procedimientos}</td><td className="text-right">{c.plazos}</td>
                <td className="text-right font-semibold">{c.despachos}</td><td className="text-right">{c.asuntos}</td>
                <td><button className="text-sm font-semibold text-turquesa-700 underline" aria-expanded={abierta === c.clave} onClick={() => setAbierta(abierta === c.clave ? null : c.clave)}>{abierta === c.clave ? "Ocultar" : "Ver"}</button></td>
              </tr>
              {abierta === c.clave && <tr><td colSpan={7} className="bg-crema-100">
                <p className="text-sm text-slate-600">{c.descripcion}</p>
                {c.detalle.procedimientos.map((p: any) => <p key={p.clave} className="mt-2 text-sm"><b>{p.nombre}</b> <span className="text-xs text-slate-500">({p.fundamento})</span>: {p.etapas.map((e: any) => e.nombre + (e.plazo ? ` [${e.plazo.dias} ${DIAS[e.plazo.tipo_dias]}]` : "")).join(" → ")}</p>)}
                {!c.detalle.procedimientos.length && <p className="mt-2 text-sm text-slate-500">Sin procedimientos de referencia todavía.</p>}
              </td></tr>}
            </Fragment>))}</tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-slate-500">Los procedimientos y plazos son de referencia y requieren revisión de un abogado antes de presentarlos como definitivos.</p>
      </>}
    </ShellPlataforma>
  );
}
