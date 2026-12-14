import type { Metadata } from "next";
import JsonLd from "@/components/JsonLd";
import { BASE, grafo, migas } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Calculadora de aguinaldo 2026 y 2027 con ISR (LFT) gratis — Nomira",
  description: "Calcule gratis su aguinaldo completo o proporcional conforme al art. 87 de la LFT, la parte exenta (30 UMA) y el ISR que le retendrían, con la operación paso a paso.",
  alternates: { canonical: "/calculadora-aguinaldo" },
  openGraph: { title: "Calculadora de aguinaldo con ISR — Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <JsonLd datos={grafo(migas([["Inicio", "/"], ["Calculadora de aguinaldo", "/calculadora-aguinaldo"]]), {
        "@type": "WebApplication", name: "Calculadora de aguinaldo (LFT y LISR)", url: `${BASE}/calculadora-aguinaldo`, applicationCategory: "BusinessApplication",
        operatingSystem: "Web", inLanguage: "es-MX", isAccessibleForFree: true, offers: { "@type": "Offer", price: 0, priceCurrency: "MXN" },
        description: "Calcula el aguinaldo completo o proporcional, su parte exenta y el ISR estimado.", provider: { "@type": "Organization", name: "Nomira", url: BASE } })} />
      {children}
    </>
  );
}
