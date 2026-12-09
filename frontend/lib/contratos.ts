export const ESTADO_CT: Record<string, string> = {
  borrador: "bg-amber-100 text-amber-800", en_firma: "bg-blue-100 text-blue-800", firmado: "bg-emerald-100 text-emerald-800",
  rechazado: "bg-red-100 text-red-800", cancelado: "bg-slate-200 text-slate-600",
};
export const fechaHora = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleString("es-MX", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "";
