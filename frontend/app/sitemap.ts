import type { MetadataRoute } from "next";
import { GUIAS } from "@/lib/guias";

const BASE = "https://nomirasoft.com";

export default function sitemap(): MetadataRoute.Sitemap {
  const ahora = new Date();
  return [
    { url: `${BASE}/`, lastModified: ahora, changeFrequency: "weekly", priority: 1 },
    { url: `${BASE}/precios`, lastModified: ahora, changeFrequency: "weekly", priority: 0.9 },
    { url: `${BASE}/calculadora-finiquito`, changeFrequency: "monthly", priority: 0.9 },
    { url: `${BASE}/calculadora-jornada`, changeFrequency: "monthly", priority: 0.8 },
    { url: `${BASE}/calculadora-pension-imss`, changeFrequency: "monthly", priority: 0.9 },
    { url: `${BASE}/calculadora-aguinaldo`, changeFrequency: "monthly", priority: 0.9 },
    { url: `${BASE}/empresas`, changeFrequency: "monthly", priority: 0.8 },
    { url: `${BASE}/seguridad`, changeFrequency: "yearly", priority: 0.6 },
    { url: `${BASE}/calculadora-sueldo-neto`, changeFrequency: "monthly", priority: 0.9 },
    { url: `${BASE}/mi-pension`, changeFrequency: "monthly", priority: 0.8 },
    { url: `${BASE}/novedades-legales`, lastModified: ahora, changeFrequency: "daily", priority: 0.8 },
    { url: `${BASE}/guias`, changeFrequency: "weekly", priority: 0.8 },
    { url: `${BASE}/materias`, changeFrequency: "monthly", priority: 0.8 },
    ...["laboral", "familiar", "civil", "mercantil", "amparo"]
      .map((k) => ({ url: `${BASE}/materias/${k}`, changeFrequency: "monthly" as const, priority: 0.7 })),
    ...GUIAS.map((g) => ({ url: `${BASE}/guias/${g.slug}`, lastModified: new Date(g.actualizado), changeFrequency: "monthly" as const, priority: 0.8 })),
    { url: `${BASE}/conector-claude`, changeFrequency: "monthly", priority: 0.7 },
    { url: `${BASE}/descargar`, changeFrequency: "monthly", priority: 0.7 },
    { url: `${BASE}/empleos`, changeFrequency: "daily", priority: 0.6 },
    { url: `${BASE}/aliados`, changeFrequency: "monthly", priority: 0.5 },
    { url: `${BASE}/legal/privacidad`, changeFrequency: "yearly", priority: 0.3 },
    { url: `${BASE}/legal/terminos`, changeFrequency: "yearly", priority: 0.3 },
  ];
}
