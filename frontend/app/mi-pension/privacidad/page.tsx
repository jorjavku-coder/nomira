import Link from "next/link";
import Logo from "@/components/Logo";

export const metadata = { title: "Aviso de privacidad de Mi pensión ISSEMYM — Nomira", alternates: { canonical: "/mi-pension/privacidad" } };

export default function Privacidad() {
  return (
    <div className="min-h-screen bg-crema text-marino-900">
      <header className="border-b border-crema-300 bg-white/70"><div className="mx-auto max-w-3xl px-5 py-3"><Link href="/mi-pension"><Logo /></Link></div></header>
      <main className="prose mx-auto max-w-3xl px-5 py-10">
        <h1 className="font-marca text-3xl font-extrabold text-marino">Aviso de privacidad de «Mi pensión ISSEMYM»</h1>
        <p className="text-slate-600">Este aviso explica qué datos usa Nomira en el servicio «Mi pensión ISSEMYM» para pensionados. Complementa el <Link href="/legal" className="underline">aviso de privacidad general de Nomira</Link>, donde están los datos del responsable y cómo ejercer sus derechos.</p>
        <h2 className="mt-6 text-xl font-bold">Qué datos usamos</h2>
        <ul className="list-disc pl-6">
          <li>Su correo electrónico, para enviarle su código de entrada.</li>
          <li>Los talones que usted sube. De ellos guardamos periodos, conceptos e importes. No guardamos su nombre, RFC, CURP, clave de servidor público ni plaza.</li>
          <li>Si pide que un abogado lo contacte: el nombre y el teléfono que usted escriba.</li>
          <li>Los datos de su pago los recibe Stripe. Nomira no ve ni guarda los números de su tarjeta.</li>
        </ul>
        <h2 className="mt-6 text-xl font-bold">Para qué</h2>
        <ul className="list-disc pl-6">
          <li>Leer sus talones y prepararle la vista previa y el informe.</li>
          <li>Cobrar el informe y, si la contrata, la suscripción mensual.</li>
          <li>Solo si usted lo autoriza en ese momento: enviar su nombre, teléfono, correo y un resumen de su informe a un abogado aliado para que lo contacte.</li>
        </ul>
        <h2 className="mt-6 text-xl font-bold">Cuánto tiempo</h2>
        <ul className="list-disc pl-6">
          <li>Los archivos de sus talones se borran 90 días después de su informe; la lectura (conceptos e importes) se conserva mientras tenga su cuenta.</li>
          <li>Si nunca paga, la revisión y sus archivos se borran a los 30 días.</li>
          <li>Puede borrar su cuenta en cualquier momento desde «Mis datos». Solo conservamos el registro del pago que exige la ley.</li>
        </ul>
        <h2 className="mt-6 text-xl font-bold">Sus derechos</h2>
        <p>Puede pedir acceso, corrección, cancelación u oposición sobre sus datos desde el <Link href="/legal" className="underline">Centro legal de Nomira</Link>.</p>
      </main>
    </div>
  );
}
