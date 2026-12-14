/** SEO y buscadores con IA: datos estructurados (schema.org) y catálogo público leído en el servidor. */
import { REDES } from "@/lib/redes";
import { PREGUNTAS } from "@/lib/sitio";

export const BASE = "https://nomirasoft.com";
export const NOMBRE = "Nomira";
export const DESCRIPCION = "Software para despachos de abogados y notarías en México: agenda con días hábiles, liquidaciones y finiquitos (LFT), "
  + "tesis del Semanario Judicial, clientes y cobranza, portal para el cliente (Connect), AFORE, escrituración y más. Se contratan solo los módulos que se usan.";

export type Catalogo = {
  paquetes: { nombre: string; precio_mensual: string; modulos_incluidos: number; usuarios: number; almacenamiento_gb: number }[];
  modulos: { clave: string; nombre: string; descripcion?: string; precio_adicional: string | null }[];
  descuento_anual_pct: string; iva_pct: string;
};

/** Catálogo vigente (se revalida cada hora). Null si el servidor no responde: las páginas siguen funcionando sin precios. */
export async function catalogo(): Promise<Catalogo | null> {
  const api = process.env.API_INTERNAL_URL || "http://127.0.0.1:8000";
  try {
    const r = await fetch(`${api}/api/precios`, { next: { revalidate: 3600 } });
    return r.ok ? await r.json() : null;
  } catch {
    return null;
  }
}

export const precioMinimo = (c: Catalogo | null) => c?.paquetes.length ? Math.min(...c.paquetes.map((p) => Number(p.precio_mensual))) : null;
export const precioMaximo = (c: Catalogo | null) => c?.paquetes.length ? Math.max(...c.paquetes.map((p) => Number(p.precio_mensual))) : null;

export function organizacion() {
  return { "@type": "Organization", "@id": `${BASE}/#organizacion`, name: NOMBRE, url: BASE, logo: `${BASE}/app/icono-512.png`,
    email: "hola@nomirasoft.com", areaServed: { "@type": "Country", name: "México" }, sameAs: REDES.map(([, url]) => url) };
}

export function software(c: Catalogo | null) {
  const min = precioMinimo(c), max = precioMaximo(c);
  return {
    "@type": "SoftwareApplication", "@id": `${BASE}/#software`, name: NOMBRE, url: BASE, description: DESCRIPCION,
    applicationCategory: "BusinessApplication", applicationSubCategory: "Software jurídico / gestión de despachos",
    operatingSystem: "Web, Android, iOS", inLanguage: "es-MX", publisher: { "@id": `${BASE}/#organizacion` },
    featureList: ["Agenda jurídica con cálculo de días hábiles", "Calculadora de finiquitos y liquidaciones (Ley Federal del Trabajo)",
      "Buscador de tesis y jurisprudencia del Semanario Judicial de la Federación", "Clientes y cobranza", "Portal del cliente (Connect)",
      "Casos AFORE", "Escrituración para notarías", "Recursos humanos", "Asistente con IA", "Conector MCP para Claude"],
    ...(min !== null ? { offers: { "@type": "AggregateOffer", priceCurrency: "MXN", lowPrice: min, highPrice: max, offerCount: c!.paquetes.length,
      url: `${BASE}/precios`, description: `Precio mensual más IVA; ${c!.descuento_anual_pct}% de descuento pagando anual. Agenda de plazos, portal del cliente e IA incluidos en todos los planes.` } } : {}),
  };
}

export function faq(preguntas: [string, string][] = PREGUNTAS) {
  return { "@type": "FAQPage", mainEntity: preguntas.map(([q, a]) => ({ "@type": "Question", name: q, acceptedAnswer: { "@type": "Answer", text: a } })) };
}

export function migas(items: [string, string][]) {
  return { "@type": "BreadcrumbList", itemListElement: items.map(([name, ruta], i) => ({ "@type": "ListItem", position: i + 1, name, item: `${BASE}${ruta}` })) };
}

export const grafo = (...nodos: object[]) => ({ "@context": "https://schema.org", "@graph": nodos });
