import { api } from "@/lib/api";

/** Notificaciones en este celular o computadora (Web Push). */
export type EstadoPush = "no_compatible" | "requiere_instalar" | "bloqueadas" | "activas" | "inactivas";

const b64aBytes = (b64: string) => {
  const s = atob((b64 + "=".repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(s, (c) => c.charCodeAt(0));
};

const esIphone = () => /iphone|ipad|ipod/i.test(navigator.userAgent);
const instalada = () => window.matchMedia?.("(display-mode: standalone)").matches || (navigator as any).standalone === true;

async function registro(): Promise<ServiceWorkerRegistration> {
  return (await navigator.serviceWorker.getRegistration()) || navigator.serviceWorker.register("/sw.js");
}

export async function estadoPush(): Promise<EstadoPush> {
  if (typeof window === "undefined") return "no_compatible";
  if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
    return esIphone() && !instalada() ? "requiere_instalar" : "no_compatible";
  }
  if (Notification.permission === "denied") return "bloqueadas";
  const r = await navigator.serviceWorker.getRegistration();
  const s = r ? await r.pushManager.getSubscription() : null;
  return s ? "activas" : "inactivas";
}

export async function activarPush(): Promise<void> {
  const permiso = await Notification.requestPermission();
  if (permiso !== "granted") throw new Error("Para recibir avisos, permita las notificaciones de Nomira en su navegador.");
  const { clave } = await api.get("/push/clave");
  const r = await registro();
  await navigator.serviceWorker.ready;
  const s = (await r.pushManager.getSubscription()) || (await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64aBytes(clave) }));
  const j = s.toJSON();
  const dispositivo = esIphone() ? "iPhone" : /android/i.test(navigator.userAgent) ? "Android" : "Computadora";
  await api.post("/push/suscripcion", { endpoint: j.endpoint, keys: j.keys, dispositivo });
}

export async function desactivarPush(): Promise<void> {
  const r = await navigator.serviceWorker.getRegistration();
  const s = r ? await r.pushManager.getSubscription() : null;
  if (!s) return;
  await api.borrar("/push/suscripcion", { endpoint: s.endpoint }).catch(() => {});
  await s.unsubscribe();
}
