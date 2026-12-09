"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import BotonAyuda from "@/components/BotonAyuda";
import Shell, { useSesion } from "@/components/Shell";
import { Aviso, Modal } from "@/components/ui";
import { api, fecha } from "@/lib/api";
import { ESTADO_CT } from "@/lib/contratos";


export default function Contratos() {
  const sesion = useSesion();
  const editor = sesion && ["administrador", "analista"].includes(sesion.usuario.rol);
  const [lista, setLista] = useState<any[] | null>(null);
  const [error, setError] = useState("");
  const [nuevo, setNuevo] = useState(false);
  const [filtro, setFiltro] = useState("todos");
  useEffect(() => { api.get("/contratos").then(setLista).catch((e) => setError(e.message)); }, []);
  const vistos = (lista || []).filter((c) => filtro === "todos" || c.estado === filtro);
  const cuenta = (e: string) => (lista || []).filter((c) => c.estado === e).length;

  return (
    <Shell>
      <div className="mb-1 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3"><h1 className="text-3xl font-extrabold text-marino">Contratos y firma</h1><BotonAyuda modulo="contratos" /></div>
        {editor && <button className="btn-primario" onClick={() => setNuevo(true)}>+ Nuevo contrato</button>}
      </div>
      <p className="mb-4 max-w-3xl text-sm text-slate-600">
        Redacte desde una plantilla, firme usted y mande a su cliente un enlace para que firme desde el celular. Al firmar todos,
        cada quien recibe el PDF con las firmas y la constancia de firma electrónica.
      </p>
      <Aviso>{error}</Aviso>
      <div className="mb-3 flex flex-wrap gap-2 text-sm">
        {[["todos", "Todos"], ["borrador", "Borradores"], ["en_firma", "En firma"], ["firmado", "Firmados"], ["rechazado", "Rechazados"]].map(([k, t]) => (
          <button key={k} onClick={() => setFiltro(k)}
            className={`rounded-full px-3 py-1 font-semibold ${filtro === k ? "bg-marino text-white" : "bg-white text-slate-600 ring-1 ring-crema-300"}`}>
            {t}{k !== "todos" && lista ? ` (${cuenta(k)})` : ""}
          </button>))}
      </div>
      {lista && vistos.length === 0 && (
        <div className="tarjeta p-8 text-center text-slate-500">
          {lista.length === 0 ? <>Todavía no hay contratos.{editor && <> Pulse <b>«+ Nuevo contrato»</b> y elija una plantilla: en dos minutos lo tiene listo para firma.</>}</> : "No hay contratos con ese filtro."}
        </div>)}
      {vistos.length > 0 && (
        <div className="tarjeta overflow-x-auto">
          <table className="tabla">
            <thead><tr><th>Contrato</th><th>Cliente</th><th>Estado</th><th>Firmas</th><th>Fecha</th></tr></thead>
            <tbody>
              {vistos.map((c) => (
                <tr key={c.id}>
                  <td><Link className="font-semibold text-marino hover:underline" href={`/contratos/${c.id}`}>{c.titulo}</Link><div className="text-xs text-slate-500">{c.folio}</div></td>
                  <td>{c.cliente || <span className="text-slate-400">—</span>}</td>
                  <td><span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${ESTADO_CT[c.estado]}`}>{c.vencido ? "Enlaces vencidos" : c.estado_texto}</span></td>
                  <td className="text-sm">{c.firmados} de {c.firmantes}{c.estado === "en_firma" && c.pendientes.length > 0 &&
                    <div className="text-xs text-slate-500">Falta: {c.pendientes.join(", ")}</div>}</td>
                  <td className="text-sm text-slate-600">{fecha(c.firmado_en || c.enviado_en || c.creado_en)}</td>
                </tr>))}
            </tbody>
          </table>
        </div>)}
      {nuevo && <Nuevo onCerrar={() => setNuevo(false)} />}
    </Shell>
  );
}

function Nuevo({ onCerrar }: { onCerrar: () => void }) {
  const [pl, setPl] = useState<any>(null);
  const [clientes, setClientes] = useState<any[]>([]);
  const [elegida, setElegida] = useState("servicios_profesionales");
  const [cliente, setCliente] = useState("");
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);
  useEffect(() => {
    api.get("/contratos/plantillas").then(setPl).catch((e) => setError(e.message));
    api.get("/clientes").then((d) => setClientes(d.clientes || [])).catch(() => {});
  }, []);
  const todas = pl ? [...pl.nomira, ...pl.propias] : [];
  async function crear() {
    setOcupado(true); setError("");
    try {
      const c = await api.post("/contratos", { plantilla: elegida, cliente_id: cliente ? Number(cliente) : null });
      window.location.href = `/contratos/${c.id}`;
    } catch (e: any) { setError(e.message); setOcupado(false); }
  }
  return (
    <Modal titulo="Nuevo contrato" onCerrar={onCerrar} ancho="max-w-2xl">
      <Aviso>{error}</Aviso>
      <span className="etiqueta">1. Elija la plantilla</span>
      <div className="mb-4 grid gap-2 sm:grid-cols-2">
        {todas.map((p) => (
          <button key={p.clave} type="button" onClick={() => setElegida(p.clave)}
            className={`rounded-xl border p-3 text-left transition ${elegida === p.clave ? "border-turquesa bg-turquesa-50 ring-2 ring-turquesa" : "border-crema-300 bg-white hover:border-turquesa"}`}>
            <div className="font-semibold text-marino">{p.nombre}</div>
            <div className="mt-0.5 text-xs text-slate-600">{p.descripcion}</div>
          </button>))}
      </div>
      <label className="mb-4 block"><span className="etiqueta">2. Cliente (opcional, llena sus datos y guarda ahí el contrato firmado)</span>
        <select className="campo" value={cliente} onChange={(e) => setCliente(e.target.value)}>
          <option value="">— Sin cliente / lo escribo yo —</option>
          {clientes.map((c) => <option key={c.id} value={c.id}>{c.nombre}{c.email ? "" : " (sin correo)"}</option>)}
        </select>
      </label>
      {pl && <p className="mb-4 text-xs text-slate-500">Las plantillas son modelos revisados al {fecha(pl.revisado)}: léalas y adáptelas a cada asunto antes de enviarlas.</p>}
      <div className="flex justify-end gap-2">
        <button className="btn-sec" onClick={onCerrar}>Cancelar</button>
        <button className="btn-primario" disabled={ocupado || !pl} onClick={crear}>{ocupado ? "Creando…" : "Crear borrador"}</button>
      </div>
    </Modal>
  );
}
