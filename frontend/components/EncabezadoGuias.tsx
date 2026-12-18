import Link from "next/link";
import { BotonTema } from "@/components/Tema";
import Logo from "@/components/Logo";
import { CONTRATAR, FUNDADOR, TEXTO_CONTRATAR } from "@/lib/cta";

/** Encabezado de las guías públicas. */
export default function Encabezado() {
  return (
    <header className="mx-auto flex max-w-4xl items-center justify-between px-5 py-4"><Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
      <nav className="flex items-center gap-4 text-sm"><BotonTema /><Link href="/precios" className="font-semibold text-marino hover:underline">Precios</Link>
        <Link href={CONTRATAR} className="btn-turquesa px-4 py-2 text-sm">{TEXTO_CONTRATAR}</Link></nav></header>
  );
}
