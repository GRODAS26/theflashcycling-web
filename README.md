# TheFlashCycling · web

Web estática de TheFlashCycling y FlashBack.DR, publicada con GitHub Pages.

## Cómo funciona

1. **Instagram → GitHub** (`.github/workflows/instagram.yml`, cada 4 horas).
   `scripts/instagram_sync.py` usa la API oficial de Instagram (token en el secreto `IG_TOKEN`)
   y deja cada post nuevo en `fuente/instagram/pendientes/<CODIGO>.json`, con la portada en
   `contenido/imagenes/ig-<CODIGO>.jpg` y las diapositivas en `fuente/instagram/diapositivas/<CODIGO>/`.
2. **Claude redacta** (tarea programada diaria). Lee los pendientes, mira las diapositivas, busca
   contexto con fuentes, añade la noticia al principio de `fuente/noticias.json`, mueve el pendiente
   a `fuente/instagram/procesados/` y hace push.
3. **GitHub → web** (`.github/workflows/web.yml`, en cada push a `main`). Ejecuta
   `python fuente/build.py .`, que genera las páginas de noticias, el listado, el bloque
   «Últimas noticias» de la portada, `sitemap.xml` y `robots.txt`, y publica en GitHub Pages.
4. **Token** (`.github/workflows/renovar-token.yml`, cada lunes). Renueva el token de Instagram
   antes de que caduque (60 días) y lo guarda en `IG_TOKEN`. Necesita el secreto `GH_PAT`.

## Configuración (Settings del repositorio)

| Dónde | Nombre | Valor |
|---|---|---|
| Secrets → Actions | `IG_TOKEN` | Token de la API de Instagram (inicio de sesión unificado de Meta) |
| Secrets → Actions | `META_APP_ID` / `META_APP_SECRET` | Identificador y clave secreta de la app de Meta (para renovar el token) |
| Secrets → Actions | `GH_PAT` | Token de GitHub de grano fino, solo este repo, permiso *Secrets: Read and write* |
| Variables → Actions | `SITE_URL` | `https://tudominio.com` |
| Variables → Actions | `DOMINIO` | `tudominio.com` |
| Pages | Source | **GitHub Actions** |

## Tareas manuales

- **Importar todo el historial de Instagram:** Actions → «Sincronizar Instagram» → *Run workflow*
  con «Recorrer todo el historial» marcado. A los posts de más de 45 días solo se les baja la portada.
- **Editar una noticia:** cambia su entrada en `fuente/noticias.json` y haz push; la web se regenera sola.
- **Probar en local:** `python fuente/build.py .` y abre `index.html`.
