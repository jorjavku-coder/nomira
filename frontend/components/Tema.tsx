"use client";
import { useEffect, useState } from "react";

/** Modo claro (predeterminado) u oscuro del sitio público, recordado en este navegador. El estilo oscuro vive en
 *  globals.css bajo `html.s-tema-oscuro .s-sitio`; para las páginas públicas que no lo traen, el cuerpo recibe
 *  `s-sitio` mientras la página está abierta. Las pantallas del sistema (después de iniciar sesión) siguen en claro. */
export const CLAVE_TEMA = "nomira_tema";

/** Se ejecuta antes de pintar la página para que quien eligió el modo oscuro no vea un destello claro. */
export const SCRIPT_TEMA = `try{document.body.classList.add("s-sitio");if(localStorage.getItem("${CLAVE_TEMA}")==="oscuro")document.documentElement.classList.add("s-tema-oscuro")}catch(e){}`;

function leerGuardado(): boolean {
  try { return localStorage.getItem(CLAVE_TEMA) === "oscuro"; } catch { return false; }
}

export function useTema() {
  const [oscuro, setOscuro] = useState(false);
  useEffect(() => {
    const o = leerGuardado();
    setOscuro(o);
    document.documentElement.classList.toggle("s-tema-oscuro", o);
    document.body.classList.add("s-sitio");
    return () => {  // al ir a «Iniciar sesión» o al sistema, todo vuelve a claro
      document.documentElement.classList.remove("s-tema-oscuro");
      document.body.classList.remove("s-sitio");
    };
  }, []);
  const cambiar = () => {
    const nuevo = !oscuro;
    setOscuro(nuevo);
    document.documentElement.classList.toggle("s-tema-oscuro", nuevo);
    try { localStorage.setItem(CLAVE_TEMA, nuevo ? "oscuro" : "claro"); } catch {}
  };
  return { oscuro, cambiar };
}

/** Botón con sol (modo claro) y luna (modo oscuro). Sin props maneja el tema por sí mismo. */
export function BotonTema({ oscuro: externo, onCambiar }: { oscuro?: boolean; onCambiar?: () => void }) {
  const propio = useTema();
  const controlado = onCambiar !== undefined;
  const oscuro = controlado ? !!externo : propio.oscuro;
  const cambiar = controlado ? onCambiar : propio.cambiar;
  return (
    <>
      {!controlado && <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />}
      <button type="button" onClick={cambiar} aria-pressed={oscuro} aria-label={oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
        title={oscuro ? "Modo claro" : "Modo oscuro"}
        className={`relative flex h-10 w-10 shrink-0 items-center justify-center overflow-hidden rounded-full border transition duration-300 hover:-translate-y-0.5 ${oscuro
          ? "border-white/15 bg-white/5 text-turquesa-brillante hover:border-turquesa-brillante/50" : "border-crema-300 bg-white text-amber-500 hover:border-amber-300"}`}>
        <svg viewBox="0 0 24 24" className={`absolute h-5 w-5 transition-all duration-500 ${oscuro ? "-translate-y-6 rotate-90 opacity-0" : "translate-y-0 rotate-0 opacity-100"}`}
          fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
          <circle cx="12" cy="12" r="4.2" fill="currentColor" />
          <path d="M12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4L6 18M18 6l1.4-1.4" />
        </svg>
        <svg viewBox="0 0 24 24" className={`absolute h-5 w-5 transition-all duration-500 ${oscuro ? "translate-y-0 rotate-0 opacity-100" : "translate-y-6 -rotate-90 opacity-0"}`}
          fill="currentColor" aria-hidden>
          <path d="M20.2 14.6A8.5 8.5 0 0 1 9.4 3.8a.6.6 0 0 0-.8-.7A9.5 9.5 0 1 0 20.9 15.4a.6.6 0 0 0-.7-.8z" />
          <circle cx="17.5" cy="5.5" r="1" /><circle cx="20.5" cy="9" r=".7" />
        </svg>
      </button>
    </>
  );
}
