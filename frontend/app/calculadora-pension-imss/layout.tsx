import type { Metadata } from "next";
import JsonLd from "@/components/JsonLd";
import { BASE, grafo, migas } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Simulador de pensión IMSS Ley 73 y Modalidad 40 (2026-2027) gratis — Nomira",
  description: "Calcule gratis su pensión del IMSS por la Ley 73 a los 60, 65 o cualquier edad, con asignaciones familiares y el 11 %, y vea cuánto sube con la Modalidad 40, cuánto cuesta y en cuánto tiempo se recupera, con las reglas nuevas de octubre de 2026.",
  alternates: { canonical: "/calculadora-pension-imss" },
  openGraph: { title: "Simulador de pensión IMSS Ley 73 y Modalidad 40 — Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Simulador de pensión IMSS", "/calculadora-pension-imss"]]), {
        "@type": "WebApplication", name: "Simulador de pensión IMSS Ley 73 y Modalidad 40", url: `${BASE}/calculadora-pension-imss`,
        applicationCategory: "FinanceApplication", operatingSystem: "Web", inLanguage: "es-MX", isAccessibleForFree: true,
        offers: { "@type": "Offer", price: 0, priceCurrency: "MXN" },
        description: "Estima la pensión por cesantía o vejez de la Ley del Seguro Social de 1973 y el efecto y costo de la Modalidad 40.",
        provider: { "@type": "Organization", name: "Nomira", url: BASE } })} />
      {children}
    </>
  );
}
