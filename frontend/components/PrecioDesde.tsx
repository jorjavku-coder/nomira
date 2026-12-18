"use client";
import { useEffect, useState } from "react";
import { api, mxn } from "@/lib/api";

let cache: Promise<string | null> | null = null;

/** Precio «desde» vigente (el plan más barato que el panel deja visible). Si Nomira no publica precios, no muestra nada. */
export default function PrecioDesde({ prefijo = "", sufijo = "" }: { prefijo?: string; sufijo?: string }) {
  const [desde, setDesde] = useState<string | null>(null);
  useEffect(() => {
    cache ??= api.get("/publico").then((p) => p.precio_desde || null).catch(() => null);
    cache.then(setDesde);
  }, []);
  if (!desde) return null;
  return <>{prefijo}{mxn(desde).replace(/\.00$/, "")}{sufijo}</>;
}
