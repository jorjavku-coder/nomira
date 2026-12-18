import { ImageResponse } from "next/og";

export const alt = "Nomira — Software para despachos de abogados y notarías en México";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/** Imagen para compartir en redes y en resultados de búsqueda. */
export default function Imagen() {
  return new ImageResponse(
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: 80,
      background: "linear-gradient(135deg, #0B1E30 0%, #0F263C 55%, #0E7C77 100%)", color: "white", fontFamily: "sans-serif" }}>
      <div style={{ fontSize: 34, color: "#2DE2D4", fontWeight: 700, letterSpacing: 4 }}>NOMIRA</div>
      <div style={{ fontSize: 72, fontWeight: 800, lineHeight: 1.1, marginTop: 20, maxWidth: 950 }}>Software para despachos de abogados en México</div>
      <div style={{ fontSize: 32, marginTop: 28, color: "#CBD5E1", maxWidth: 1000 }}>Agenda · Finiquitos LFT · Tesis SJF · Portal para su cliente · Cobranza</div>
      <div style={{ fontSize: 30, marginTop: 40, color: "#2DE2D4", fontWeight: 700 }}>nomirasoft.com · Software para despachos en México</div>
    </div>,
    size,
  );
}
