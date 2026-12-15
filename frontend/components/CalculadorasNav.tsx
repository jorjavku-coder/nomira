"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

/** Pestañas entre las calculadoras gratuitas del sitio. */
export const CALCULADORAS: [string, string][] = [
  ["/calculadora-finiquito", "Finiquito y liquidación"],
  ["/calculadora-aguinaldo", "Aguinaldo"],
  ["/calculadora-sueldo-neto", "Sueldo bruto y neto"],
  ["/calculadora-jornada", "Jornada de 46 horas"],
  ["/calculadora-pension-imss", "Pensión IMSS y Modalidad 40"],
];

export default function CalculadorasNav() {
  const ruta = usePathname();
  return (
    <nav aria-label="Calculadoras gratuitas" className="mt-5 flex gap-2 overflow-x-auto pb-1 print:hidden">
      {CALCULADORAS.map(([href, t]) => {
        const activa = ruta === href;
        return <Link key={href} href={href} aria-current={activa ? "page" : undefined}
          className={`shrink-0 rounded-full px-4 py-2 text-sm font-semibold transition ${activa ? "bg-marino text-white" : "bg-white text-marino ring-1 ring-crema-300 hover:ring-turquesa"}`}>{t}</Link>;
      })}
    </nav>
  );
}
