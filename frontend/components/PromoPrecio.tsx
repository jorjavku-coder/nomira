"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { CONTRATAR, DEMO, FUNDADOR, TEXTO_CONTRATAR, TEXTO_DEMO } from "@/lib/cta";

const LLAVE = "nomira_promo_precio";
const DIAS_SIN_REPETIR = 7;
const pesos = (n: number) => "$" + n.toLocaleString("es-MX", { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 });

/** Ventana discreta «Nomira desde $X al mes» con el precio más bajo vigente (lo lee del catálogo público).
 *  Sale una sola vez cada 7 días, después de unos segundos o al bajar por la página; se cierra con «×» o Esc. */
export default function PromoPrecio() {
  const [datos, setDatos] = useState<{ desde: number; anual: number | null; pct: number } | null>(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    try {
      const ultima = Number(localStorage.getItem(LLAVE) || 0);
      if (Date.now() - ultima < DIAS_SIN_REPETIR * 864e5) return;
    } catch { /* sin almacenamiento: se muestra igual una vez */ }
    let vivo = true;
    fetch("/api/precios").then((r) => (r.ok ? r.json() : null)).then((c) => {
      if (!vivo || !c?.paquetes?.length) return;
      const desde = Math.min(...c.paquetes.map((p: any) => Number(p.precio_mensual)));
      const pct = Number(c.descuento_anual_pct || 0);
      const anual = c.periodicidades?.some((p: any) => p.clave === "anual") && pct > 0 ? Math.round(desde * (1 - pct / 100) * 100) / 100 : null;
      setDatos({ desde, anual, pct });
    }).catch(() => {});
    return () => { vivo = false; };
  }, []);
  useEffect(() => {
    if (!datos) return;
    let hecho = false;
    const mostrar = () => { if (!hecho) { hecho = true; setVisible(true); } };
    const t = setTimeout(mostrar, 9000);
    const alBajar = () => { if (window.scrollY > window.innerHeight * 0.9) mostrar(); };
    window.addEventListener("scroll", alBajar, { passive: true });
    return () => { clearTimeout(t); window.removeEventListener("scroll", alBajar); };
  }, [datos]);
  useEffect(() => {
    if (!visible) return;
    const tecla = (e: KeyboardEvent) => e.key === "Escape" && cerrar();
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [visible]);
  function cerrar() {
    setVisible(false);
    try { localStorage.setItem(LLAVE, String(Date.now())); } catch { /* nada */ }
  }
  if (!visible || !datos) return null;
  return (
    <div role="dialog" aria-modal="false" aria-labelledby="promo-titulo"
      className="fixed bottom-4 left-4 right-4 z-50 mx-auto max-w-sm overflow-hidden rounded-3xl bg-gradient-to-br from-marino-900 via-marino to-turquesa-700 p-6 text-white shadow-2xl ring-1 ring-white/15 sm:left-6 sm:right-auto sm:mx-0 motion-safe:animate-[s-subir_.4s_ease-out]">
      <div className="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-turquesa-brillante/30 blur-3xl" aria-hidden />
      <button onClick={cerrar} aria-label="Cerrar" className="absolute right-3 top-3 grid h-8 w-8 place-items-center rounded-full text-white/70 transition hover:bg-white/10 hover:text-white">×</button>
      <p className="relative text-xs font-bold uppercase tracking-[0.16em] text-turquesa-brillante">Precios claros, sin sorpresas</p>
      <p id="promo-titulo" className="relative mt-1 font-marca text-3xl font-extrabold leading-tight">Nomira desde <span className="text-turquesa-brillante">{pesos(datos.desde)}</span><span className="text-base font-semibold text-white/70"> /mes + IVA</span></p>
      {datos.anual !== null && <p className="relative mt-1 text-sm text-white/80">o <b className="text-white">{pesos(datos.anual)} al mes</b> pagando anual ({datos.pct}% menos).</p>}
      <p className="relative mt-2 text-sm text-white/70">{FUNDADOR}</p>
      <div className="relative mt-4 flex flex-wrap gap-2">
        <Link href={CONTRATAR} onClick={cerrar} className="btn-turquesa px-4 py-2 text-sm">{TEXTO_CONTRATAR}</Link>
        <Link href={DEMO} onClick={cerrar} className="rounded-xl border border-white/25 px-4 py-2 text-sm font-semibold text-white transition hover:bg-white/10">{TEXTO_DEMO}</Link>
      </div>
    </div>
  );
}
