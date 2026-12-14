# Correo de avisos: cómo activarlo

Cada despacho tiene una dirección como `avisos-3f9a1c07be@avisos.nomirasoft.com`. El abogado pone una regla en su correo
para reenviar ahí las notificaciones electrónicas del tribunal; Nomira las coteja con sus expedientes vigilados y avisa.
Nomira solo acepta correos que vengan de un dominio `.gob.mx` o de un usuario del propio despacho, y solo guarda los
fragmentos donde aparece un expediente vigilado.

## Opción recomendada: Resend (ya se usa para enviar correos; no hay que tocar el DNS)

1. Resend → **Emails → Receiving** → copie su dominio de recepción, del tipo `xxxxxx.resend.app`
   (más adelante se puede usar `avisos.nomirasoft.com` agregando su registro MX en HostGator).
2. Resend → **Webhooks → Add webhook** → URL `https://nomirasoft.com/api/correo-entrante/resend`,
   evento `email.received`. Copie el *signing secret* (empieza con `whsec_`).
3. Render → nomira-demo → Environment:
   - `CORREO_ENTRANTE_DOMINIO` = el dominio del paso 1 (sin @).
   - `RESEND_WEBHOOK_SECRETO` = el signing secret del paso 2. No lo comparta.
   - `RESEND_API_KEY_RECEPCION` = una llave nueva de Resend con **acceso completo** (la de envío, «solo envío», no puede leer los correos recibidos y conviene dejarla así).
4. Guarde: Render vuelve a publicar Nomira y la dirección aparece en Asuntos y plazos → Estrados.

## Otra opción: proveedor propio con secreto compartido



| Variable | Valor |
|---|---|
| `CORREO_ENTRANTE_DOMINIO` | `avisos.nomirasoft.com` |
| `CORREO_ENTRANTE_SECRETO` | una frase larga y aleatoria (la misma que va en el Worker). No la comparta. |

Mientras falte cualquiera de las dos, Nomira no muestra la dirección y el webhook responde 503.

### Recibir el correo con Cloudflare Email Routing (si el DNS estuviera en Cloudflare)

Requiere que el DNS de `nomirasoft.com` esté en Cloudflare.

1. Cloudflare → nomirasoft.com → **Email → Email Routing** → active el subdominio `avisos.nomirasoft.com`
   (Cloudflare agrega los registros MX).
2. **Workers & Pages → Create → Worker** con el código de abajo. En *Settings → Variables* agregue el secreto
   `NOMIRA_SECRETO` (el mismo valor que `CORREO_ENTRANTE_SECRETO`).
3. Email Routing → **Routing rules → Catch-all** del subdominio → acción *Send to a Worker* → el Worker.

```js
import PostalMime from "postal-mime";

export default {
  async email(message, env) {
    const correo = await PostalMime.parse(message.raw);
    const aBase64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)));
    const cuerpo = {
      to: [message.to],
      from: message.from,
      subject: correo.subject || "",
      text: correo.text || "",
      html: correo.html || "",
      attachments: (correo.attachments || [])
        .filter((a) => (a.mimeType || "").includes("pdf"))
        .map((a) => ({ filename: a.filename, content_type: a.mimeType, content: aBase64(a.content) })),
    };
    await fetch("https://nomirasoft.com/api/correo-entrante", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Nomira-Secreto": env.NOMIRA_SECRETO },
      body: JSON.stringify(cuerpo),
    });
  },
};
```

(El Worker necesita el paquete `postal-mime`: `npm i postal-mime` en el proyecto del Worker.)

## Alternativa: Postmark Inbound

Postmark → Servers → Inbound → dominio `avisos.nomirasoft.com` y webhook
`https://nomirasoft.com/api/correo-entrante`. Postmark no permite encabezados propios en el webhook de entrada,
así que esta opción requiere un pequeño intermediario (como el Worker) que agregue `X-Nomira-Secreto`.
Nomira acepta tal cual el JSON de Postmark (`ToFull`, `From`, `Subject`, `TextBody`, `HtmlBody`, `Attachments`).

## Probar

En Nomira → Asuntos y plazos → Estrados copie su dirección, vigile un expediente y reenvíe desde su correo
(el que usa en Nomira) un mensaje que contenga ese número de expediente. Debe aparecer en «Publicaciones» con
origen «correo».
