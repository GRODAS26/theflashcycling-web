# Mudanza de GitHub Pages a Cloudflare Pages

**Por qué:** las condiciones de GitHub Pages no permiten usarlo como alojamiento gratuito de un negocio
online, y la web vende publicidad en `/anunciate/`. Cloudflare Pages (plan Free) no pone esa limitación,
y el DNS de theflashcycling.com ya está en Cloudflare.

**Qué cambia:** solo dónde se aloja la web. El repo, `fuente/build.py`, la rutina diaria de noticias
(publica al fusionar en `main`), Supabase, Brevo, Instagram y AdSense siguen igual.

**Límites del plan Free** (developers.cloudflare.com/pages/platform/limits): 500 publicaciones al mes,
20.000 archivos por web, 25 MiB por archivo, tráfico ilimitado. La web tiene ~1.000 archivos y ninguno
pasa de 5 MB.

## Paso 1 · Preparar Cloudflare (Gabriel, 10 min, no afecta a la web)
1. **Cloudflare → Workers & Pages → Create → Pages → Upload assets** (subida directa, sin conectar Git).
   Nombre del proyecto: `theflashcycling`. Sube cualquier carpeta vacía o un `index.html` de prueba.
2. **Account ID:** Workers & Pages → panel derecho → copia el *Account ID*.
3. **Token:** My Profile → API Tokens → Create Token → plantilla *Edit Cloudflare Workers*, o personalizado
   con el permiso *Account → Cloudflare Pages → Edit*. Copia el token.
4. **GitHub → Settings → Secrets → Actions:** crea `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID`.

## Paso 2 · Probar (no afecta a la web)
1. GitHub → Actions → «Publicar en Cloudflare Pages» → *Run workflow*.
2. Abre `https://theflashcycling.pages.dev` y revisa portada, una noticia, equipos, foro, inicio de sesión
   y `/anunciate/`. El foro y las cuentas usan Supabase: si en Supabase → Authentication → URL Configuration
   hay URLs permitidas, añade `https://theflashcycling.pages.dev` para la prueba.

## Paso 3 · Cambiar el dominio (aquí sí cambia la web; se puede deshacer)
1. Cloudflare → DNS de theflashcycling.com: apunta (captura de pantalla) los 4 A, 4 AAAA y el CNAME `www`
   de GitHub, y bórralos. No toques MX, TXT ni los CNAME de correo.
2. Workers & Pages → `theflashcycling` → Custom domains → añade `theflashcycling.com` y `www.theflashcycling.com`.
   Cloudflare crea los registros solo. En 1-5 minutos la web sale desde Cloudflare Pages.
3. Las cabeceras de seguridad (Transform Rule de SEGURIDAD.md) y el WAF siguen funcionando igual.
4. En el repo: en `cloudflare.yml` añadir `push: branches: [main]` y borrar `web.yml` (lo hace Claude).
5. GitHub → Settings → Pages → *Unpublish site* y quitar el dominio personalizado.

**Volver atrás:** quita los dominios en Pages y vuelve a crear los registros apuntados en 3.1
(A/AAAA a 185.199.108-111.153 y 2606:50c0:8000-8003::153, CNAME `www → grodas26.github.io`).
