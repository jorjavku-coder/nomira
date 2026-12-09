"use client";
import { useCallback, useEffect, useState } from "react";
import FirmaPad from "@/components/FirmaPad";
import Logo from "@/components/Logo";

/** Firma de un contrato por enlace. El enlace llega como /firmar#token: el fragmento no viaja al servidor; se quita de
 *  la barra y se manda en un encabezado. Tras comprobar el código, la sesión de firma también va en un encabezado. */
const CLAVE = "nomira_firma";
const fechaLarga = (iso?: string | null) => (iso ? new Date(iso).toLocaleDateString("es-MX", { day: "numeric", month: "long", year: "numeric" }) : "");

async function llamar(ruta: string, token: string, sesion: string | null, init: RequestInit = {}) {
  const h = new Headers(init.headers);
  h.set("X-Enlace", token);
  if (sesion) h.set("X-Sesion-Firma", sesion);
  if (init.body && typeof init.body === "string") h.set("Content-Type", "application/json");
  const r = await fetch(`/api/firma${ruta}`, { ...init, method: "POST", headers: h, cache: "no-store" });
  if (ruta === "/pdf" && r.ok) return r.blob();
  let d: any = null;
  try { d = await r.json(); } catch {}
  if (!r.ok) throw new Error(typeof d?.detail === "string" ? d.detail : "No se pudo completar. Intente de nuevo.");
  return d;
}

export default function FirmarContrato() {
  const [token, setToken] = useState<string | null>(null);
  const [sesion, setSesion] = useState<string | null>(null);
  const [info, setInfo] = useState<any>(null);
  const [fatal, setFatal] = useState("");
  const [error, setError] = useState("");
  const [paso, setPaso] = useState<"leer" | "codigo" | "firmar" | "listo" | "rechazado">("leer");
  const [aviso, setAviso] = useState("");
  const [codigo, setCodigo] = useState("");
  const [png, setPng] = useState<string | null>(null);
  const [nombre, setNombre] = useState("");
  const [acepto, setAcepto] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const [resultado, setResultado] = useState<any>(null);
  const [rechazar, setRechazar] = useState(false);
  const [motivo, setMotivo] = useState("");

  useEffect(() => {
    const h = window.location.hash.slice(1);
    if (h) { sessionStorage.setItem(CLAVE, h); sessionStorage.removeItem(CLAVE + "_s"); history.replaceState(null, "", window.location.pathname); }
    const t = sessionStorage.getItem(CLAVE);
    if (!t) setFatal("Abra esta página desde el enlace que le compartió el despacho.");
    setToken(t); setSesion(sessionStorage.getItem(CLAVE + "_s"));
  }, []);
  const cargar = useCallback(async () => {
    if (!token) return;
    try {
      const d = await llamar("/estado", token, sesion);
      setInfo(d); setNombre((n) => n || d.nombre);
      if (d.mi_estado === "firmado") setPaso("listo");
      else if (d.verificado) setPaso((p) => (p === "leer" || p === "codigo" ? "firmar" : p));
    } catch (e: any) { setFatal(e.message); }
  }, [token, sesion]);
  useEffect(() => { cargar(); }, [cargar]);

  async function hacer(fn: () => Promise<void>) {
    setError(""); setOcupado(true);
    try { await fn(); } catch (e: any) { setError(e.message); } finally { setOcupado(false); }
  }
  const pedirCodigo = () => hacer(async () => {
    const r = await llamar("/codigo", token!, null);
    setAviso(r.medio === "despacho" ? "Escriba el código de 6 dígitos que le dio el despacho por teléfono o en persona."
      : `Le enviamos un código de 6 dígitos a ${r.email}. Revise también su carpeta de spam.`);
    setPaso("codigo");
  });
  const verificar = () => hacer(async () => {
    const r = await llamar("/verificar", token!, null, { body: JSON.stringify({ codigo }) });
    sessionStorage.setItem(CLAVE + "_s", r.sesion); setSesion(r.sesion); setPaso("firmar");
  });
  const firmar = () => hacer(async () => {
    const r = await llamar("/firmar", token!, sesion, { body: JSON.stringify({ nombre_escrito: nombre, firma_png: png, acepto, sha256: info.sha256 }) });
    setResultado(r); setPaso("listo"); sessionStorage.removeItem(CLAVE + "_s");
  });
  const enviarRechazo = () => hacer(async () => {
    await llamar("/rechazar", token!, sesion, { body: JSON.stringify({ motivo }) });
    setPaso("rechazado"); setRechazar(false); sessionStorage.removeItem(CLAVE + "_s");
  });
  const descargar = () => hacer(async () => {
    const b = await llamar("/pdf", token!, sesion);
    const u = URL.createObjectURL(b); const a = document.createElement("a");
    a.href = u; a.download = `${info.folio}.pdf`; a.click(); setTimeout(() => URL.revokeObjectURL(u), 5000);
  });

  return (
    <main className="min-h-screen bg-crema">
      <header className="bg-marino-900 px-5 py-4"><div className="mx-auto flex max-w-2xl items-center justify-between gap-4">
        <Logo oscuro />{info && <span className="text-right text-sm font-semibold text-white">{info.despacho}</span>}</div></header>
      <div className="h-1 bg-turquesa" />
      <div className="mx-auto max-w-2xl space-y-4 px-4 py-6">
        {fatal ? <section className="tarjeta p-8 text-center"><h1 className="text-2xl font-extrabold text-marino">No es posible abrir el documento</h1><p className="mt-2 text-slate-600">{fatal}</p></section>
          : !info ? <p className="text-center text-slate-500" role="status">Cargando…</p>
          : paso === "listo" ? (
            <section className="tarjeta p-8 text-center">
              <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-full bg-emerald-100 text-3xl text-emerald-700">✓</div>
              <h1 className="text-2xl font-extrabold text-marino">¡Listo! Su firma quedó registrada</h1>
              <p className="mt-2 text-slate-600">{resultado?.completo
                ? (resultado.correo ? "Ya firmaron todas las partes. Le enviamos a su correo el PDF con todas las firmas y la constancia." : "Ya firmaron todas las partes. Pida al despacho su copia en PDF.")
                : `Cuando firmen ${resultado?.pendientes?.join(", ") || "las demás partes"}, ${resultado?.correo ? "le llegará a su correo" : "el despacho le dará"} el PDF con todas las firmas.`}</p>
              <p className="mt-4 text-xs text-slate-400">Puede cerrar esta página.</p>
            </section>)
          : paso === "rechazado" ? (
            <section className="tarjeta p-8 text-center"><h1 className="text-2xl font-extrabold text-marino">Avisamos al despacho</h1>
              <p className="mt-2 text-slate-600">No firmó el documento. {info.despacho} se pondrá en contacto con usted.</p></section>)
          : <>
            <section className="tarjeta p-5">
              <p className="text-sm text-slate-500">Hola, {info.nombre}</p>
              <h1 className="text-2xl font-extrabold text-marino">{info.titulo}</h1>
              <p className="text-sm text-slate-600">{info.despacho} le envía este documento para firma.{info.vence_en && <> El enlace vence el {fechaLarga(info.vence_en)}.</>}</p>
              <ol className="mt-3 grid grid-cols-3 gap-2 text-center text-xs font-semibold">
                {[["leer", "1. Leer"], ["codigo", "2. Código"], ["firmar", "3. Firmar"]].map(([k, t], i) => {
                  const n = ["leer", "codigo", "firmar"].indexOf(paso);
                  return <li key={k} className={`rounded-lg px-2 py-1.5 ${i < n ? "bg-emerald-100 text-emerald-800" : i === n ? "bg-turquesa text-white" : "bg-crema-200 text-slate-500"}`}>{t}</li>;
                })}
              </ol>
            </section>
            {error && <div className="rounded-xl bg-red-50 p-3 text-sm text-red-800" role="alert">{error}</div>}
            <section className="tarjeta p-5">
              <div className="mb-2 flex items-center justify-between gap-2"><h2 className="font-semibold text-marino">Documento</h2>
                <button className="text-xs font-semibold text-turquesa-700 underline" onClick={descargar} disabled={ocupado}>Descargar PDF</button></div>
              <div className={`${paso === "leer" ? "max-h-[60vh]" : "max-h-48"} overflow-y-auto whitespace-pre-wrap rounded-lg bg-crema-50 p-4 font-serif text-[15px] leading-relaxed text-slate-800`} data-prueba="texto">{info.texto}</div>
              <p className="mt-2 text-xs text-slate-500">Firman: {info.firmantes.map((f: any) => `${f.nombre}${f.firmado ? " ✓" : ""}`).join(" · ")}</p>
            </section>
            {paso === "leer" && <section className="tarjeta p-5">
              <p className="mb-3 text-sm text-slate-700">Cuando termine de leerlo, compruebe que es usted para poder firmar.</p>
              <button className="btn-primario w-full py-3 text-base" onClick={pedirCodigo} disabled={ocupado}>{ocupado ? "Un momento…" : info.verificacion === "despacho" ? "Ya lo leí, tengo mi código" : "Ya lo leí, envíenme mi código"}</button>
              <button className="mt-3 w-full text-sm text-slate-500 underline" onClick={() => { setRechazar(true); pedirCodigo(); }} disabled={ocupado}>No estoy de acuerdo con algo</button>
            </section>}
            {paso === "codigo" && <section className="tarjeta p-5">
              <p className="mb-3 text-sm text-slate-700">{aviso}</p>
              <input className="campo text-center font-mono text-2xl tracking-[0.5em]" inputMode="numeric" autoComplete="one-time-code" maxLength={6}
                value={codigo} onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ""))} aria-label="Código de 6 dígitos" autoFocus />
              <button className="btn-primario mt-3 w-full py-3 text-base" disabled={codigo.length !== 6 || ocupado} onClick={verificar}>Comprobar</button>
              {info.verificacion !== "despacho" && <button className="mt-3 w-full text-sm text-turquesa-700 underline" onClick={pedirCodigo} disabled={ocupado}>Enviarme otro código</button>}
            </section>}
            {paso === "firmar" && <section className="tarjeta p-5">
              <h2 className="mb-2 font-semibold text-marino">Su firma</h2>
              <FirmaPad onCambio={setPng} />
              <label className="mt-3 block"><span className="etiqueta">Nombre completo</span>
                <input className="campo" value={nombre} onChange={(e) => setNombre(e.target.value)} autoComplete="name" /></label>
              <label className="mt-3 flex items-start gap-2 text-sm">
                <input type="checkbox" className="mt-1 h-5 w-5" checked={acepto} onChange={(e) => setAcepto(e.target.checked)} />
                <span>Leí el documento, estoy de acuerdo con su contenido y acepto firmarlo por medios electrónicos.</span></label>
              <button className="btn-primario mt-4 w-full py-3 text-base" disabled={!png || !acepto || nombre.trim().length < 5 || ocupado} onClick={firmar}>{ocupado ? "Firmando…" : "Firmar documento"}</button>
              <button className="mt-3 w-full text-sm text-slate-500 underline" onClick={() => setRechazar(true)}>No estoy de acuerdo, no quiero firmar</button>
              {rechazar && <div className="mt-3 rounded-xl border border-crema-300 p-3">
                <label className="block"><span className="etiqueta">¿Qué le gustaría cambiar? (el despacho lo verá)</span>
                  <textarea className="campo min-h-[70px]" value={motivo} onChange={(e) => setMotivo(e.target.value)} /></label>
                <div className="mt-2 flex gap-2"><button className="btn-sec" onClick={() => setRechazar(false)}>Volver</button>
                  <button className="btn-peligro" onClick={enviarRechazo} disabled={ocupado}>No firmar y avisar al despacho</button></div>
              </div>}
            </section>}
            <p className="px-2 text-center text-xs text-slate-500">Firma electrónica con constancia: se registra el texto exacto que firma (huella {info.sha256?.slice(0, 12)}…), la fecha, la hora y desde dónde firma. Folio {info.folio}.</p>
          </>}
      </div>
    </main>
  );
}
