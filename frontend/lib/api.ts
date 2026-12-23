"use client";

const LLAVE = "qc_sesion";

export type Usuario = { id: number; nombre: string; email: string; rol: string; activo?: boolean; foto?: string | null; dos_pasos?: boolean };
export type Sesion = { token: string; usuario: Usuario; organizacion: string; modulos?: string[]; tipo?: string };
const EVENTO = "nomira-sesion";

export function leerSesion(): Sesion | null {
  if (typeof window === "undefined") return null;
  try {
    return JSON.parse(sessionStorage.getItem(LLAVE) || "null");
  } catch {
    return null;
  }
}
export function guardarSesion(s: Sesion | null) {
  if (s) sessionStorage.setItem(LLAVE, JSON.stringify(s));
  else sessionStorage.removeItem(LLAVE);
  if (typeof window !== "undefined") window.dispatchEvent(new Event(EVENTO));
}
/** Actualiza los datos del usuario (nombre, foto) y, si se da, el token; avisa al menú lateral. */
export function actualizarSesion(cambios: { usuario?: Usuario; token?: string }) {
  const s = leerSesion();
  if (!s) return;
  guardarSesion({ ...s, ...(cambios.token ? { token: cambios.token } : {}), usuario: { ...s.usuario, ...(cambios.usuario || {}) } });
}
export function alCambiarSesion(fn: () => void): () => void {
  window.addEventListener(EVENTO, fn);
  return () => window.removeEventListener(EVENTO, fn);
}

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string, public detalle?: any) {
    super(mensaje);
  }
}

function mensajeDe(detalle: any, estado: number): string {
  if (typeof detalle === "string") return detalle;
  if (detalle?.mensaje) return detalle.mensaje;
  if (Array.isArray(detalle)) return detalle.map((d) => `${(d.loc || []).slice(1).join(".")}: ${d.msg}`).join("; ");
  return `Error ${estado}`;
}

// Rutas de la API de cada módulo: si la sesión ya sabe que el módulo está inactivo, no se piden.
const RUTAS_MODULO: [string, RegExp][] = [
  ["nomina", /^\/(expedientes|catalogos|documentos|filas|recibos)(\/|\?|$)/],
  ["evidencia", /^\/evidencia(\/|\?|$)/],
  ["afore", /^\/afore(\/|\?|$)/],
  ["leads", /^\/leads(\/|\?|$)/],
  ["academia", /^\/academia(\/|\?|$)/],
  ["rh", /^\/rh(\/|\?|$)/],
  ["contratos", /^\/contratos(\/|\?|$)/],
];

async function pedir(ruta: string, init: RequestInit = {}): Promise<Response> {
  const s = leerSesion();
  const modulo = RUTAS_MODULO.find(([, re]) => re.test(ruta));
  if (s?.modulos && modulo && !s.modulos.includes(modulo[0])) {
    throw new ErrorApi(403, "Este módulo no está activo para su organización.");
  }
  const publica = ruta.startsWith("/auth/") || ruta === "/publico" || (ruta === "/solicitudes" && init.method === "POST" && !s);
  if (!s && !publica) {
    if (typeof window !== "undefined" && window.location.pathname !== "/login") window.location.href = "/login";
    throw new ErrorApi(401, "Inicie sesión para continuar.");
  }
  const headers = new Headers(init.headers);
  if (s) headers.set("Authorization", `Bearer ${s.token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const r = await fetch(`/api${ruta}`, { ...init, headers, cache: "no-store" });
  if (r.status === 401 && !ruta.startsWith("/auth/login")) {
    guardarSesion(null);
    if (typeof window !== "undefined" && window.location.pathname !== "/login") window.location.href = "/login";
  }
  if (!r.ok) {
    let detalle: any = null;
    try {
      detalle = (await r.json()).detail;
    } catch {}
    if (r.status === 402 && detalle?.codigo === "prueba_terminada" && typeof window !== "undefined") window.dispatchEvent(new Event("nomira:prueba-terminada"));
    throw new ErrorApi(r.status, mensajeDe(detalle, r.status), detalle);
  }
  return r;
}

export const api = {
  get: async <T = any>(ruta: string): Promise<T> => (await pedir(ruta)).json(),
  post: async <T = any>(ruta: string, cuerpo?: unknown): Promise<T> =>
    (await pedir(ruta, { method: "POST", body: JSON.stringify(cuerpo ?? {}) })).json(),
  patch: async <T = any>(ruta: string, cuerpo: unknown): Promise<T> =>
    (await pedir(ruta, { method: "PATCH", body: JSON.stringify(cuerpo) })).json(),
  borrar: async <T = any>(ruta: string, cuerpo?: unknown): Promise<T> =>
    (await pedir(ruta, { method: "DELETE", ...(cuerpo === undefined ? {} : { body: JSON.stringify(cuerpo) }) })).json(),
  put: async <T = any>(ruta: string, cuerpo: unknown): Promise<T> =>
    (await pedir(ruta, { method: "PUT", body: JSON.stringify(cuerpo) })).json(),
  subirPut: async <T = any>(ruta: string, datos: FormData): Promise<T> => (await pedir(ruta, { method: "PUT", body: datos })).json(),
  subir: async <T = any>(ruta: string, datos: FormData): Promise<T> => (await pedir(ruta, { method: "POST", body: datos })).json(),
  blob: async (ruta: string, init: RequestInit = {}): Promise<{ blob: Blob; nombre: string | null; encabezados: Headers }> => {
    const r = await pedir(ruta, init);
    const cd = r.headers.get("Content-Disposition") || "";
    return { blob: await r.blob(), nombre: /filename="([^"]+)"/.exec(cd)?.[1] ?? null, encabezados: r.headers };
  },
  descargar: async (ruta: string, respaldo: string) => {
    const { blob, nombre } = await api.blob(ruta);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = nombre || respaldo;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  },
};

/** Importes: llegan como texto decimal exacto; aquí solo se les da formato (sin aritmética). */
export function mxn(v: string | null | undefined): string {
  if (v === null || v === undefined || v === "") return "—";
  const neg = v.startsWith("-");
  const [ent, dec = "00"] = v.replace("-", "").split(".");
  return `${neg ? "-" : ""}$${ent.replace(/\B(?=(\d{3})+(?!\d))/g, ",")}.${dec.padEnd(2, "0")}`;
}

export function fecha(iso: string | null | undefined): string {
  if (!iso) return "—";
  // Con hora (p. ej. 2026-11-18T02:10:00+00:00) es un instante: se muestra el día en la hora local,
  // no el de UTC. Sin hora (2026-11-17) es una fecha de calendario: se muestra tal cual.
  if (iso.length > 10) return new Date(iso).toLocaleDateString("es-MX", { day: "2-digit", month: "2-digit", year: "numeric" });
  const [a, m, d] = iso.split("-");
  return `${d}/${m}/${a}`;
}

export function fechaHora(iso: string | null | undefined): string {
  if (!iso) return "—";
  const f = new Date(iso);
  return f.toLocaleString("es-MX", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

export const ESTADOS: Record<string, { texto: string; clase: string }> = {
  nuevo: { texto: "Nuevo", clase: "bg-slate-100 text-slate-700" },
  procesando: { texto: "Procesando", clase: "bg-blue-100 text-blue-800" },
  pendiente_revision: { texto: "Pendiente de revisión", clase: "bg-amber-100 text-amber-800" },
  validado: { texto: "Validado", clase: "bg-emerald-100 text-emerald-800" },
  error: { texto: "Error", clase: "bg-red-100 text-red-800" },
  borrador: { texto: "Borrador", clase: "bg-amber-100 text-amber-800" },
  activo: { texto: "Activo", clase: "bg-emerald-100 text-emerald-800" },
  archivado: { texto: "Archivado", clase: "bg-slate-100 text-slate-600" },
  pendiente: { texto: "Pendiente", clase: "bg-amber-100 text-amber-800" },
  procesado: { texto: "Procesado", clase: "bg-emerald-100 text-emerald-800" },
  con_prestaciones: { texto: "Con prestaciones", clase: "bg-emerald-100 text-emerald-800" },
  cero: { texto: "$0.00 autorizado", clase: "bg-slate-200 text-slate-700" },
  faltante: { texto: "Faltante", clase: "bg-red-100 text-red-800" },
};

/** Fecha local (AAAA-MM-DD) del navegador. No use toISOString(): da la fecha de UTC (de noche ya es «mañana»). */
export function hoyLocal(d: Date = new Date()): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
