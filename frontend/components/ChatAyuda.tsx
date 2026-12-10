"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Fragment, useEffect, useRef, useState } from "react";
import { AvisoCorto } from "@/components/legal";
import { CONTRATAR, DEMO, FUNDADOR, TEXTO_CONTRATAR, TEXTO_DEMO } from "@/lib/cta";

/** Páginas públicas donde aparece el chat (nunca dentro del sistema de los despachos). */
const PUBLICAS = ["/precios", "/guias", "/novedades-legales", "/calculadora-finiquito", "/calculadora-jornada", "/mi-pension", "/conector-claude", "/descargar", "/contacto", "/aliados", "/invita"];
const SALUDO = "Hola, soy el asistente de Nomira. Le ayudo con precios, planes, especialidades o cómo funciona el sistema. ¿Qué le gustaría saber?";
const SUGERENCIAS = ["¿Cuánto cuesta?", "¿Qué incluye cada plan?", "¿Sirve para despachos laborales?", "¿Quién ve mis expedientes?"];

/** Petición pública sin sesión (el ayudante general manda a /login a quien no ha iniciado sesión). */
async function publico<T = any>(ruta: string, cuerpo: unknown): Promise<T> {
  const r = await fetch(`/api${ruta}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo), cache: "no-store" });
  const j = await r.json().catch(() => null);
  if (!r.ok) {
    const d = j?.detail;
    throw new Error(typeof d === "string" ? d : Array.isArray(d) ? "Revise los datos: " + d.map((x: any) => (x.loc || []).slice(-1)[0]).join(", ") : "No se pudo completar. Intente de nuevo.");
  }
  return j as T;
}

type Msg = { rol: "usuario" | "asistente"; texto: string };

/** Muestra **negritas** como negritas y convierte «nomirasoft.com/precios» en un enlace dentro del sitio. */
function ConEnlaces({ texto }: { texto: string }) {
  const trozos = texto.split(/\*\*([^*]+)\*\*/g);
  return <>{trozos.map((t, i) => (i % 2 ? <b key={i} className="font-semibold text-marino"><Enlaces texto={t} /></b> : <Enlaces key={i} texto={t.replace(/\*\*/g, "")} />))}</>;
}

function Enlaces({ texto }: { texto: string }) {
  const partes = texto.split(/((?:https?:\/\/)?(?:www\.)?nomirasoft\.com(?:\/[\w\-/]*)?)/g);
  return <>{partes.map((p, i) => {
    const m = p.match(/nomirasoft\.com(\/[\w\-/]*)?/);
    if (!m) return <Fragment key={i}>{p}</Fragment>;
    const ruta = (m[1] || "/").replace(/[.\-/]+$/, "") || "/";
    return <Link key={i} href={ruta} className="font-semibold text-turquesa-700 underline">{p.replace(/^https?:\/\//, "")}</Link>;
  })}</>;
}

export default function ChatAyuda() {
  const ruta = usePathname() || "/";
  const visible = (ruta === "/" || PUBLICAS.some((p) => ruta === p || ruta.startsWith(p + "/"))) && !ruta.startsWith("/mi-pension/app");
  const [abierto, setAbierto] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([{ rol: "asistente", texto: SALUDO }]);
  const [texto, setTexto] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [contacto, setContacto] = useState(false);
  const fin = useRef<HTMLDivElement>(null);
  useEffect(() => { fin.current?.scrollIntoView({ block: "end" }); }, [msgs, ocupado, contacto]);
  useEffect(() => {
    if (!abierto) return;
    const tecla = (e: KeyboardEvent) => e.key === "Escape" && setAbierto(false);
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [abierto]);
  if (!visible) return null;

  async function enviar(t: string) {
    const pregunta = t.trim();
    if (!pregunta || ocupado) return;
    const nuevos: Msg[] = [...msgs, { rol: "usuario", texto: pregunta.slice(0, 800) }];
    setMsgs(nuevos); setTexto(""); setOcupado(true);
    try {
      const r = await publico<{ respuesta: string }>("/chat-ayuda", { mensajes: nuevos.slice(-16), pagina: ruta });
      setMsgs([...nuevos, { rol: "asistente", texto: r.respuesta }]);
    } catch (e: any) {
      setMsgs([...nuevos, { rol: "asistente", texto: e?.message || "No pude responder en este momento. Puede pedir que un asesor le escriba con el botón de abajo." }]);
    }
    setOcupado(false);
  }

  const preguntas = msgs.filter((m) => m.rol === "usuario").map((m) => m.texto);

  return (
    <>
      {!abierto && (
        <button onClick={() => setAbierto(true)} aria-label="Abrir el chat de ayuda de Nomira"
          className="fixed bottom-4 right-4 z-40 flex items-center gap-2 rounded-full bg-marino px-4 py-3 text-sm font-bold text-white shadow-xl ring-1 ring-white/20 transition hover:bg-marino-800 sm:bottom-6 sm:right-6">
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12Z" /></svg>
          ¿Dudas? Pregúntame
        </button>
      )}
      {abierto && (
        <section role="dialog" aria-label="Chat de ayuda de Nomira"
          className="fixed inset-x-2 bottom-2 z-50 flex max-h-[85vh] flex-col overflow-hidden rounded-3xl bg-white shadow-2xl ring-1 ring-marino/15 sm:inset-x-auto sm:bottom-6 sm:right-6 sm:w-[380px]">
          <header className="flex items-center justify-between bg-gradient-to-r from-marino-900 to-marino px-4 py-3 text-white">
            <div><p className="font-marca text-base font-extrabold">Ayuda de Nomira</p><p className="text-xs text-white/70">Asistente automático · responde al momento</p></div>
            <button onClick={() => setAbierto(false)} aria-label="Cerrar el chat" className="rounded-full p-1.5 text-white/80 hover:bg-white/10 hover:text-white">
              <svg viewBox="0 0 20 20" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden><path d="M5 5l10 10M15 5L5 15" /></svg>
            </button>
          </header>
          <div className="flex-1 space-y-3 overflow-y-auto bg-crema/40 p-4" aria-live="polite">
            {msgs.map((m, i) => (
              <div key={i} className={m.rol === "usuario" ? "flex justify-end" : "flex justify-start"}>
                <p className={`max-w-[85%] whitespace-pre-line rounded-2xl px-3 py-2 text-sm leading-relaxed ${m.rol === "usuario" ? "bg-turquesa text-marino-900" : "bg-white text-slate-700 ring-1 ring-crema-300"}`}>
                  {m.rol === "asistente" ? <ConEnlaces texto={m.texto} /> : m.texto}
                </p>
              </div>
            ))}
            {msgs.length === 1 && (
              <div className="flex flex-wrap gap-2">
                {SUGERENCIAS.map((s) => <button key={s} onClick={() => enviar(s)} className="rounded-full border border-turquesa/40 bg-white px-3 py-1.5 text-xs font-semibold text-marino hover:bg-turquesa-50">{s}</button>)}
              </div>
            )}
            {ocupado && <p className="text-xs text-slate-500">Escribiendo…</p>}
            {contacto && <FormContacto preguntas={preguntas} onListo={(t) => { setContacto(false); setMsgs((x) => [...x, { rol: "asistente", texto: t }]); }} onCancelar={() => setContacto(false)} />}
            <div ref={fin} />
          </div>
          {!contacto && (
            <div className="border-t border-crema-300 p-3">
              <form onSubmit={(e) => { e.preventDefault(); enviar(texto); }} className="flex gap-2">
                <input className="campo flex-1" value={texto} maxLength={800} onChange={(e) => setTexto(e.target.value)} placeholder="Escriba su pregunta…" aria-label="Su pregunta" />
                <button className="btn-turquesa px-4" disabled={ocupado || !texto.trim()}>Enviar</button>
              </form>
              <div className="mt-2 flex items-center justify-between gap-2 text-xs">
                <button onClick={() => setContacto(true)} className="font-semibold text-turquesa-700 underline">Que me contacte un asesor</button>
                <Link href={DEMO} className="font-semibold text-marino underline">{TEXTO_DEMO}</Link>
              </div>
              <p className="mt-2 text-[11px] leading-snug text-slate-400">Respuestas automáticas sobre Nomira; no es asesoría legal. No comparta datos de su caso. La conversación no se guarda.</p>
            </div>
          )}
        </section>
      )}
    </>
  );
}

function FormContacto({ preguntas, onListo, onCancelar }: { preguntas: string[]; onListo: (t: string) => void; onCancelar: () => void }) {
  const [f, setF] = useState({ nombre: "", empresa: "", email: "", telefono: "", acepta: false, sitio_web: "" });
  const [aviso, setAviso] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);
  const cambiar = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });
  async function enviar(e: React.FormEvent) {
    e.preventDefault(); setError(""); setEnviando(true);
    const mensaje = ("Llegó desde el chat de ayuda del sitio." + (preguntas.length ? " Preguntó: " + preguntas.join(" | ") : "")).slice(0, 2000);
    try {
      await publico("/solicitudes", { tipo: "informes", nombre: f.nombre, empresa: f.empresa || null, email: f.email, telefono: f.telefono || null,
        mensaje, acepta_contacto: f.acepta, sitio_web: f.sitio_web, aviso_version_id: aviso });
      onListo("Listo, recibimos sus datos. Un asesor de Nomira le escribirá a la brevedad. Mientras tanto, puede ver los planes en nomirasoft.com/precios.");
    } catch (err: any) { setError(err.message); }
    setEnviando(false);
  }
  return (
    <form onSubmit={enviar} className="space-y-2 rounded-2xl bg-white p-3 ring-1 ring-crema-300">
      <p className="text-sm font-bold text-marino">Déjenos sus datos y le escribimos</p>
      <input className="campo" required minLength={2} maxLength={200} placeholder="Nombre" autoComplete="name" value={f.nombre} onChange={cambiar("nombre")} />
      <input className="campo" maxLength={200} placeholder="Despacho (opcional)" autoComplete="organization" value={f.empresa} onChange={cambiar("empresa")} />
      <input className="campo" type="email" required maxLength={254} placeholder="Correo" autoComplete="email" value={f.email} onChange={cambiar("email")} />
      <input className="campo" type="tel" maxLength={25} placeholder="Teléfono (opcional)" autoComplete="tel" value={f.telefono} onChange={cambiar("telefono")} />
      <div className="hidden" aria-hidden="true"><input tabIndex={-1} autoComplete="off" value={f.sitio_web} onChange={cambiar("sitio_web")} /></div>
      <AvisoCorto onVersion={(id) => setAviso(id)} />
      <label className="flex items-start gap-2 text-xs text-slate-600"><input type="checkbox" className="mt-0.5" required checked={f.acepta} onChange={(e) => setF({ ...f, acepta: e.target.checked })} />
        <span>Acepto que se usen estos datos para contactarme sobre mi solicitud.</span></label>
      {error && <p className="text-xs font-semibold text-red-700" role="alert">{error}</p>}
      <div className="flex gap-2">
        <button className="btn-turquesa flex-1" disabled={enviando}>{enviando ? "Enviando…" : "Enviar"}</button>
        <button type="button" className="btn-sec" onClick={onCancelar}>Cancelar</button>
      </div>
    </form>
  );
}
