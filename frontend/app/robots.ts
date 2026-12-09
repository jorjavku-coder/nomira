import type { MetadataRoute } from "next";

const PRIVADO = ["/app", "/inicio", "/rh", "/mi-rh", "/plataforma", "/api/", "/propuesta", "/portal", "/subir", "/seguimiento", "/firmar", "/mi-asunto",
  "/connect", "/club", "/premios", "/invita"];
// Buscadores con IA: se les permite leer el sitio público (no las áreas privadas) para que puedan recomendar Nomira.
const IA = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User",
  "Google-Extended", "Applebot-Extended", "Bingbot", "CCBot"];

export default function robots(): MetadataRoute.Robots {
  const permitir = ["/", "/app/icono-192.png", "/app/icono-512.png", "/llms.txt"];
  return {
    rules: [
      { userAgent: "*", allow: permitir, disallow: PRIVADO },
      { userAgent: IA, allow: permitir, disallow: PRIVADO },
    ],
    sitemap: "https://nomirasoft.com/sitemap.xml",
    host: "https://nomirasoft.com",
  };
}
