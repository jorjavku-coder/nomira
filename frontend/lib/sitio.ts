/** Datos del sitio público compartidos entre páginas de servidor (SEO, JSON-LD, llms.txt) y componentes. */

export const PREGUNTAS: [string, string][] = [
  ["¿Mis clientes pueden ver cómo va su asunto?", "Sí, con el Portal del cliente (Connect): usted publica las etapas de cada asunto y su cliente las consulta desde el celular, sin app ni cuenta. También le puede escribir por ahí. Usted decide qué se comparte; las notas internas nunca se muestran."],
  ["¿Tengo que instalar algo?", "No. Nomira funciona desde el navegador en computadora, tableta o celular, y se puede instalar como app en Android y iPhone desde nomirasoft.com/descargar."],
  ["¿Tengo que contratar todos los módulos?", "No. Todos los planes traen asuntos y plazos, clientes y cobranza, registro de horas, portal del cliente, asistente IA y buscador de tesis; usted suma solo las especialidades que use. Apagar un módulo no borra su información."],
  ["¿La inteligencia artificial inventa tesis?", "No. Solo puede citar tesis de la biblioteca de Nomira, copiada de fuentes oficiales de la SCJN. Si escribe una que no puede verificar, Nomira la elimina y se lo avisa."],
  ["¿Quién puede ver mis expedientes?", "Solo los usuarios de su despacho. Ni otras empresas ni el equipo de Nomira tienen acceso a sus expedientes ni a sus documentos."],
  ["¿Qué tan segura está mi información?", "Cada despacho ve solo lo suyo, todo viaja cifrado, las contraseñas se guardan protegidas, puede activar la verificación en dos pasos y los datos sensibles (CURP, NSS) se guardan cifrados. Queda registro de quién hizo qué y cuándo."],
  ["¿Nomira decide si mi cliente tiene derecho?", "No. Nomira lee, organiza y señala lo que hay que revisar. La valoración jurídica y las decisiones son siempre del abogado."],
  ["¿Sirve para notarías?", "Sí, con el módulo de Escrituración. No sustituye el protocolo electrónico, la firma notarial, el timbrado ni los avisos a la UIF."],
  ["¿Puedo cobrar y facturar a mis clientes?", "Sí, con sus propias cuentas de Stripe y Facturapi: ligas de pago por WhatsApp y facturas CFDI 4.0. El dinero llega directo a su cuenta."],
  ["¿Hay prueba gratis?", "Sí, sin tarjeta: cree su cuenta y elija hasta 3 especialidades para probarlas con todo lo incluido. Al terminar la prueba su información se conserva; para seguir, elija su plan en Precios o pida ayuda a un asesor."],
  ["¿Cuánto cuesta si somos varios abogados?", "Nomira se paga por despacho, no por abogado: el plan Despacho incluye 5 usuarios, Medio 12 y Premium 40."],
  ["Ya pago ChatGPT o Claude, ¿me cobran aparte la IA?", "No. Cada plan trae usos del asistente según su tamaño, sin costo extra. No sustituye a ChatGPT: conoce sus asuntos y plazos y solo cita tesis reales. Si usa Claude, puede conectarlo gratis a Nomira."],
];

/** Preguntas frecuentes que llevan a una página con más detalle. */
export const ENLACES_PREGUNTAS: Record<string, [string, string]> = {
  "¿Qué tan segura está mi información?": ["/seguridad", "Todo sobre seguridad →"],
};
