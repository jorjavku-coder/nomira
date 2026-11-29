import type { Metadata } from "next";
import JsonLd from "@/components/JsonLd";
import { catalogo, grafo, migas, organizacion, software } from "@/lib/seo";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Precios de Nomira — arme su plan y reciba su cotización al instante",
  description: "Paquetes y módulos de Nomira para despachos jurídicos en México. Elija lo que necesita, vea el total con IVA y reciba su cotización formal para pagarla en línea.",
  alternates: { canonical: "/precios" },
  openGraph: { title: "Precios de Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default async function Layout({ children }: { children: React.ReactNode }) {
  const c = await catalogo();
  return <><JsonLd datos={grafo(organizacion(), software(c), migas([["Inicio", "/"], ["Precios", "/precios"]]))} />{children}</>;
}
