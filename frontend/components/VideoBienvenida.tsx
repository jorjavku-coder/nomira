"use client";
import { useEffect, useState } from "react";

/** Video de bienvenida que Nomira configura en su panel comercial. Si no hay enlace, no se muestra nada. */
export default function VideoBienvenida({ titulo = "Vea cómo funciona Nomira", texto }: { titulo?: string; texto?: string }) {
  const [v, setV] = useState<{ tipo: string; src: string } | null>(null);
  useEffect(() => {
    fetch("/api/publico/video-bienvenida").then((r) => (r.ok ? r.json() : null)).then((j) => setV(j?.video || null)).catch(() => setV(null));
  }, []);
  if (!v) return null;
  return (
    <section aria-label={titulo} className="overflow-hidden rounded-2xl bg-marino-900 text-left text-white">
      <div className="px-5 pb-3 pt-4"><p className="font-bold">{titulo}</p>{texto && <p className="mt-0.5 text-sm text-white/70">{texto}</p>}</div>
      <div className="relative aspect-video w-full bg-black">
        {v.tipo === "video"
          ? <video src={v.src} controls preload="metadata" className="absolute inset-0 h-full w-full" />
          : <iframe src={v.src} title={titulo} className="absolute inset-0 h-full w-full" loading="lazy"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowFullScreen />}
      </div>
    </section>
  );
}
