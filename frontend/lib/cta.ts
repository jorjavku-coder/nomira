/** Llamados a la acción del sitio público. La prueba gratis (dic 2026: 2 días) se configura en Panel → Comercial;
 *  las páginas que leen /api/publico muestran «Pruébelo gratis» solo si está abierta. */
export const CONTRATAR = "/precios";
export const TEXTO_CONTRATAR = "Contratar";
export const PRUEBA = "/login?registro=1";
export const DESDE = "$279";
export const FUNDADOR = "Precio de lanzamiento: contrate antes del 31 de marzo de 2027 y conserve este precio 12 meses.";

/** Texto del botón de prueba según los días configurados (o null si no hay prueba abierta). */
export function textoPrueba(pub: { permitir_registro?: boolean; dias_prueba?: number } | null | undefined): string | null {
  const d = pub?.permitir_registro ? pub?.dias_prueba || 0 : 0;
  return d > 0 ? `Pruébelo ${d} ${d === 1 ? "día" : "días"} gratis` : null;
}
