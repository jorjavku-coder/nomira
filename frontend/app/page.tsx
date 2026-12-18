import type { Metadata } from "next";
import JsonLd from "@/components/JsonLd";
import SitioPublico from "@/components/SitioPublico";
import { BASE, catalogo, faq, grafo, organizacion, precioMinimo, software } from "@/lib/seo";

export const revalidate = 3600;

export async function generateMetadata(): Promise<Metadata> {
  const min = precioMinimo(await catalogo());
  const desde = min ? ` Desde $${min.toLocaleString("es-MX")} al mes + IVA; agenda de plazos, portal del cliente e IA incluidos en todos los planes.` : "";
  return {
    title: "Nomira — Software para despachos de abogados y notarías en México",
    description: "Inteligencia jurídica para abogados y despachos de pensiones IMSS, ISSSTE e ISSEMyM: revisión de recibos, casos AFORE, evidencias, tesis del SJF, plazos y portal para su cliente." + desde,
    alternates: { canonical: "/" },
    openGraph: { title: "Nomira — Software para despachos de abogados en México", description: "Toda su práctica en un solo lugar." + desde,
      type: "website", locale: "es_MX", siteName: "Nomira", url: BASE },
  };
}

export default async function Inicio() {
  const c = await catalogo();
  return (
    <>
      <JsonLd datos={grafo(organizacion(), { "@type": "WebSite", "@id": `${BASE}/#sitio`, url: BASE, name: "Nomira", inLanguage: "es-MX",
        publisher: { "@id": `${BASE}/#organizacion` } }, software(c), faq())} />
      <SitioPublico />
    </>
  );
}
