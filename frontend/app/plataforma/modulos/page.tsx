"use client";
import { useEffect, useMemo, useState } from "react";
import ShellPlataforma from "@/components/plataforma";
import { Aviso } from "@/components/ui";
import { apiP } from "@/lib/plataforma";

const ESTADO: Record<string, [string, string, string]> = {
  activo: ["Activo", "bg-turquesa-50 text-turquesa-700", "Disponible para quien lo tenga contratado."],
  beta: ["Beta", "bg-violet-50 text-violet-700", "Solo para los despachos que usted marque como beta."],
  pausado: ["Pausado", "bg-amber-50 text-amber-800", "Nadie nuevo lo puede activar; quien ya lo tiene lo conserva."],
  deshabilitado: ["Deshabilitado", "bg-slate-200 text-slate-700", "Nadie lo usa. El código, la configuración y los datos se conservan."],
};
const TIPO: Record<string, string> = { contratable: "Se contrata por despacho", incluido: "Incluido en todos los planes", publico: "Sitio / clientes finales" };
const OFERTA: Record<string, string> = { principal: "Oferta principal", complemento: "Complemento", oculto: "Oculto comercialmente", b2c: "Línea B2C" };

function Pastilla({ e }: { e: string }) {
  const x = ESTADO[e] || ESTADO.activo;
  return <span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-semibold ${x[1]}`}>{x[0]}</span>;
}

/** Panel de Nomira: Administrador de módulos. Catálogo central de todo lo que hace Nomira: estado, visibilidad comercial,
 *  textos y orden. Se guarda en la base de datos: no hay que tocar código ni desplegar. Nada de esto borra datos. */
export default function AdministradorModulos() {
  const [d, setD] = useState<any>(null);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [abierto, setAbierto] = useState<string | null>(null);
  const [filtro, setFiltro] = useState("todos");
  const cargar = () => apiP.get("/modulos").then(setD).catch((e) => setError(e.message));
  useEffect(() => { cargar(); }, []);

  const guardar = async (clave: string, cambios: any, msg = "Guardado.") => {
    setError(""); setOk("");
    try {
      const nuevo = await apiP.patch(`/modulos/${clave}`, cambios);
      setD((x: any) => ({ ...x, modulos: x.modulos.map((y: any) => (y.clave === clave ? nuevo : y)).sort((a: any, b: any) => a.orden - b.orden) }));
      setOk(msg);
    } catch (e: any) { setError(e.message); }
  };

  const lista = useMemo(() => (d?.modulos || []).filter((x: any) =>
    filtro === "todos" ? true : filtro === "visibles" ? x.visible_home || x.visible_precios : filtro === "ocultos" ? !x.visible_home && !x.visible_precios : x.estado === filtro), [d, filtro]);
  const editable = !!d?.puede_editar;

  return (
    <ShellPlataforma>
      <h1 className="text-3xl font-extrabold text-marino">Administrador de módulos</h1>
      <p className="mb-4 mt-1 max-w-3xl text-sm text-slate-600">
        Todo lo que hace Nomira en un solo lugar. El <b>estado</b> decide quién puede usarlo; la <b>visibilidad</b> decide dónde se ofrece.
        Son independientes: un módulo puede estar oculto en la página y activo para un despacho. Ningún cambio borra información.
      </p>
      {!editable && d && <Aviso tipo="info">Puede consultar el catálogo; solo un superadministrador puede cambiarlo.</Aviso>}
      <Aviso>{error}</Aviso>
      {ok && <Aviso tipo="ok">{ok}</Aviso>}
      {d && <>
        <EnfoquePensiones editable={editable} onAplicado={(m) => { setOk(m); cargar(); }} onError={setError} />
        <div className="mb-4 grid gap-3 sm:grid-cols-4">
          {(["activo", "beta", "pausado", "deshabilitado"] as const).map((e) => (
            <button key={e} onClick={() => setFiltro(filtro === e ? "todos" : e)} className={`tarjeta p-4 text-left ${filtro === e ? "ring-2 ring-turquesa" : ""}`}>
              <div className="text-xs text-slate-500">{ESTADO[e][0]}</div>
              <div className="text-2xl font-extrabold text-marino">{d.modulos.filter((x: any) => x.estado === e).length}</div>
              <div className="text-[11px] text-slate-500">{ESTADO[e][2]}</div>
            </button>))}
        </div>
        <div className="mb-3 flex flex-wrap gap-2 text-sm">
          {[["todos", "Todos"], ["visibles", "Visibles en el sitio"], ["ocultos", "Ocultos comercialmente"]].map(([k, t]) => (
            <button key={k} onClick={() => setFiltro(k)} className={`rounded-full border px-3 py-1 ${filtro === k ? "border-marino bg-marino text-white" : "border-crema-300 bg-white"}`}>{t}</button>))}
        </div>
        <div className="tarjeta overflow-x-auto">
          <table className="tabla">
            <thead><tr><th>Módulo</th><th>Estado</th><th className="text-center">Home</th><th className="text-center">Precios</th><th className="text-center">Se puede contratar</th><th className="text-right">Despachos</th><th className="text-right">Orden</th><th /></tr></thead>
            <tbody>{lista.map((x: any) => (
              <Fila key={x.clave} x={x} d={d} editable={editable} abierto={abierto === x.clave}
                onAbrir={() => setAbierto(abierto === x.clave ? null : x.clave)} guardar={guardar} />))}</tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-slate-500">El sitio web (home, precios y menú público) usará estas casillas en la siguiente etapa. El estado y «Se puede contratar» ya se aplican hoy en la app, el registro y la tienda de módulos.</p>
      </>}
    </ShellPlataforma>
  );
}

function Fila({ x, d, editable, abierto, onAbrir, guardar }: any) {
  const [f, setF] = useState<any>(x);
  const [hist, setHist] = useState<any[] | null>(null);
  useEffect(() => { setF(x); }, [x]);
  useEffect(() => { if (abierto && hist === null) apiP.get(`/modulos/${x.clave}/historial`).then(setHist).catch(() => setHist([])); }, [abierto]);
  const caja = (k: string) => (
    <input type="checkbox" className="h-4 w-4 accent-turquesa" disabled={!editable} checked={!!x[k]} aria-label={d.visibilidad[k] || k}
      onChange={(e) => guardar(x.clave, { [k]: e.target.checked })} />);
  const cambiarEstado = (e: string) => {
    if (e === "deshabilitado" && !confirm(`¿Deshabilitar «${x.nombre}»? Nadie podrá usarlo hasta que lo vuelva a activar. Sus datos se conservan.`)) return;
    guardar(x.clave, { estado: e }, `«${x.nombre}» ahora está ${ESTADO[e][0].toLowerCase()}.`);
  };
  const lista = (v: string) => v.split("\n").map((s) => s.trim()).filter(Boolean);
  return (<>
    <tr>
      <td><b className="text-marino">{x.nombre}</b>
        <span className="block text-[11px] text-slate-500">{TIPO[x.tipo]} · {OFERTA[x.oferta] || ""}{x.destacado ? " · Destacado" : ""}</span></td>
      <td>{editable && !x.sin_apagar ? (
        <select className="campo py-1 text-sm" value={x.estado} onChange={(e) => cambiarEstado(e.target.value)} aria-label={`Estado de ${x.nombre}`}>
          {d.estados.map((e: string) => <option key={e} value={e}>{ESTADO[e][0]}</option>)}</select>) : <Pastilla e={x.estado} />}</td>
      <td className="text-center">{caja("visible_home")}</td>
      <td className="text-center">{caja("visible_precios")}</td>
      <td className="text-center">{x.tipo === "contratable" ? caja("disponible_contratacion") : <span className="text-xs text-slate-400">—</span>}</td>
      <td className="text-right">{x.despachos ?? "—"}{x.beta ? <span className="block text-[11px] text-violet-700">{x.beta} beta</span> : null}</td>
      <td className="text-right">{x.orden}</td>
      <td><button className="text-sm font-semibold text-turquesa-700 underline" aria-expanded={abierto} onClick={onAbrir}>{abierto ? "Cerrar" : editable ? "Editar" : "Ver"}</button></td>
    </tr>
    {abierto && <tr><td colSpan={8} className="bg-crema-100">
      <div className="grid gap-3 md:grid-cols-2">
        <label className="text-sm">Nombre comercial<input className="campo mt-1" disabled={!editable} value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></label>
        <label className="text-sm">Nombre interno<input className="campo mt-1" disabled={!editable} value={f.nombre_interno} onChange={(e) => setF({ ...f, nombre_interno: e.target.value })} />
          <span className="text-[11px] text-slate-500">Identificador permanente: <code>{x.clave}</code></span></label>
        <label className="text-sm md:col-span-2">Descripción<textarea className="campo mt-1" rows={2} disabled={!editable} value={f.descripcion} onChange={(e) => setF({ ...f, descripcion: e.target.value })} /></label>
        <label className="text-sm">Beneficios comerciales (uno por renglón)<textarea className="campo mt-1" rows={3} disabled={!editable} value={(f.beneficios || []).join("\n")} onChange={(e) => setF({ ...f, beneficios: e.target.value.split("\n") })} /></label>
        <div className="grid gap-3">
          <label className="text-sm">Categoría<select className="campo mt-1" disabled={!editable} value={f.categoria} onChange={(e) => setF({ ...f, categoria: e.target.value })}>
            {d.categorias.map((c: string) => <option key={c}>{c}</option>)}</select></label>
          <div className="grid grid-cols-2 gap-3">
            <label className="text-sm">Orden<input type="number" min={0} className="campo mt-1" disabled={!editable} value={f.orden} onChange={(e) => setF({ ...f, orden: Number(e.target.value) })} /></label>
            <label className="text-sm">Ícono<input className="campo mt-1" disabled={!editable} value={f.icono} onChange={(e) => setF({ ...f, icono: e.target.value })} /></label>
          </div>
        </div>
        <label className="text-sm md:col-span-2">Imagen o captura (https://… o /ruta)<input className="campo mt-1" disabled={!editable} value={f.imagen} onChange={(e) => setF({ ...f, imagen: e.target.value })} /></label>
        <fieldset className="text-sm md:col-span-2"><legend>Especialidades relacionadas</legend>
          <div className="mt-1 flex flex-wrap gap-3">{Object.entries(d.especialidades).map(([k, t]: any) => (
            <label key={k} className="flex items-center gap-1"><input type="checkbox" className="accent-turquesa" disabled={!editable} checked={(f.especialidades || []).includes(k)}
              onChange={(e) => setF({ ...f, especialidades: e.target.checked ? [...(f.especialidades || []), k] : f.especialidades.filter((y: string) => y !== k) })} />{t}</label>))}</div></fieldset>
        <fieldset className="text-sm md:col-span-2"><legend>Dónde se muestra</legend>
          <div className="mt-1 flex flex-wrap gap-3">{Object.entries(d.visibilidad).map(([k, t]: any) => (
            <label key={k} className="flex items-center gap-1"><input type="checkbox" className="accent-turquesa" disabled={!editable} checked={!!f[k]} onChange={(e) => setF({ ...f, [k]: e.target.checked })} />{t}</label>))}</div></fieldset>
        <label className="text-sm">Depende de (uno por renglón, clave)<textarea className="campo mt-1" rows={2} disabled={!editable} value={(f.dependencias || []).join("\n")} onChange={(e) => setF({ ...f, dependencias: e.target.value.split("\n") })} /></label>
        <div className="text-xs text-slate-600">
          {x.nota && <p className="mb-1">{x.nota}</p>}
          <p>Páginas: {x.rutas.join(", ") || "—"}</p>
          <p>Precio adicional: se administra en Comercial → Configuración.</p>
          <p className="mt-1">Última modificación: {x.actualizado_en ? `${new Date(x.actualizado_en).toLocaleString("es-MX")} por ${x.actualizado_por}` : "valores iniciales"}</p>
        </div>
      </div>
      {editable && <div className="mt-3 flex gap-2">
        <button className="btn-turquesa" onClick={() => guardar(x.clave, {
          nombre: f.nombre, nombre_interno: f.nombre_interno, descripcion: f.descripcion, beneficios: lista((f.beneficios || []).join("\n")),
          categoria: f.categoria, orden: f.orden, icono: f.icono, imagen: f.imagen, especialidades: f.especialidades,
          dependencias: lista((f.dependencias || []).join("\n")),
          ...Object.fromEntries(Object.keys(d.visibilidad).map((k) => [k, !!f[k]])),
        }, `«${f.nombre}» guardado.`)}>Guardar cambios</button>
        <button className="btn-sec" onClick={() => setF(x)}>Deshacer</button>
      </div>}
      <h3 className="mt-4 text-sm font-semibold text-marino">Historial</h3>
      {hist === null ? <p className="text-xs text-slate-500">Cargando…</p> : hist.length === 0 ? <p className="text-xs text-slate-500">Sin cambios todavía.</p> : (
        <ul className="mt-1 max-h-48 overflow-y-auto text-xs text-slate-600">{hist.map((h, i) => (
          <li key={i}>{new Date(h.fecha).toLocaleString("es-MX")} · {h.quien} · {h.accion === "catalogo_modulo_cambiado" ? `cambió ${Object.keys(h.detalle.cambios || {}).join(", ")}` : `${h.accion.replaceAll("_", " ")}${h.organizacion_id ? ` (cliente #${h.organizacion_id})` : ""}`}</li>))}</ul>)}
    </td></tr>}
  </>);
}


const CAMPOS: Record<string, string> = { visible_home: "home", visible_precios: "precios", visible_materias: "materias", visible_herramientas: "herramientas gratis",
  visible_menu_publico: "menú público", destacado: "destacado", habilitada: "habilitada", disponible_contratacion: "se puede contratar", visible_publico: "visible en la página",
  nombre: "nombre", especialidades: "especialidades", modulos_fijos: "módulos fijos" };
const valor = (v: any) => (typeof v === "boolean" ? (v ? "sí" : "no") : Array.isArray(v) ? (v.join(", ") || "ninguno") : String(v));

/** Configuración inicial con enfoque en pensiones: vista previa de cada cambio y botón para aplicarla. Solo cambia
 *  visibilidad, nombres y destacados; nunca precios, estados, datos ni suscripciones vigentes. */
function EnfoquePensiones({ editable, onAplicado, onError }: { editable: boolean; onAplicado: (m: string) => void; onError: (m: string) => void }) {
  const [vista, setVista] = useState<any>(null);
  const [abierto, setAbierto] = useState(false);
  const [aplicando, setAplicando] = useState(false);
  const cargar = () => apiP.get("/modulos/enfoque-pensiones").then(setVista).catch((e) => onError(e.message));
  useEffect(() => { cargar(); }, []);
  if (!vista) return null;
  const total = vista.modulos.length + vista.planes.length + (vista.especialidades || []).length;
  if (total === 0) return (
    <div className="mb-4 rounded-xl border border-turquesa-200 bg-turquesa-50 px-4 py-3 text-sm text-turquesa-800">
      ✓ El enfoque en pensiones está aplicado: la página de precios muestra Independiente Pensiones y Despacho Pensiones.</div>);
  return (
    <section className="tarjeta mb-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="max-w-2xl">
          <h2 className="font-semibold text-marino">Enfoque en pensiones y seguridad social</h2>
          <p className="mt-1 text-sm text-slate-600">Deja visibles solo los módulos de pensiones y los planes <b>Independiente Pensiones ($379)</b> y <b>Despacho Pensiones ($1,090)</b>.
            El home muestra solo la especialidad de pensiones. Lo demás se oculta, no se borra: quien ya lo tiene lo sigue usando y el equipo puede cotizarlo. No cambia precios.</p>
        </div>
        <button className="btn-sec" aria-expanded={abierto} onClick={() => setAbierto(!abierto)}>{abierto ? "Ocultar vista previa" : `Ver vista previa (${total} cambios)`}</button>
      </div>
      {abierto && <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <div><h3 className="text-sm font-semibold text-marino">Planes</h3>
          <ul className="mt-1 space-y-1 text-sm">{vista.planes.map((x: any) => (
            <li key={x.id}><b>{x.nombre}</b> (${Number(x.precio_mensual).toLocaleString("es-MX")}): {Object.entries(x.cambios).map(([k, v]: any) => `${CAMPOS[k] || k}: ${valor(v[0])} → ${valor(v[1])}`).join(" · ")}</li>))}</ul></div>
        {(vista.especialidades || []).length > 0 && <div className="lg:col-span-2"><h3 className="text-sm font-semibold text-marino">Especialidades en el home</h3>
          <p className="mt-1 text-sm">{vista.especialidades.map((x: any) => `${x.nombre}: ${x.cambios.visible_home ? (x.cambios.visible_home[1] ? "se muestra" : "se oculta") : "se habilita"}`).join(" · ")}</p></div>}
        <div><h3 className="text-sm font-semibold text-marino">Módulos</h3>
          <ul className="mt-1 max-h-72 space-y-1 overflow-y-auto text-sm">{vista.modulos.map((x: any) => (
            <li key={x.clave}><b>{x.nombre}</b>: {Object.entries(x.cambios).map(([k, v]: any) => `${CAMPOS[k] || k}: ${valor(v[0])} → ${valor(v[1])}`).join(" · ")}</li>))}</ul></div>
      </div>}
      {abierto && editable && <button className="btn-turquesa mt-4" disabled={aplicando} onClick={async () => {
        if (!confirm("¿Aplicar el enfoque en pensiones? Cambia lo que se muestra en la página de precios en cuanto lo aplique.")) return;
        setAplicando(true);
        try { await apiP.post("/modulos/enfoque-pensiones", {}); onAplicado("Enfoque en pensiones aplicado. Revise nomirasoft.com/precios."); setAbierto(false); cargar(); }
        catch (e: any) { onError(e.message); } finally { setAplicando(false); }
      }}>{aplicando ? "Aplicando…" : "Aplicar enfoque en pensiones"}</button>}
    </section>
  );
}
