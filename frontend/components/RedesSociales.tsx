import { REDES } from "@/lib/redes";

/** Enlaces a las redes de Nomira. `claro`: sobre fondo oscuro. */
export default function RedesSociales({ claro = false, titulo = true }: { claro?: boolean; titulo?: boolean }) {
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      {titulo && <span className={claro ? "text-white/50" : "text-slate-500"}>Síganos:</span>}
      {REDES.map(([n, url]) => (
        <a key={n} href={url} target="_blank" rel="noopener noreferrer" aria-label={`Nomira en ${n} (se abre en otra pestaña)`}
          className={`rounded-full border px-3 py-1 font-semibold transition ${claro ? "border-white/20 text-white/80 hover:bg-white/10 hover:text-white" : "border-crema-300 text-marino hover:border-turquesa"}`}>{n}</a>))}
    </div>
  );
}
