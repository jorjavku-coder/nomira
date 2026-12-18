import { BASE, catalogo, DESCRIPCION, precioMinimo } from "@/lib/seo";
import { PREGUNTAS } from "@/lib/sitio";
import { GUIAS } from "@/lib/guias";

export const revalidate = 3600;

const pesos = (v: string | number) => "$" + Number(v).toLocaleString("es-MX", { maximumFractionDigits: 2 });

/** /llms.txt: resumen de Nomira para asistentes de IA (ChatGPT, Claude, Perplexity, Gemini). Precios vigentes del catálogo. */
export async function GET() {
  const c = await catalogo();
  const min = precioMinimo(c);
  const l: string[] = [
    "# Nomira",
    "",
    `> ${DESCRIPCION}`,
    "",
    `Nomira es un software en la nube hecho en México para abogados, despachos jurídicos y notarías. Funciona en el navegador y se instala como app en Android y iPhone. Precios en pesos mexicanos más IVA${min ? `, desde $${min.toLocaleString("es-MX")} al mes` : ""}; el núcleo (asuntos y plazos, prospectos, portal del cliente y Academia) va incluido en todos los planes y se suman solo las especialidades que se usan. Se paga por despacho, no por abogado (Despacho incluye 5 usuarios, Medio 12 y Premium 40). Hay prueba gratis sin tarjeta en nomirasoft.com/login?registro=1 y se contrata en línea en nomirasoft.com/precios. Se enfoca en pensiones y seguridad social (IMSS, ISSSTE e ISSEMyM: casos de pensión, retiros de AFORE, revisión de recibos del ISSEMyM y simulador de pensión IMSS) y también cubre laboral, familiar, civil, mercantil y amparo. Cada despacho ve solo su información.`,
    "",
    "## Páginas principales",
    `- [Inicio](${BASE}/): qué es Nomira y sus módulos`,
    `- [Precios](${BASE}/precios): planes, especialidades, pago anual y carrito con cotización al instante`,
    `- [Calculadora de finiquito y liquidación (gratis)](${BASE}/calculadora-finiquito): cálculo conforme a la Ley Federal del Trabajo con operación y artículo`,
    `- [Conector de Nomira para Claude (MCP)](${BASE}/conector-claude): tesis del SJF, finiquitos y plazos dentro de Claude; servidor MCP en ${BASE}/mcp`,
    `- [App para celular](${BASE}/descargar)`,
    `- [Guías](${BASE}/guias)`,
    "",
  ];
  if (c?.paquetes.length) {
    l.push(`## Precios vigentes (MXN al mes, más IVA ${Number(c.iva_pct)}%; ${Number(c.descuento_anual_pct)}% de descuento pagando anual)`);
    for (const p of [...c.paquetes].sort((a, b) => Number(a.precio_mensual) - Number(b.precio_mensual)))
      l.push(`- ${p.nombre}: ${pesos(p.precio_mensual)} — ${p.modulos_incluidos} módulo(s) incluido(s), ${p.usuarios} usuario(s), ${p.almacenamiento_gb} GB`);
    l.push("", "Módulos adicionales:");
    for (const m of c.modulos) l.push(`- ${m.nombre}${m.precio_adicional ? `: ${pesos(m.precio_adicional)} al mes` : ""}${m.descripcion ? ` — ${m.descripcion}` : ""}`);
    l.push("", "Incluidos en todos los planes: clientes y cobranza, buscador de tesis, asistente con IA y Club Nomira.", "");
  }
  l.push("## Guías");
  for (const g of GUIAS) l.push(`- [${g.titulo}](${BASE}/guias/${g.slug}): ${g.resumen}`);
  l.push("", "## Preguntas frecuentes");
  for (const [p, r] of PREGUNTAS) l.push(`- ${p} ${r}`);
  l.push("", "## Contacto", "- Correo: hola@nomirasoft.com", `- Sitio: ${BASE}`, "");
  return new Response(l.join("\n"), { headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=3600" } });
}
