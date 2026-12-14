// Enviar a Nomira: manda el texto visible de la pestaña activa (el portal judicial donde el abogado ya entró con su
// firma) al cotejo de Nomira. Solo actúa cuando el abogado pulsa el botón (permiso activeTab).
const SERVIDOR = "https://nomirasoft.com";
const $ = (id) => document.getElementById(id);

function mostrar(llave) {
  $("configurar").hidden = !!llave;
  $("listo").hidden = !llave;
}

function aviso(clase, html) {
  $("resultado").className = clase;
  $("resultado").innerHTML = html;
}

function esc(t) {
  const d = document.createElement("div");
  d.textContent = t == null ? "" : String(t);
  return d.innerHTML;
}

chrome.storage.local.get("llave", ({ llave }) => mostrar(llave));

$("guardar").addEventListener("click", () => {
  const llave = $("llave").value.trim();
  if (!llave.startsWith("nmx_ext_")) { alert("La llave empieza con nmx_ext_. Cópiela completa desde Nomira."); return; }
  chrome.storage.local.set({ llave }, () => mostrar(llave));
});

$("olvidar").addEventListener("click", () => chrome.storage.local.remove("llave", () => { $("llave").value = ""; mostrar(null); }));

$("enviar").addEventListener("click", async () => {
  const boton = $("enviar");
  boton.disabled = true;
  boton.textContent = "Enviando…";
  aviso("", "");
  try {
    const { llave } = await chrome.storage.local.get("llave");
    const [pestana] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!pestana || !/^https?:/.test(pestana.url || "")) throw new Error("Abra primero la página de su portal judicial.");
    // Texto de la página y de sus marcos (muchos portales muestran la lista dentro de un iframe).
    const partes = await chrome.scripting.executeScript({
      target: { tabId: pestana.id, allFrames: true },
      func: () => (document.body ? document.body.innerText : ""),
    });
    const texto = partes.map((p) => p.result || "").join("\n").slice(0, 2000000);
    if (texto.trim().length < 5) throw new Error("La página no tiene texto que enviar (¿es una imagen o un PDF sin texto?).");
    const r = await fetch(`${SERVIDOR}/api/extension/enviar`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${llave}` },
      body: JSON.stringify({ texto, url: pestana.url, titulo: pestana.title }),
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : `Nomira respondió ${r.status}.`);
    if (!j.encontrados) {
      aviso("ok", `Revisé ${j.revisados} expediente(s) vigilado(s): ninguno aparece en esta página.`);
    } else {
      const lista = (j.nuevas || []).map((p) => `<li>${esc(p.asunto || "")} · Exp. ${esc(p.expediente || "")}</li>`).join("");
      aviso("ok", `<b>${j.nuevas.length} publicación(es) nueva(s)</b>${j.ya_registradas ? ` y ${j.ya_registradas} que ya tenía` : ""}.` +
        (lista ? `<ul>${lista}</ul>` : "") + `<p class="nota"><a href="${SERVIDOR}/agenda/estrados" target="_blank">Ver en Nomira →</a></p>`);
    }
  } catch (e) {
    aviso("error", esc(e.message || e));
  } finally {
    boton.disabled = false;
    boton.textContent = "Enviar esta página a Nomira";
  }
});
