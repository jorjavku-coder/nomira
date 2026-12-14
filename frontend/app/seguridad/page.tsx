import type { Metadata } from "next";
import Link from "next/link";
import Encabezado from "@/components/EncabezadoGuias";
import { CONTRATAR, TEXTO_CONTRATAR } from "@/lib/cta";

export const metadata: Metadata = {
  title: "Seguridad y privacidad de sus expedientes — Nomira",
  description: "Cómo protege Nomira la información de su despacho: separación por despacho, contraseñas protegidas, verificación en dos pasos, datos sensibles cifrados, bitácora y lo que todavía no tenemos.",
  alternates: { canonical: "/seguridad" },
  openGraph: { title: "Seguridad en Nomira", type: "website", locale: "es_MX", siteName: "Nomira" },
};

/** Solo lo que el sistema hace hoy y se puede comprobar en su funcionamiento. Lo que no hay, se dice. */
const HECHOS: [string, string][] = [
  ["Cada despacho ve solo lo suyo", "Toda la información se separa por despacho: un despacho nunca ve expedientes, clientes ni documentos de otro."],
  ["El equipo de Nomira no ve sus expedientes", "Nuestro panel solo muestra datos de la cuenta (plan, usuarios, totales). No abre sus asuntos, documentos ni conversaciones."],
  ["Conexión cifrada", "Todo viaja por HTTPS, y el navegador está obligado a usarlo siempre (HSTS)."],
  ["Contraseñas protegidas", "Se guardan con bcrypt: ni Nomira puede leerlas. Al cambiarla se cierran las sesiones abiertas."],
  ["Verificación en dos pasos", "Opcional para cada usuario, con códigos de 6 dígitos de Google Authenticator o una app similar."],
  ["Freno a intentos repetidos", "Si alguien prueba muchas contraseñas, el acceso se bloquea unos minutos."],
  ["Datos sensibles cifrados", "CURP, NSS y claves de dos pasos se guardan cifrados en la base de datos y se muestran enmascarados."],
  ["Permisos por persona", "Administrador, analista o solo consulta. Los reportes de cobranza solo los ve el administrador."],
  ["Bitácora", "Queda registrado quién hizo qué y cuándo: cobros, cambios y borrados."],
  ["Enlaces para su cliente que vencen", "El portal del cliente pide un código, caduca y se puede cancelar. Los avisos no llevan datos del caso."],
  ["IA que no inventa tesis", "El asistente solo cita tesis de la biblioteca oficial del Semanario; si escribe una que no puede verificar, se quita y se avisa."],
];

const NO: [string, string][] = [
  ["Todavía no tenemos certificaciones", "Nomira no cuenta hoy con ISO 27001 ni auditorías externas. Cuando las tengamos, aparecerán aquí."],
  ["La IA sugiere, el abogado decide", "Todo lo que propone la IA (borradores, tesis, cálculos) debe revisarlo un abogado antes de usarlo."],
  ["Proveedores", "Usamos proveedores de nube, correo e IA para dar el servicio. La lista completa y qué datos recibe cada uno está en el documento de subencargados."],
];

export default function Seguridad() {
  return (
    <div className="min-h-screen bg-crema">
      <Encabezado />
      <main className="mx-auto max-w-5xl px-5 pb-16 pt-6">
        <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Seguridad y privacidad</p>
        <h1 className="mt-1 font-marca text-3xl font-extrabold text-marino sm:text-4xl">Sus expedientes son solo suyos</h1>
        <p className="mt-2 max-w-3xl text-slate-600">El secreto profesional no se negocia. Aquí está lo que Nomira hace hoy para proteger la información de su despacho
          y, con la misma claridad, lo que todavía no tenemos.</p>
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {HECHOS.map(([t, d]) => <div key={t} className="tarjeta p-5"><h2 className="font-bold text-marino">✓ {t}</h2><p className="mt-1 text-sm text-slate-600">{d}</p></div>)}
        </div>
        <h2 className="mt-12 font-marca text-2xl font-extrabold text-marino">Lo que debe saber</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          {NO.map(([t, d]) => <div key={t} className="rounded-2xl border border-amber-200 bg-amber-50 p-5"><h3 className="font-bold text-amber-900">{t}</h3><p className="mt-1 text-sm text-amber-900/80">{d}</p></div>)}
        </div>
        <div className="tarjeta mt-10 flex flex-wrap items-center justify-between gap-4 p-6">
          <div><p className="font-bold text-marino">Documentos legales</p>
            <p className="text-sm text-slate-600">Aviso de privacidad, términos, subencargados y cómo ejercer sus derechos ARCO.</p></div>
          <div className="flex flex-wrap gap-2 text-sm">
            <Link href="/legal/privacidad" className="btn-sec">Aviso de privacidad</Link>
            <Link href="/legal/subencargados" className="btn-sec">Subencargados</Link>
            <Link href="/legal/solicitudes" className="btn-sec">Derechos ARCO</Link></div>
        </div>
        <div className="mt-8 flex flex-wrap gap-3"><Link href={CONTRATAR} className="btn-turquesa">{TEXTO_CONTRATAR}</Link>
          <Link href="/comparativa" className="btn-sec">Comparar con otros sistemas</Link></div>
      </main>
    </div>
  );
}
