"use client";
import { Fragment, useEffect, useState } from "react";
import ShellPlataforma from "@/components/plataforma";
import { Aviso } from "@/components/ui";
import { apiP } from "@/lib/plataforma";

const DIAS: Record<string, string> = { habiles: "días hábiles", naturales: "días naturales", horas: "horas" };
const LISTAS: [string, string, string][] = [
  ["tipos_expediente", "Tipos de expediente", "Uno por renglón"],
  ["documentos", "Documentos requeridos", "Uno por renglón"],
  ["checklist", "Checklist de trabajo", "Un paso por renglón"],
  ["fuentes", "Fuentes jurídicas", "Leyes, reglamentos o criterios"],
  ["calculadoras", "Calculadoras relacionadas", "Ruta de cada una, por ejemplo /calculadora-pension-imss"],
];

/** Panel de Nomira: especialidades (materias) del catálogo. El superadministrador las habilita, las ordena y edita lo que
 *  trae cada una. Solo cuenta despachos y asuntos; nunca muestra datos de expedientes. */
export default function EspecialidadesPanel() {
  const [d, setD] = useState<any>(null);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [abierta, setAbierta] = useState<string | null>(null);
  const cargar = () => apiP.get("/materias").then(setD).catch((e) => setError(e.message));
  useEffect(() => { cargar(); }, []);
  const guardar = async (clave: string, cambios: any, msg: string) => {
    setError(""); setOk("");
    try { await apiP.patch(`/materias/${clave}`, cambios); setOk(msg); cargar(); } catch (e: any) { setError(e.message); }
  };
  const editable = !!d?.puede_editar;
  return (
    <ShellPlataforma>
      <h1 className="text-3xl font-extrabold text-marino">Especialidades y materias</h1>
      <p className="mb-4 mt-1 max-w-3xl text-sm text-slate-600">
        El catálogo con el que se organizan los despachos. Cada especialidad agrupa módulos, procedimientos, plazos, documentos y fuentes.
        Deshabilitar una solo deja de ofrecerla: quien ya la eligió la conserva. Las cifras son conteos, sin datos de expedientes.
      </p>
      {!editable && d && <Aviso tipo="info">Puede consultar el catálogo; solo un superadministrador puede cambiarlo.</Aviso>}
      <Aviso>{error}</Aviso>
      {ok && <Aviso tipo="ok">{ok}</Aviso>}
      {d && <>
        <div className="mb-4 grid gap-3 sm:grid-cols-3">
          <div className="tarjeta p-4"><div className="text-xs text-slate-500">Habilitadas</div><div className="text-2xl font-extrabold text-marino">{d.materias.filter((c: any) => c.habilitada).length} de {d.materias.length}</div></div>
          <div className="tarjeta p-4"><div className="text-xs text-slate-500">Despachos que ya eligieron sus materias</div><div className="text-2xl font-extrabold text-marino">{d.despachos_que_eligieron}</div></div>
          <div className="tarjeta p-4"><div className="text-xs text-slate-500">Catálogo legal revisado</div><div className="text-2xl font-extrabold text-marino">{d.revisado}</div></div>
        </div>
        <div className="tarjeta overflow-x-auto">
          <table className="tabla">
            <thead><tr><th>Especialidad</th><th className="text-center">Habilitada</th><th className="text-center">Principal</th><th>Módulos</th><th className="text-right">Despachos</th><th className="text-right">Asuntos</th><th /></tr></thead>
            <tbody>{d.materias.map((c: any) => (<Fragment key={c.clave}>
              <tr className={c.habilitada ? "" : "opacity-60"}>
                <td><b className="text-marino">{c.nombre}</b>
                  {c.principal_en > 0 && <span className="block text-[11px] text-slate-500">Especialidad principal de {c.principal_en} despacho(s)</span>}</td>
                <td className="text-center"><input type="checkbox" className="h-4 w-4 accent-turquesa" disabled={!editable} checked={c.habilitada} aria-label={`Habilitar ${c.nombre}`}
                  onChange={(e) => guardar(c.clave, { habilitada: e.target.checked }, e.target.checked ? `«${c.nombre}» habilitada.` : `«${c.nombre}» ya no se ofrece. Quien la eligió la conserva.`)} /></td>
                <td className="text-center"><input type="checkbox" className="h-4 w-4 accent-turquesa" disabled={!editable} checked={c.destacada} aria-label={`Marcar ${c.nombre} como principal`}
                  onChange={(e) => guardar(c.clave, { destacada: e.target.checked }, `«${c.nombre}» ${e.target.checked ? "marcada" : "desmarcada"} como principal.`)} /></td>
                <td className="text-sm text-slate-600">{c.detalle.modulos.map((x: any) => x.nombre).join(", ") || "Solo las incluidas"}</td>
                <td className="text-right font-semibold">{c.despachos}</td><td className="text-right">{c.asuntos}</td>
                <td><button className="text-sm font-semibold text-turquesa-700 underline" aria-expanded={abierta === c.clave} onClick={() => setAbierta(abierta === c.clave ? null : c.clave)}>{abierta === c.clave ? "Cerrar" : editable ? "Editar" : "Ver"}</button></td>
              </tr>
              {abierta === c.clave && <tr><td colSpan={7} className="bg-crema-100"><Ficha c={c} d={d} editable={editable} guardar={guardar} /></td></tr>}
            </Fragment>))}</tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-slate-500">Los procedimientos y plazos son de referencia y requieren revisión de un abogado antes de presentarlos como definitivos.</p>
      </>}
    </ShellPlataforma>
  );
}

function Ficha({ c, d, editable, guardar }: any) {
  const cfg = c.config;
  const [f, setF] = useState<any>({ ...cfg, ...Object.fromEntries(LISTAS.map(([k]) => [k, (cfg[k] || []).join("\n")])) });
  const lista = (v: string) => v.split("\n").map((s) => s.trim()).filter(Boolean);
  return (
    <div>
      <div className="grid gap-3 md:grid-cols-2">
        <label className="text-sm">Nombre<input className="campo mt-1" disabled={!editable} value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></label>
        <label className="text-sm">Orden<input type="number" min={0} className="campo mt-1" disabled={!editable} value={f.orden} onChange={(e) => setF({ ...f, orden: Number(e.target.value) })} /></label>
        <label className="text-sm md:col-span-2">Descripción<textarea className="campo mt-1" rows={2} disabled={!editable} value={f.descripcion} onChange={(e) => setF({ ...f, descripcion: e.target.value })} /></label>
        <fieldset className="text-sm md:col-span-2"><legend>Módulos compatibles</legend>
          <div className="mt-1 flex flex-wrap gap-3">{d.modulos.map((x: any) => (
            <label key={x.clave} className="flex items-center gap-1"><input type="checkbox" className="accent-turquesa" disabled={!editable} checked={(f.modulos || []).includes(x.clave)}
              onChange={(e) => setF({ ...f, modulos: e.target.checked ? [...f.modulos, x.clave] : f.modulos.filter((y: string) => y !== x.clave) })} />{x.nombre}</label>))}</div></fieldset>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" className="accent-turquesa" disabled={!editable} checked={!!f.visible_home} onChange={(e) => setF({ ...f, visible_home: e.target.checked })} />Mostrar en el home</label>
        <div />
        {LISTAS.map(([k, t, ayuda]) => (
          <label key={k} className="text-sm">{t}<textarea className="campo mt-1" rows={4} disabled={!editable} placeholder={ayuda} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} /></label>))}
      </div>
      {editable && <div className="mt-3 flex gap-2">
        <button className="btn-turquesa" onClick={() => guardar(c.clave, {
          nombre: f.nombre, descripcion: f.descripcion, orden: f.orden, modulos: f.modulos, visible_home: !!f.visible_home,
          ...Object.fromEntries(LISTAS.map(([k]) => [k, lista(f[k])])),
        }, `«${f.nombre}» guardada.`)}>Guardar cambios</button>
      </div>}
      <h3 className="mt-4 text-sm font-semibold text-marino">Procedimientos y etapas de referencia</h3>
      {c.detalle.procedimientos.map((p: any) => <p key={p.clave} className="mt-1 text-sm"><b>{p.nombre}</b> <span className="text-xs text-slate-500">({p.fundamento})</span>: {p.etapas.map((e: any) => e.nombre + (e.plazo ? ` [${e.plazo.dias} ${DIAS[e.plazo.tipo_dias]}]` : "")).join(" → ")}</p>)}
      {!c.detalle.procedimientos.length && <p className="mt-1 text-sm text-slate-500">Sin procedimientos de referencia todavía.</p>}
      <p className="mt-2 text-xs text-slate-500">Última modificación: {cfg.actualizado_en ? `${new Date(cfg.actualizado_en).toLocaleString("es-MX")} por ${cfg.actualizado_por}` : "valores iniciales"}</p>
    </div>
  );
}
