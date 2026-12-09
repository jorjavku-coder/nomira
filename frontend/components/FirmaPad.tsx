"use client";
import { useEffect, useRef, useState } from "react";

/** Recuadro para dibujar la firma con el dedo, el lápiz o el mouse. Entrega un PNG transparente (data URL). */
export default function FirmaPad({ onCambio }: { onCambio: (png: string | null) => void }) {
  const lienzo = useRef<HTMLCanvasElement>(null);
  const dibujando = useRef(false);
  const trazos = useRef(0);
  const [vacio, setVacio] = useState(true);

  useEffect(() => {
    const c = lienzo.current!;
    let anchoPrevio = 0;
    const ajustar = () => {
      const r = c.getBoundingClientRect();
      // En el celular, al desplazarse se oculta la barra del navegador y llega «resize»: no borrar la firma por eso.
      if (Math.round(r.width) === anchoPrevio) return;
      anchoPrevio = Math.round(r.width);
      const escala = Math.min(window.devicePixelRatio || 1, 2);
      c.width = Math.round(r.width * escala);
      c.height = Math.round(r.height * escala);
      const ctx = c.getContext("2d")!;
      ctx.scale(escala, escala);
      ctx.lineWidth = 2.6; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = "#13294b";
      trazos.current = 0; setVacio(true); onCambio(null);
    };
    ajustar();
    window.addEventListener("resize", ajustar);
    return () => window.removeEventListener("resize", ajustar);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const punto = (e: React.PointerEvent) => {
    const r = lienzo.current!.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  };
  const inicio = (e: React.PointerEvent) => {
    e.preventDefault();
    lienzo.current!.setPointerCapture(e.pointerId);
    dibujando.current = true;
    const ctx = lienzo.current!.getContext("2d")!;
    const [x, y] = punto(e);
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 0.1, y + 0.1); ctx.stroke();
  };
  const mover = (e: React.PointerEvent) => {
    if (!dibujando.current) return;
    const ctx = lienzo.current!.getContext("2d")!;
    const [x, y] = punto(e);
    ctx.lineTo(x, y); ctx.stroke();
    trazos.current += 1;
  };
  const fin = () => {
    if (!dibujando.current) return;
    dibujando.current = false;
    if (trazos.current > 8) { setVacio(false); onCambio(lienzo.current!.toDataURL("image/png")); }
  };
  const borrar = () => {
    const c = lienzo.current!;
    c.getContext("2d")!.clearRect(0, 0, c.width, c.height);
    trazos.current = 0; setVacio(true); onCambio(null);
  };
  return (
    <div>
      <div className="relative rounded-xl border-2 border-dashed border-crema-300 bg-white">
        <canvas ref={lienzo} data-prueba="firma-pad" className="block h-40 w-full touch-none cursor-crosshair"
          onPointerDown={inicio} onPointerMove={mover} onPointerUp={fin} onPointerLeave={fin} onPointerCancel={fin} />
        {vacio && <span className="pointer-events-none absolute inset-0 flex items-center justify-center text-sm text-slate-400">Dibuje aquí su firma</span>}
        <div className="pointer-events-none absolute bottom-6 left-6 right-6 border-b border-slate-300" />
      </div>
      <button type="button" className="mt-1 text-xs font-semibold text-turquesa-700 underline" onClick={borrar}>Borrar y volver a firmar</button>
    </div>
  );
}
