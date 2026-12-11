/** Lectura del catálogo público de materias (sitio web). El catálogo vive en el backend (services/materias.py). */
export async function pedirMaterias(ruta = ""): Promise<any | null> {
  const api = process.env.API_INTERNAL_URL || "http://127.0.0.1:8000";
  try {
    const r = await fetch(`${api}/api/publico/materias${ruta}`, { next: { revalidate: 3600 } });
    return r.ok ? await r.json() : r.status === 404 ? { noExiste: true } : null;
  } catch { return null; }
}
export const DIAS: Record<string, string> = { habiles: "días hábiles", naturales: "días naturales", horas: "horas" };
