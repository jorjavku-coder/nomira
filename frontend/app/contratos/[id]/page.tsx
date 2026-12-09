"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import FirmaPad from "@/components/FirmaPad";
import Shell, { useSesion } from "@/components/Shell";
import { Aviso, ConfirmarEliminar, Modal } from "@/components/ui";
import { api } from "@/lib/api";
import { ESTADO_CT, fechaHora } from "@/lib/contratos";

const LARGOS = ["asunto_descripcion", "honorarios", "servicios_incluidos", "gastos", "proposito"];
const ROL: Record<string, string> = { despacho: "Despacho", cliente: "Cliente", otro: "Otra parte" };

export default function Contrato() {
  const { id } = useParams<{ id: string }>();
  const sesion = useSesion();
  const editor = !!sesion && ["administrador", "analista"].includes(sesion.usuario.rol);
  const [c, setC] = useState<any>(null);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [ocupado, setOcupado] = useState("");
  const [cambios, setCambios] = useState(false);
  const [editarTexto, setEditarTexto] = useState(false);
  const [usuarios, setUsuarios] = useState<any[]>([]);
  const [confirmarEnvio, setConfirmarEnvio] = useState(false);
  const [enlaces, setEnlaces] = useState<any[] | null>(null);
  const [firmar, setFirmar] = useState(false);
  const [borrar, setBorrar] = useState(false);
  const [cancelar, setCancelar] = useState(false);
  const [comoPlantilla, setComoPlantilla] = useState(false);

  const cargar = useCallback(() => api.get(`/contratos/${id}`).then((d) => { setC(d); setCambios(false); }).catch((e) => setError(e.message)), [id]);
  useEffect(() => { cargar(); api.get("/usuarios").then((d) => setUsuarios(Array.isArray(d) ? d : d.usuarios || [])).catch(() => {}); }, [cargar]);

  async function accion<T>(texto: string, fn: () => Promise<T>): Promise<T | undefined> {
    setError(""); setOk(""); setOcupado(texto);
    try { return await fn(); } catch (e: any) { setError(e.message); } finally { setOcupado(""); }
  }
  const poner = (k: string, v: any) => { setC((x: any) => ({ ...x, [k]: v })); setCambios(true); };
  const ponerValor = (k: string, v: string) => { setC((x: any) => ({ ...x, valores: { ...x.valores, [k]: v } })); setCambios(true); };
  const ponerFirmante = (i: number, k: string, v: any) => {
    setC((x: any) => ({ ...x, firmantes: x.firmantes.map((f: any, j: number) => (j === i ? { ...f, [k]: v } : f)) })); setCambios(true);
  };
  async function guardar() {
    const d = await accion("Guardando…", () => api.patch(`/contratos/${id}`, {
      titulo: c.titulo, cuerpo: c.cuerpo, valores: c.valores, mensaje: c.mensaje || "",
      firmantes: c.firmantes.map((f: any) => ({ rol: f.rol, caracter: f.caracter, nombre: f.nombre, email: f.email || null,
        telefono: f.telefono || null, usuario_id: f.usuario_id, verificacion: f.verificacion === "sesion" ? "correo" : f.verificacion })),
    }));
    if (d) { setC(d); setCambios(false); }
    return d;
  }
  async function enviar() {
    setConfirmarEnvio(false);
    if (cambios && !(await guardar())) return;
    const r: any = await accion("Cerrando el texto y preparando los enlaces…", () => api.post(`/contratos/${id}/enviar`, {}));
    if (r) { setC(r.contrato); setEnlaces(r.enlaces); }
  }

  if (!c) return <Shell><Aviso>{error}</Aviso>{!error && <p className="text-sm text-slate-500">Cargando…</p>}</Shell>;
  const borrador = c.estado === "borrador" && editor;
  const miFirma = c.estado === "en_firma" && c.firmantes.find((f: any) => f.rol === "despacho" && f.usuario_id === sesion?.usuario.id && f.estado === "pendiente");

  return (
    <Shell>
      <Link href="/contratos" className="text-sm font-semibold text-turquesa-700">← Contratos</Link>
      <div className="mb-2 mt-1 flex flex-wrap items-center gap-3">
        {borrador ? <input className="campo max-w-xl text-xl font-bold text-marino" value={c.titulo} onChange={(e) => poner("titulo", e.target.value)} aria-label="Título" />
          : <h1 className="text-2xl font-extrabold text-marino sm:text-3xl">{c.titulo}</h1>}
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${ESTADO_CT[c.estado]}`}>{c.vencido ? "Enlaces vencidos" : c.estado_texto}</span>
        <span className="text-xs text-slate-500">{c.folio}{c.cliente ? ` · ${c.cliente}` : ""}</span>
      </div>
      <Aviso>{error}</Aviso>
      <Aviso tipo="ok">{ok}</Aviso>
      {ocupado && <Aviso tipo="info">{ocupado}</Aviso>}

      {borrador ? (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <div className="space-y-4">
            <section className="tarjeta p-4">
              <h2 className="mb-2 font-semibold text-marino">Datos del contrato</h2>
              {c.campos.length === 0 && <p className="text-sm text-slate-500">Este texto no tiene datos por llenar. Puede escribir {"{{dato}}"} en el texto para agregar uno.</p>}
              {c.campos.map((x: any) => (
                <label key={x.clave} className="mb-2 block"><span className="etiqueta">{x.etiqueta}</span>
                  {LARGOS.includes(x.clave)
                    ? <textarea className="campo min-h-[70px]" value={c.valores[x.clave] || ""} onChange={(e) => ponerValor(x.clave, e.target.value)} />
                    : <input className={`campo ${!(c.valores[x.clave] || "").trim() ? "border-amber-400" : ""}`} value={c.valores[x.clave] || ""} onChange={(e) => ponerValor(x.clave, e.target.value)} />}
                </label>))}
            </section>
            <Firmantes c={c} usuarios={usuarios} poner={ponerFirmante}
              agregar={() => { setC((x: any) => ({ ...x, firmantes: [...x.firmantes, { rol: "otro", caracter: "", nombre: "", email: "", telefono: "", verificacion: "correo" }] })); setCambios(true); }}
              quitar={(i) => { setC((x: any) => ({ ...x, firmantes: x.firmantes.filter((_: any, j: number) => j !== i) })); setCambios(true); }} />
            <section className="tarjeta p-4">
              <label className="block"><span className="etiqueta">Mensaje para el cliente (opcional, va en el correo)</span>
                <textarea className="campo min-h-[60px]" value={c.mensaje || ""} onChange={(e) => poner("mensaje", e.target.value)} placeholder="Le comparto el contrato que platicamos. Cualquier duda me llama." /></label>
            </section>
          </div>
          <div>
            <section className="tarjeta p-4 lg:sticky lg:top-4">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-semibold text-marino">{editarTexto ? "Texto del contrato" : "Vista previa"}</h2>
                <div className="flex flex-wrap gap-2">
                  <button className="btn-sec" onClick={() => setEditarTexto(!editarTexto)}>{editarTexto ? "Ver vista previa" : "✎ Editar texto"}</button>
                  <button className="btn-sec" onClick={async () => { if (cambios) await guardar(); accion("Preparando PDF…", () => api.descargar(`/contratos/${id}/pdf?tipo=borrador`, "borrador.pdf")); }}>PDF borrador</button>
                </div>
              </div>
              {editarTexto
                ? <><p className="mb-2 text-xs text-slate-500">Escriba {"{{dato}}"} entre llaves dobles donde quiera un dato a llenar; aparecerá en «Datos del contrato» al guardar.</p>
                  <textarea className="campo min-h-[60vh] font-mono text-[13px] leading-relaxed" value={c.cuerpo} onChange={(e) => poner("cuerpo", e.target.value)} /></>
                : <div className="max-h-[70vh] overflow-y-auto whitespace-pre-wrap rounded-lg bg-crema-50 p-4 font-serif text-[14px] leading-relaxed text-slate-800" data-prueba="vista">
                  {cambios ? renderLocal(c.cuerpo, c.valores, c.campos) : c.vista}</div>}
            </section>
          </div>
          <div className="sticky bottom-0 z-10 -mx-2 flex flex-wrap items-center gap-2 rounded-t-xl border-t border-crema-300 bg-white/95 px-3 py-3 backdrop-blur lg:col-span-2">
            <button className="btn-primario" disabled={!!ocupado} onClick={() => setConfirmarEnvio(true)}>Enviar a firma</button>
            <button className="btn-sec" disabled={!cambios || !!ocupado} onClick={guardar}>{cambios ? "Guardar cambios" : "Guardado ✓"}</button>
            <button className="btn-sec" onClick={() => setComoPlantilla(true)}>Guardar como plantilla</button>
            <button className="btn-peligro ml-auto" onClick={() => setBorrar(true)}>Borrar</button>
            {c.faltantes.length > 0 && !cambios && <span className="w-full text-xs text-amber-700">Faltan: {c.faltantes.join(", ")}.</span>}
          </div>
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <div className="space-y-4">
            <section className="tarjeta p-4">
              <h2 className="mb-2 font-semibold text-marino">Firmas</h2>
              {miFirma && <div className="mb-3 rounded-xl bg-turquesa-50 p-3 text-sm">Le falta firmar a usted. <button className="btn-turquesa ml-2" onClick={() => setFirmar(true)}>Firmar ahora</button></div>}
              <ul className="divide-y divide-crema-300">
                {c.firmantes.map((f: any) => (
                  <li key={f.id} className="py-2.5 text-sm">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div><b className="text-marino">{f.nombre}</b> <span className="text-slate-500">· {f.caracter || ROL[f.rol]}</span></div>
                      <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${f.estado === "firmado" ? "bg-emerald-100 text-emerald-800" : f.estado === "rechazado" ? "bg-red-100 text-red-800" : "bg-amber-100 text-amber-800"}`}>
                        {f.estado === "firmado" ? "Firmó ✓" : f.estado === "rechazado" ? "Rechazó" : "Pendiente"}</span>
                    </div>
                    <div className="text-xs text-slate-500">
                      {f.firmado_en ? `Firmó el ${fechaHora(f.firmado_en)}` : f.verificado_en ? `Comprobó su identidad el ${fechaHora(f.verificado_en)}` : f.abierto_en ? `Abrió el documento el ${fechaHora(f.abierto_en)}` : f.rol !== "despacho" && c.estado === "en_firma" ? "Aún no abre el enlace" : ""}
                      {f.motivo_rechazo && <div className="text-red-700">Motivo: {f.motivo_rechazo}</div>}
                    </div>
                    {editor && c.estado === "en_firma" && f.rol !== "despacho" && f.estado === "pendiente" && (
                      <div className="mt-1 flex flex-wrap gap-2">
                        <button className="text-xs font-semibold text-turquesa-700 underline" onClick={async () => {
                          const r = await accion("Generando enlace…", () => api.post(`/contratos/${id}/firmantes/${f.id}/enlace`, {}));
                          if (r) { setEnlaces([r]); cargar(); }
                        }}>Copiar o mandar el enlace</button>
                        {f.email && c.correo_configurado && <button className="text-xs font-semibold text-turquesa-700 underline" onClick={async () => {
                          const r: any = await accion("Enviando…", () => api.post(`/contratos/${id}/firmantes/${f.id}/enlace?enviar_correo=true`, {}));
                          if (r) { setOk(r.correo_enviado ? `Le enviamos un enlace nuevo a ${f.nombre}.` : "No se pudo enviar el correo; copie el enlace."); cargar(); }
                        }}>Reenviar por correo</button>}
                      </div>)}
                  </li>))}
              </ul>
            </section>
            <section className="tarjeta flex flex-wrap gap-2 p-4">
              {c.pdf_final && <button className="btn-primario" onClick={() => accion("Descargando…", () => api.descargar(`/contratos/${id}/pdf?tipo=final`, `${c.folio}.pdf`))}>⬇ PDF firmado con constancia</button>}
              <button className="btn-sec" onClick={() => accion("Descargando…", () => api.descargar(`/contratos/${id}/pdf?tipo=original`, `${c.folio}-para-firma.pdf`))}>PDF para firma</button>
              {editor && <button className="btn-sec" onClick={async () => { const d: any = await accion("Duplicando…", () => api.post(`/contratos/${id}/duplicar`, {})); if (d) window.location.href = `/contratos/${d.id}`; }}>Duplicar para corregir</button>}
              {editor && c.estado === "en_firma" && <button className="btn-peligro" onClick={() => setCancelar(true)}>Cancelar firma</button>}
            </section>
            <section className="tarjeta p-4">
              <h2 className="mb-2 font-semibold text-marino">Bitácora</h2>
              <ol className="space-y-1 text-xs text-slate-600 [overflow-wrap:anywhere]">{c.eventos.map((e: any, i: number) => <li key={i}><b>{fechaHora(e.en)}</b> — {e.detalle}</li>)}</ol>
              <p className="mt-3 break-all text-[11px] text-slate-400">Huella SHA-256 del texto: {c.sha256}</p>
            </section>
          </div>
          <section className="tarjeta p-4">
            <h2 className="mb-2 font-semibold text-marino">Texto firmado</h2>
            <div className="max-h-[75vh] overflow-y-auto whitespace-pre-wrap rounded-lg bg-crema-50 p-4 font-serif text-[14px] leading-relaxed text-slate-800">{c.vista}</div>
          </section>
        </div>
      )}

      {confirmarEnvio && (
        <Modal titulo="¿Enviar a firma?" onCerrar={() => setConfirmarEnvio(false)}>
          <p className="mb-2 text-sm">Al enviarlo, <b>el texto se cierra y ya no se puede cambiar</b>: Nomira guarda su huella digital para demostrar qué se firmó.</p>
          <ul className="mb-3 list-disc pl-5 text-sm text-slate-600">
            {c.firmantes.filter((f: any) => f.rol !== "despacho").map((f: any, i: number) => (
              <li key={i}>{f.nombre || "(sin nombre)"}: {f.verificacion === "despacho" ? "usted le dará el enlace y le dictará el código"
                : f.email ? (c.correo_configurado ? `le llega el enlace a ${f.email}` : `copie el enlace y mándeselo (el correo de Nomira aún no está configurado)`) : "falta su correo"}</li>))}
          </ul>
          <p className="mb-3 text-xs text-slate-500">Es firma electrónica simple con constancia. No la use para actos que la ley exige ante notario o con firma autógrafa ratificada.</p>
          <div className="flex justify-end gap-2"><button className="btn-sec" onClick={() => setConfirmarEnvio(false)}>Revisar otra vez</button><button className="btn-primario" onClick={enviar}>Sí, enviar a firma</button></div>
        </Modal>)}
      {enlaces && <Enlaces enlaces={enlaces} titulo={c.titulo} onCerrar={() => { setEnlaces(null); cargar(); }} />}
      {firmar && <Firmar sha256={c.sha256} nombre={sesion?.usuario.nombre || ""} onCerrar={() => setFirmar(false)}
        onFirmar={async (d) => { const r: any = await accion("Firmando…", () => api.post(`/contratos/${id}/firmar`, d)); if (r) { setC(r); setFirmar(false); setOk("Su firma quedó registrada."); } }} />}
      {borrar && <ConfirmarEliminar titulo="¿Borrar este borrador?" onCerrar={() => setBorrar(false)}
        onConfirmar={async () => { await api.borrar(`/contratos/${id}`); window.location.href = "/contratos"; }}>Se borra el borrador. No se puede deshacer.</ConfirmarEliminar>}
      {cancelar && <ConfirmarEliminar titulo="¿Cancelar la firma?" boton="Cancelar firma" onCerrar={() => setCancelar(false)}
        onConfirmar={async () => { const r = await accion("Cancelando…", () => api.post(`/contratos/${id}/cancelar`, {})); if (r) setC(r); setCancelar(false); }}>
        Los enlaces dejan de servir y nadie más podrá firmar. Las firmas que ya hay quedan en la bitácora.</ConfirmarEliminar>}
      {comoPlantilla && <ComoPlantilla cuerpo={c.cuerpo} nombre={c.titulo} onCerrar={() => setComoPlantilla(false)} onListo={() => { setComoPlantilla(false); setOk("Plantilla guardada. Aparecerá al crear un contrato nuevo."); }} />}
    </Shell>
  );
}

function renderLocal(cuerpo: string, valores: Record<string, string>, campos: any[]) {
  const et: Record<string, string> = Object.fromEntries(campos.map((x: any) => [x.clave, x.etiqueta]));
  return (cuerpo || "").replace(/\{\{\s*([a-z0-9_]{1,40})\s*\}\}/g, (_, k) => (valores[k] || "").trim() || `[${et[k] || k}]`);
}

function Firmantes({ c, usuarios, poner, agregar, quitar }: { c: any; usuarios: any[]; poner: (i: number, k: string, v: any) => void; agregar: () => void; quitar: (i: number) => void }) {
  return (
    <section className="tarjeta p-4">
      <h2 className="mb-2 font-semibold text-marino">Quién firma</h2>
      {c.firmantes.map((f: any, i: number) => (
        <div key={i} className="mb-3 rounded-xl border border-crema-300 p-3">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <select className="campo w-auto" value={f.rol} onChange={(e) => poner(i, "rol", e.target.value)} aria-label="Tipo de firmante">
              <option value="despacho">Despacho</option><option value="cliente">Cliente</option><option value="otro">Otra parte / testigo</option></select>
            <input className="campo grow" value={f.caracter || ""} onChange={(e) => poner(i, "caracter", e.target.value)} placeholder="Carácter: El prestador, El cliente…" aria-label="Carácter" />
            <button className="text-xs text-red-700 underline" onClick={() => quitar(i)}>Quitar</button>
          </div>
          {f.rol === "despacho" ? (
            usuarios.length > 1
              ? <select className="campo" value={f.usuario_id || ""} onChange={(e) => { const x = usuarios.find((u) => u.id === Number(e.target.value)); poner(i, "usuario_id", x?.id); if (x) poner(i, "nombre", x.nombre); }}>
                {usuarios.filter((u) => u.activo !== false).map((u) => <option key={u.id} value={u.id}>{u.nombre} ({u.email})</option>)}</select>
              : <p className="text-sm">{f.nombre} <span className="text-xs text-slate-500">firma dentro de Nomira con su sesión</span></p>
          ) : (
            <div className="grid gap-2 sm:grid-cols-2">
              <input className="campo sm:col-span-2" value={f.nombre} onChange={(e) => poner(i, "nombre", e.target.value)} placeholder="Nombre completo" aria-label="Nombre del firmante" />
              <input className="campo" type="email" value={f.email || ""} onChange={(e) => poner(i, "email", e.target.value)} placeholder="Correo" aria-label="Correo del firmante" />
              <input className="campo" value={f.telefono || ""} onChange={(e) => poner(i, "telefono", e.target.value)} placeholder="Celular (para WhatsApp)" aria-label="Celular del firmante" />
              <select className="campo sm:col-span-2" value={f.verificacion === "despacho" ? "despacho" : "correo"} onChange={(e) => poner(i, "verificacion", e.target.value)} aria-label="Cómo comprueba su identidad">
                <option value="correo">Comprueba su identidad con un código que le llega a su correo (recomendado)</option>
                <option value="despacho">No tiene correo: el despacho le dicta un código por teléfono</option>
              </select>
            </div>)}
        </div>))}
      <button className="btn-sec" onClick={agregar} disabled={c.firmantes.length >= 8}>+ Agregar firmante</button>
    </section>
  );
}

function Enlaces({ enlaces, titulo, onCerrar }: { enlaces: any[]; titulo: string; onCerrar: () => void }) {
  const [copiado, setCopiado] = useState<number | null>(null);
  return (
    <Modal titulo="Enlaces para firmar" onCerrar={onCerrar} ancho="max-w-xl">
      <p className="mb-3 text-sm text-slate-600">Cada enlace es personal. Por seguridad no lo volveremos a mostrar; si lo pierde, genere uno nuevo (el anterior deja de servir).</p>
      {enlaces.map((e) => {
        const msj = `Hola ${e.nombre.split(" ")[0]}, le comparto el contrato «${titulo}» para que lo revise y lo firme desde su celular: ${e.enlace}`;
        const tel = (e.telefono || "").replace(/\D/g, "");
        return (
          <div key={e.firmante_id} className="mb-3 rounded-xl border border-crema-300 p-3 text-sm">
            <div className="mb-1 font-semibold text-marino">{e.nombre}</div>
            {e.correo_enviado && <p className="mb-1 text-emerald-700">✓ Le enviamos el enlace por correo.</p>}
            <input readOnly className="campo mb-2 text-xs" value={e.enlace} onFocus={(x) => x.target.select()} aria-label={`Enlace de ${e.nombre}`} />
            <div className="flex flex-wrap gap-2">
              <button className="btn-sec" onClick={() => { navigator.clipboard?.writeText(msj); setCopiado(e.firmante_id); }}>{copiado === e.firmante_id ? "Copiado ✓" : "Copiar mensaje"}</button>
              <a className="btn-turquesa" target="_blank" rel="noopener noreferrer"
                href={`https://wa.me/${tel ? (tel.length === 10 ? "52" + tel : tel) : ""}?text=${encodeURIComponent(msj)}`}>Mandar por WhatsApp</a>
            </div>
            {e.codigo && <div className="mt-3 rounded-lg bg-amber-50 p-2 text-amber-900">
              Código de firma: <b className="font-mono text-lg tracking-widest">{e.codigo}</b><br />
              <span className="text-xs">Díctelo por teléfono o en persona, <b>no</b> en el mismo mensaje que el enlace: así comprobamos que quien firma es {e.nombre.split(" ")[0]}.</span></div>}
          </div>);
      })}
      <div className="text-right"><button className="btn-primario" onClick={onCerrar}>Listo</button></div>
    </Modal>
  );
}

function Firmar({ sha256, nombre, onFirmar, onCerrar, cargando }: { sha256: string; nombre: string; onFirmar: (d: any) => void; onCerrar: () => void; cargando?: boolean }) {
  const [png, setPng] = useState<string | null>(null);
  const [escrito, setEscrito] = useState(nombre);
  const [acepto, setAcepto] = useState(false);
  return (
    <Modal titulo="Firmar" onCerrar={onCerrar}>
      <FirmaPad onCambio={setPng} />
      <label className="mt-3 block"><span className="etiqueta">Nombre completo</span>
        <input className="campo" value={escrito} onChange={(e) => setEscrito(e.target.value)} autoComplete="name" /></label>
      <label className="mt-3 flex items-start gap-2 text-sm">
        <input type="checkbox" className="mt-1" checked={acepto} onChange={(e) => setAcepto(e.target.checked)} />
        <span>Leí el documento, estoy de acuerdo con su contenido y acepto firmarlo por medios electrónicos.</span></label>
      <div className="mt-4 flex justify-end gap-2">
        <button className="btn-sec" onClick={onCerrar}>Cancelar</button>
        <button className="btn-primario" disabled={!png || !acepto || escrito.trim().length < 5 || cargando}
          onClick={() => onFirmar({ nombre_escrito: escrito, firma_png: png, acepto, sha256 })}>Firmar</button>
      </div>
    </Modal>
  );
}

function ComoPlantilla({ cuerpo, nombre, onCerrar, onListo }: { cuerpo: string; nombre: string; onCerrar: () => void; onListo: () => void }) {
  const [n, setN] = useState(nombre);
  const [error, setError] = useState("");
  return (
    <Modal titulo="Guardar como plantilla del despacho" onCerrar={onCerrar}>
      <Aviso>{error}</Aviso>
      <p className="mb-2 text-sm text-slate-600">Se guarda el texto con sus {"{{datos}}"} sin llenar, para usarlo en otros contratos.</p>
      <label className="block"><span className="etiqueta">Nombre</span><input className="campo" value={n} onChange={(e) => setN(e.target.value)} /></label>
      <div className="mt-4 flex justify-end gap-2"><button className="btn-sec" onClick={onCerrar}>Cancelar</button>
        <button className="btn-primario" onClick={() => api.post("/contratos/plantillas", { nombre: n, cuerpo }).then(onListo).catch((e) => setError(e.message))}>Guardar</button></div>
    </Modal>
  );
}
