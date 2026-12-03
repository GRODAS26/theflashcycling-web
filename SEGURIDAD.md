# Seguridad de theflashcycling.com

## Cloudflare (cortafuegos, bots y cabeceras)

### Orden de activación
1. **IONOS → theflashcycling.com → DNS → DNSSEC → Desactivar.** Hay que hacerlo ANTES de cambiar los servidores de nombres, o el dominio deja de funcionar.
2. **Cloudflare → Añadir dominio** `theflashcycling.com`, plan **Free**. Revisa que importe: 4 registros A y 4 AAAA en `@` (185.199.x.153 / 2606:50c0:800x::153), CNAME `www → grodas26.github.io` y los registros de correo de IONOS.
   - A, AAAA y www: **Proxied** (nube naranja).
   - MX, TXT y CNAME de correo (_dmarc, s1/s2-ionos._domainkey, autodiscover, _domainconnect): **DNS only** (nube gris).
3. **IONOS → theflashcycling.com → ⋮ → Servidores de nombres → personalizados**: los dos que da Cloudflare (`xxx.ns.cloudflare.com`).
4. Espera el correo de Cloudflare «tu dominio está activo».

### Ajustes en Cloudflare
- **SSL/TLS → Overview:** modo **Full** (no «Flexible»: con Flexible la web entra en bucle).
- **SSL/TLS → Edge Certificates:** Always Use HTTPS **ON**, Minimum TLS **1.2**, Automatic HTTPS Rewrites **ON**.
  Al cabo de una semana sin problemas: HSTS **ON** (max-age 6 meses, includeSubDomains, sin preload).
- **Security → Bots:** Bot Fight Mode **ON**.
- **Security → WAF → Managed rules:** Cloudflare Free Managed Ruleset **ON**.
- **Security → Settings:** Security level **Medium**; Browser Integrity Check **ON**.
- **DNS → Settings → DNSSEC → Enable** y copiar el registro DS en IONOS (si IONOS lo permite para servidores externos).

### Cabeceras de seguridad
**Rules → Transform Rules → Modify Response Header → Create rule** · «All incoming requests» · *Set static*:

| Cabecera | Valor |
|---|---|
| `Content-Security-Policy` (incluye Google AdSense) | `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net https://challenges.cloudflare.com https://*.googlesyndication.com https://*.google.com https://*.googletagservices.com https://*.doubleclick.net https://*.gstatic.com https://*.adtrafficquality.google https://fundingchoicesmessages.google.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self'; connect-src 'self' https://*.supabase.co wss://*.supabase.co https:; frame-src https://challenges.cloudflare.com https:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'; upgrade-insecure-requests` |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=(), payment=()` |
| `Cross-Origin-Opener-Policy` | `same-origin` |

Comprobación: securityheaders.com → `https://theflashcycling.com` (objetivo: A).

> Si alguna vez se añade un script o servicio externo nuevo a la web, hay que añadir su dominio al
> `Content-Security-Policy` o el navegador lo bloqueará.

### Nota sobre GitHub Pages
Con Cloudflare delante, GitHub puede mostrar «DNS check unsuccessful» en Settings → Pages. Es normal: la web sigue funcionando porque Cloudflare está en modo **Full**. No pulses «Remove» en el dominio.

## Cuentas
- Verificación en dos pasos en GitHub, IONOS, Cloudflare, Meta, Gmail (y Supabase/Brevo cuando existan).
- IONOS: **Domain Guard ON** en theflashcycling.com y theflashcycling.es.
- GitHub → Settings → Advanced Security: **Dependabot alerts** y **Secret scanning** ON.
- Nunca pegar tokens ni claves en chats o correos; solo en GitHub → Secrets.
