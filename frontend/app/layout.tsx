import type { Metadata, Viewport } from "next";
import "@fontsource-variable/inter";
import "@fontsource-variable/montserrat";
import "./globals.css";
import IndicadorCarga from "@/components/CargaNomira";
import { RegistrarApp } from "@/components/AppInstalable";
import ChatAyuda from "@/components/ChatAyuda";

export const metadata: Metadata = {
  metadataBase: new URL("https://nomirasoft.com"),
  title: "Nomira — Cada prestación, en claro",
  keywords: ["software para abogados", "software jurídico México", "software para despachos", "calculadora de finiquito",
    "días hábiles", "tesis SCJN", "portal para clientes de abogados", "software para notarías", "Nomira"],
  twitter: { card: "summary_large_image" },
  verification: { other: { "msvalidate.01": "E75CD846D541924C71449EC345C12BB8" } },  // Bing Webmaster Tools: no borrar
  description: "Software para despachos jurídicos en México: agenda, clientes, cálculos laborales, tesis y portal para sus clientes.",
  applicationName: "Nomira",
  appleWebApp: { capable: true, title: "Nomira", statusBarStyle: "default" },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = { themeColor: "#0F263C", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-MX">
      <body>{children}<IndicadorCarga /><RegistrarApp /><ChatAyuda /></body>
    </html>
  );
}
