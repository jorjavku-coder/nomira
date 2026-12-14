import type { Metadata } from "next";
import JsonLd from "@/components/JsonLd";
import { BASE, grafo, migas } from "@/lib/seo";

export const metadata: Metadata = {
  title: "¿Cumple mi empresa con las 46 horas? Calculadora de jornada 2027 (LFT) gratis — Nomira",
  description: "Capture la hora de entrada, de salida y el tiempo de comida de cada día y vea si cumple con la jornada máxima de 46 horas en 2027, 44 en 2028, 42 en 2029 y 40 en 2030, cuántas horas extra dobles y triples genera y cuánto cuestan.",
  alternates: { canonical: "/calculadora-jornada" },
  openGraph: { title: "¿Cumple mi empresa con las 46 horas? — Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Calculadora de jornada", "/calculadora-jornada"]]), {
        "@type": "WebApplication", name: "Calculadora de jornada laboral 2027 (46 horas)", url: `${BASE}/calculadora-jornada`, applicationCategory: "BusinessApplication",
        operatingSystem: "Web", inLanguage: "es-MX", isAccessibleForFree: true, offers: { "@type": "Offer", price: 0, priceCurrency: "MXN" },
        description: "Compara un horario semanal con la jornada máxima de cada año de 2026 a 2030 y estima el costo de las horas extra conforme a la Ley Federal del Trabajo.",
        provider: { "@type": "Organization", name: "Nomira", url: BASE } })} />
      {children}
    </>
  );
}
