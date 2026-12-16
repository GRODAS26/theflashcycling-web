# TheFlashCycling · reglas para Claude

Web estática de https://theflashcycling.com. Este repo ES la web: cada push a `main` pasa los tests,
ejecuta `python fuente/build.py .` y publica en GitHub Pages. Lee `README.md` (funcionamiento) y
`SEGURIDAD.md` (dominio IONOS + Cloudflare) antes de tocar nada.

## Idioma y estilo
- Todo en español. Respuestas cortas y directas.
- Noticias: titular informativo sin mayúsculas ni emojis, entradilla de 1-2 frases, 4-8 párrafos,
  sin hashtags ni emojis. Entrevistas con preguntas en `<h2>`; listas en `<ul><li>`.

## Qué se edita y cómo
- Noticias: solo con `python3 fuente/noticias.py` (`pendientes`, `publicar CODIGO texto.json`, `descartar CODIGO "motivo"`).
  No edites a mano `fuente/noticias.json` ni muevas archivos de `fuente/instagram/`.
- Equipos: solo con `python3 fuente/equipos.py` (ejecútalo sin argumentos para ver las órdenes). A mano solo
  para añadir un equipo nuevo al final de `equipos` en `fuente/equipos.json`.
- Portada semanal: `fuente/portada.json`, eligiendo foto de `fuente/portadas.json`.
- No subas ficheros generados: `noticias/*/`, `index.html`, `sitemap.xml` y demás páginas los regenera la
  publicación; `equipos/` y `corredores/` están en `.gitignore`.

## Reglas de datos
- Cada dato (corredor, baja, resultado, perfil, trayectoria) lleva la URL de una fuente que lo confirme. Sin fuente, no se añade.
- Rumores con `--no-oficial` y citando dónde se publicó. Opiniones del post, atribuidas a TheFlashCycling.
- Homónimos: comprueba que la ficha externa es el mismo corredor; si hay duda, no se añade.
- Fotos de corredores: nunca descargarlas; solo las que envíe el equipo o el corredor con permiso.

## Antes de hacer push
`python3 -m unittest discover -s tests` y `python3 fuente/build.py .` sin errores; después deshaz lo generado
(`git checkout -- noticias index.html calendario creditos foro cuenta baja admin normas privacidad flashback-dr sitemap.xml; git clean -fd noticias`).

## Servicios fuera del repo
Supabase (foro, cuentas, comentarios; `js/config.js`), Brevo (resumen diario), app de Meta/Instagram
(secretos `IG_TOKEN`, `META_APP_ID`, `META_APP_SECRET`, `GH_PAT`), Google AdSense, IONOS y Cloudflare.
