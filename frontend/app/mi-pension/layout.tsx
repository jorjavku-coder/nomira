import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Mi pensión ISSEMYM: revise su talón y su ISR — Nomira",
  description: "Para pensionados del ISSEMYM. Suba su talón y vea gratis lo que leímos. Por $270 reciba un informe claro de su pensión, el ISR que le retienen y sus descuentos; si lo desea, un abogado aliado lo contacta.",
  alternates: { canonical: "/mi-pension" },
  openGraph: { title: "Mi pensión ISSEMYM — Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
