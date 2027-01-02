# TheFlashCycling · web

Web estática de TheFlashCycling y FlashBack.DR, publicada con Cloudflare Pages.

## Cómo funciona

1. **Instagram → GitHub** (`.github/workflows/instagram.yml`, cada 4 horas).
   `scripts/instagram_sync.py` usa la API oficial de Instagram (token en el secreto `IG_TOKEN`)
   y deja cada post nuevo en `fuente/instagram/pendientes/<CODIGO>.json`, con la portada en
   `contenido/imagenes/ig-<CODIGO>.jpg` y las diapositivas en `fuente/instagram/diapositivas/<CODIGO>/`.
2. **Claude redacta** (tarea programada diaria). Lee los pendientes, mira las diapositivas, busca
   contexto con fuentes y redacta. Lo mecánico lo hace `fuente/noticias.py` (con tests en `tests/`):
   `pendientes` da el orden de trabajo, `publicar CODIGO texto.json` añade la noticia al principio de
   `fuente/noticias.json` y retira el pendiente, y `descartar CODIGO "motivo"` lo retira sin publicar.
3. **GitHub → web** (`.github/workflows/cloudflare.yml`, en cada push a `main`). Ejecuta
   `python fuente/build.py .`, que genera las páginas de noticias, el listado, el bloque
   «Últimas noticias» de la portada, `sitemap.xml` y `robots.txt`, y publica en Cloudflare Pages.
4. **Token** (`.github/workflows/renovar-token.yml`, cada lunes). Renueva el token de Instagram
   antes de que caduque (60 días) y lo guarda en `IG_TOKEN`. Necesita el secreto `GH_PAT`.

## Comunidad: foro, comentarios y resumen diario

- **Foro** (`/foro/`), **cuenta** (`/cuenta/`), **comentarios** en cada noticia, **baja** (`/baja/`) y **moderación** (`/admin/`):
  `js/comunidad.js` con Supabase. Sin configurar, el foro muestra «abre muy pronto» y los comentarios no aparecen.
- **Base de datos:** `supabase/esquema.sql` (tablas, permisos y límites). Pasos completos en `supabase/CONFIGURAR.md`.
- **Estadísticas** (`/estadisticas/`, solo administración): contador propio `js/visitas.js` sin cookies + `supabase/estadisticas.sql`. Ver `supabase/CONFIGURAR.md`, paso 5.
- **Resumen diario** (`.github/workflows/resumen.yml`, 08:07): `scripts/resumen_diario.py` envía con Brevo las
  noticias y anuncios nuevos a quien lo haya activado, con su enlace de baja.
- **Portada semanal:** `fuente/portada.json` (foto + noticia de la semana), elegida cada lunes entre `fuente/portadas.json`.

## Equipos élite y sub-23

- `fuente/equipos.json`: los 20 equipos con derecho a la Copa de España, en orden de ranking, con plantilla,
  salidas, resultados y destacados por corredor. Cada línea lleva la URL de su fuente.
- Fichas de corredor sin resultados, palmarés ni trayectoria (2+ equipos): `noindex`, fuera del sitemap y sin anuncios hasta que tengan datos.
- `fuente/equipos.py`: valida los datos y los modifica desde la línea de órdenes (`estado`, `corredor`, `baja`,
  `resultado`, `destacado`). Tests en `tests/test_equipos.py`.
- `build.py` genera `/equipos/`, una página por equipo y otra por corredor (`/corredores/`), con sus noticias
  enlazadas automáticamente. Esas carpetas se generan al publicar y no se guardan en el repo.
- La tarea programada añade fichajes y resultados al publicar noticias y, cada lunes, busca resultados oficiales
  y completa las plantillas de los primeros equipos del ranking.

## Configuración (Settings del repositorio)

| Dónde | Nombre | Valor |
|---|---|---|
| Secrets → Actions | `IG_TOKEN` | Token de la API de Instagram (inicio de sesión unificado de Meta) |
| Secrets → Actions | `META_APP_ID` / `META_APP_SECRET` | Identificador y clave secreta de la app de Meta (para renovar el token) |
| Secrets → Actions | `GH_PAT` | Token de GitHub de grano fino, solo este repo, permiso *Secrets: Read and write* |
| Variables → Actions | `SITE_URL` | `https://tudominio.com` |
| Variables → Actions | `DOMINIO` | `tudominio.com` |
| Variables → Actions | `PUBLICIDAD_EMAIL` | Correo para marcas en `/anunciate/` (por defecto, el de contacto) |
| Cloudflare | Secretos `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID` | Ver MUDANZA.md |

## Tareas manuales

- **Importar todo el historial de Instagram:** Actions → «Sincronizar Instagram» → *Run workflow*
  con «Recorrer todo el historial» marcado. A los posts de más de 45 días solo se les baja la portada.
- **Editar una noticia:** cambia su entrada en `fuente/noticias.json` y haz push; la web se regenera sola.
- **Probar en local:** `python fuente/build.py .` y abre `index.html`.
