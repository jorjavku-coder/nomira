import Link from "next/link";
import RedesSociales from "@/components/RedesSociales";
import Logo from "@/components/Logo";

const PASOS = [
  ["Entre con su correo", "Le enviamos un código de 6 números. No necesita contraseña."],
  ["Suba sus talones", "En PDF o en foto, en el orden que sea: Nomira los acomoda por año, mes y quincena, quita los repetidos y le dice qué quincenas faltan."],
  ["Vea gratis lo que leímos", "Le mostramos los periodos y el ISR que le retuvieron. Si no podemos leer su talón, no se cobra nada."],
  ["Reciba su informe", "Por $270, con IVA incluido, un informe claro que puede imprimir o enseñar a su abogado."],
];
const INCLUYE = [
  "Cada concepto de su talón explicado en palabras sencillas: lo que le pagan y lo que le descuentan.",
  "El ISR de su aguinaldo: cuánto estaba libre de impuesto (30 UMA) y sobre cuánto le retuvieron.",
  "Si su pensión diaria pasa o no de 15 UMA, el límite que la ley libra de ISR.",
  "Descuentos nuevos o que cambiaron entre un talón y otro, y préstamos que le están cobrando.",
  "Si le conviene revisar su declaración anual de abril para pedir lo que le hayan retenido de más.",
];
const PREGUNTAS = [
  ["¿El aguinaldo está libre de impuestos?", "No del todo. La Ley del ISR libra el aguinaldo hasta 30 UMA: $3,519.30 en 2026. Lo que pasa de esa cantidad paga ISR. Hay quien sostiene que en pensionados aplica otro límite; su informe le explica los dos criterios."],
  ["¿Nomira es un despacho?", "No. Nomira es un sistema que lee y explica su talón. No da asesoría legal ni fiscal. Si quiere que un abogado revise su caso, al final de su informe puede pedir que uno de nuestros abogados aliados lo contacte; sus honorarios se acuerdan directamente con él."],
  ["¿Qué hacen con mis talones?", "Solo los usamos para su informe. No guardamos su nombre, RFC, CURP ni clave de servidor público: solo periodos, conceptos e importes. Los archivos se borran 90 días después de su informe y usted puede borrar todo cuando quiera."],
  ["¿Y la suscripción de $35 al mes?", "Es opcional y se ofrece después de su primer informe. Cada vez que reciba un talón nuevo lo sube y le decimos si algo cambió. Se cancela con un clic."],
  ["¿Cómo pago?", "Con tarjeta o en efectivo en OXXO, en la página segura de Stripe. Nomira no ve los datos de su tarjeta."],
];

export default function MiPension() {
  return (
    <div className="min-h-screen bg-crema text-marino-900">
      <header className="border-b border-crema-300 bg-white/70">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <Link href="/mi-pension/app" className="btn-turquesa">Entrar</Link>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-5 py-10 text-lg">
        <p className="text-sm font-bold uppercase tracking-wider text-turquesa-700">Para pensionados del ISSEMYM</p>
        <h1 className="mt-2 font-marca text-4xl font-extrabold text-marino sm:text-5xl">¿Le están pagando bien su pensión?</h1>
        <p className="mt-4 max-w-3xl text-slate-700">Suba su talón y le explicamos, en palabras sencillas, lo que le pagan, lo que le descuentan y por qué le retuvieron ISR. Primero ve gratis lo que leímos; solo paga si quiere el informe completo.</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/mi-pension/app" className="btn-turquesa px-6 py-3 text-lg">Revisar mi talón</Link>
          <a href="#precios" className="rounded-full border border-marino/20 px-6 py-3 font-semibold hover:bg-white">Ver precios</a>
        </div>

        <section className="mt-12" aria-labelledby="como">
          <h2 id="como" className="font-marca text-2xl font-bold text-marino">Cómo funciona</h2>
          <ol className="mt-4 grid gap-4 sm:grid-cols-2">
            {PASOS.map(([t, d], i) => (
              <li key={t} className="tarjeta p-5"><p className="text-sm font-bold text-turquesa-700">Paso {i + 1}</p>
                <p className="mt-1 font-semibold text-marino">{t}</p><p className="mt-1 text-base text-slate-600">{d}</p></li>))}
          </ol>
        </section>

        <section className="mt-12" aria-labelledby="incluye">
          <h2 id="incluye" className="font-marca text-2xl font-bold text-marino">Qué incluye su informe</h2>
          <ul className="mt-4 space-y-2">{INCLUYE.map((x) => <li key={x} className="flex gap-2"><span aria-hidden className="text-turquesa-700">✓</span><span>{x}</span></li>)}</ul>
          <p className="mt-3 text-base text-slate-600">Al final, si lo desea, un abogado aliado lo contacta. Solo le compartimos su informe si usted lo autoriza.</p>
        </section>

        <section id="precios" className="mt-12 grid gap-4 sm:grid-cols-2" aria-label="Precios">
          <div className="tarjeta p-6"><p className="font-semibold text-marino">Informe de mi pensión</p>
            <p className="mt-2 font-marca text-4xl font-extrabold text-marino">$270</p><p className="text-sm text-slate-500">Pago único, IVA incluido</p>
            <p className="mt-3 text-base text-slate-600">Hasta 6 talones, informe para imprimir y opción de que un abogado lo contacte.</p></div>
          <div className="tarjeta p-6"><p className="font-semibold text-marino">Mi pensión al día</p>
            <p className="mt-2 font-marca text-4xl font-extrabold text-marino">$35<span className="text-lg font-semibold">/mes</span></p><p className="text-sm text-slate-500">Opcional, después de su informe · IVA incluido</p>
            <p className="mt-3 text-base text-slate-600">Suba cada talón nuevo y le decimos si algo cambió. Hasta 4 revisiones al mes. Cancela cuando quiera.</p></div>
        </section>

        <section className="mt-12" aria-labelledby="preguntas">
          <h2 id="preguntas" className="font-marca text-2xl font-bold text-marino">Preguntas frecuentes</h2>
          <div className="mt-4 space-y-3">{PREGUNTAS.map(([p, r]) => (
            <details key={p} className="tarjeta p-5"><summary className="cursor-pointer font-semibold text-marino">{p}</summary><p className="mt-2 text-base text-slate-700">{r}</p></details>))}</div>
        </section>

        <p className="mt-12 text-sm text-slate-500">Nomira no es un despacho ni da asesoría legal o fiscal; el informe es informativo. Consulte el <Link href="/mi-pension/privacidad" className="underline">aviso de privacidad</Link>.</p>
        <div className="mt-10 flex justify-center print:hidden"><RedesSociales /></div>
      </main>
    </div>
  );
}
