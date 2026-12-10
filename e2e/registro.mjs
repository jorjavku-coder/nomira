// Sin prueba gratis (dic 2026): el sitio lleva a «Contratar» (/precios) o a «Agendar demo de 15 minutos»; los enlaces
// viejos a /prueba llegan a /precios con aviso; quien crea su cuenta (p. ej. desde una invitación) queda sin plan, con la
// pantalla para contratar. También: confirmación por código y recuperación de contraseña
// (correo en modo de prueba: se lee de STORAGE_DIR/correos_prueba).
// Uso: node e2e/registro.mjs [base] [capturas] [carpeta_correos]
import { createRequire } from "node:module";
import { mkdirSync, readdirSync, readFileSync } from "node:fs";
const { chromium } = createRequire(import.meta.url)("playwright");
const base = process.argv[2] || "http://localhost:3000";
const dir = process.argv[3] || "./capturas";
const buzon = process.argv[4] || "/tmp/alm_ev/correos_prueba";
mkdirSync(dir, { recursive: true });
const ok = (c, m) => { if (!c) throw new Error("FALLÓ: " + m); console.log("ok  " + m); };
const codigoPara = (email, asunto) => {
  const xs = readdirSync(buzon).filter((f) => f.endsWith(".json") || f.endsWith(".txt")).sort().reverse();
  for (const f of xs) {
    const t = readFileSync(`${buzon}/${f}`, "utf8");
    if (t.includes(email) && t.includes(asunto)) return /\b(\d{6})\b/.exec(t)[1];
  }
  throw new Error("no llegó el correo " + asunto);
};
const b = await chromium.launch();
const errores = [];
const ctx = await b.newContext({ viewport: { width: 1366, height: 900 } });
const p = await ctx.newPage();
p.on("pageerror", (e) => errores.push(String(e)));
const email = `laura${Date.now()}@despacho-prueba.test`;

// sitio: sin «prueba gratis»; llamados a Contratar y a la demo
await p.goto(base + "/");
ok(await p.getByText(/días gratis|prueba gratis|sin tarjeta/i).count() === 0, "la portada ya no ofrece prueba gratis");
await p.getByRole("link", { name: /Agendar demo de 15 minutos/ }).first().waitFor({ state: "attached" });
ok(true, "la portada ofrece la demo de 15 minutos");
await p.getByRole("link", { name: /^Contratar/ }).first().click();
await p.waitForURL(/\/precios/);
await p.getByText("Independiente Pensiones").first().waitFor();
ok(await p.getByText("Recomendado").count() >= 1, "precios: Independiente Pensiones recomendado");
ok(await p.getByText("Incluido en todos los planes").count() >= 1, "precios: núcleo incluido");
ok(await p.getByText(/Menos que MiDespacho/).count() === 1, "precios: comparación con MiDespacho");
ok(await p.getByText(/31 de marzo de 2027/).count() >= 1, "precios: mensaje de precio de lanzamiento");
await p.locator('[data-prueba="total"]').waitFor();
ok((await p.locator('[data-prueba="total"]').textContent()).includes("404.84"), "Independiente Pensiones: $349 + IVA = $404.84");
await p.screenshot({ path: `${dir}/rg-01-precios.png`, fullPage: true });
await p.goto(base + "/prueba");
await p.getByText(/La prueba gratis ya no está disponible/).waitFor();
ok(p.url().includes("/precios"), "un enlace viejo a /prueba lleva a precios con aviso");

// crear cuenta (llega con ?registro=1, p. ej. desde una invitación): queda sin plan
await p.goto(base + "/login?registro=1");
await p.getByRole("heading", { name: "Cree la cuenta de su despacho" }).waitFor();
await p.getByLabel("Despacho o notaría").fill("Despacho Prueba Ficticio");
await p.getByLabel("Su nombre").fill("Lic. Laura Ficticia");
await p.getByLabel("Celular (WhatsApp)").fill("55 1111 2222");
await p.getByLabel("Correo electrónico").fill(email);
await p.getByLabel("Contraseña (mínimo 10)").fill("Contrasena-Segura-9");
ok(await p.getByLabel("Asuntos, plazos y audiencias", { exact: true }).count() === 0, "el núcleo no se elige: va incluido");
for (const m of ["Finiquitos, liquidaciones y nómina", "AFORE y pensiones"]) await p.getByLabel(m, { exact: true }).check();
await p.getByLabel(/Acepto los/).check();
await p.screenshot({ path: `${dir}/rg-02-registro.png`, fullPage: true });
await p.getByRole("button", { name: "Crear mi cuenta" }).click();
await p.getByRole("heading", { name: /Confirme su correo|Revise su WhatsApp/ }).waitFor();
await p.getByLabel("Código de 6 dígitos").fill(codigoPara(email, "Confirme su correo"));
await p.getByRole("button", { name: "Confirmar y empezar" }).click();
await p.getByRole("heading", { name: "Elija su plan para empezar" }).waitFor();
ok(true, "cuenta creada sin prueba: pantalla para elegir plan");
ok(await p.getByRole("link", { name: "Ver planes y contratar" }).count() === 1, "botón a Precios");
await p.screenshot({ path: `${dir}/rg-03-sin-plan.png` });
await p.getByRole("button", { name: /Agendar demo de 15 minutos/ }).click();
await p.getByText(/Un asesor de Nomira le contactará/).waitFor();
ok(true, "pedir la demo llega a Ventas");

// recuperar contraseña
const q = await (await b.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
await q.goto(base + "/login");
await q.getByRole("button", { name: "¿Olvidó su contraseña?" }).click();
await q.getByLabel("Correo electrónico").fill(email);
await q.getByRole("button", { name: "Enviarme un código" }).click();
await q.getByText(/Si ese correo tiene cuenta/).waitFor();
await q.getByLabel("Código de 6 dígitos").fill(codigoPara(email, "Restablezca su contraseña"));
await q.getByLabel("Contraseña nueva (mínimo 10)").fill("Nueva-Contrasena-77");
await q.getByRole("button", { name: "Guardar contraseña" }).click();
await q.getByText("Listo. Ya puede entrar con su contraseña nueva.").waitFor();
await q.getByLabel("Correo electrónico").fill(email);
await q.getByLabel("Contraseña", { exact: true }).fill("Nueva-Contrasena-77");
await q.getByRole("button", { name: "Entrar", exact: true }).click();
await q.getByRole("heading", { name: "Elija su plan para empezar" }).waitFor();
ok(true, "recuperó su contraseña y entró con la nueva");
ok(errores.length === 0, "sin errores de JavaScript " + errores.join(" | "));
await b.close();
