import type { Metadata } from "next";
import JsonLd from "@/components/JsonLd";
import { BASE, grafo, migas } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Calculadora de sueldo neto 2026 y 2027: ISR, subsidio e IMSS — Nomira",
  description: "Calcule gratis cuánto le llega de sueldo después de ISR, subsidio para el empleo e IMSS, o qué sueldo bruto pedir para recibir un neto, con las tablas 2026 y el salario mínimo 2027.",
  alternates: { canonical: "/calculadora-sueldo-neto" },
  openGraph: { title: "Calculadora de sueldo bruto y neto — Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Calculadora de sueldo neto", "/calculadora-sueldo-neto"]]), {
        "@type": "WebApplication", name: "Calculadora de sueldo bruto y neto (ISR e IMSS)", url: `${BASE}/calculadora-sueldo-neto`, applicationCategory: "BusinessApplication",
        operatingSystem: "Web", inLanguage: "es-MX", isAccessibleForFree: true, offers: { "@type": "Offer", price: 0, priceCurrency: "MXN" },
        description: "Calcula el sueldo neto después de ISR, subsidio para el empleo y cuotas del IMSS, y el bruto a partir de un neto.", provider: { "@type": "Organization", name: "Nomira", url: BASE } })} />
      {children}
    </>
  );
}
