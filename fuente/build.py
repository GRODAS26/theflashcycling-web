#!/usr/bin/env python3
"""Genera las noticias de TheFlashCycling a partir de fuente/noticias.json.

Uso:  python3 fuente/build.py [carpeta_de_la_web]

Rehace:
  - noticias/<slug>/index.html para cada noticia del JSON
  - noticias/index.html (listado completo, de la más reciente a la más antigua)
  - el bloque «Últimas noticias» de index.html (las 3 más recientes)
  - sitemap.xml y robots.txt si SITE_URL está definido

Para publicar una noticia nueva basta con añadirla AL PRINCIPIO de la lista del
JSON (y su imagen en contenido/imagenes/) y volver a ejecutar este script.
"""
import html, json, os, re, sys
from datetime import date

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..'))
DATA = os.path.join(ROOT, 'fuente', 'noticias.json')
CSS = 'site.e8357aee82c804c2.css'
SITE_URL = (os.environ.get('SITE_URL') or 'https://theflashcycling.com').rstrip('/')  # p. ej. https://theflashcycling.com
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic']
e = lambda s: html.escape(s or '', quote=True)


def fecha(iso):
    y, m, d = map(int, iso.split('-'))
    return f'{d} {MESES[m-1]} {y}'


MENU = [('Inicio', 'index.html'), ('Noticias', 'noticias/index.html'), ('Foro', 'foro/index.html'),
        ('Calendario', 'calendario/index.html'), ('FlashBack.DR', 'flashback-dr/index.html')]
ADSENSE_ID = 'ca-pub-7139753089942921'
ADSENSE_TAG = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_ID}" crossorigin="anonymous"></script>'
SIN_ANUNCIOS = ('admin', 'baja', 'cuenta')
SUPABASE_JS = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.js'
# Datos para las páginas legales. Rellenar el correo antes de lanzar.
LEGAL = {'responsable': 'TheFlashCycling', 'email': os.environ.get('CONTACTO_EMAIL') or 'flashbackdiegorodas@gmail.com'}


def nav(up, actual):
    cur = ' aria-current="page"'
    links = ''.join(f'<a href="{up}{href}"{cur if nombre == actual else ""}>{nombre}</a>' for nombre, href in MENU)
    cuenta = f'<a class="nav-cuenta" href="{up}cuenta/index.html"{cur if actual == "Cuenta" else ""}>Mi cuenta</a>'
    return f'<nav class="wrap nav" aria-label="Principal">{links}{cuenta}</nav>'


def scripts_comunidad(up):
    return (f'<script src="{up}js/config.js"></script><script defer src="{SUPABASE_JS}"></script>'
            f'<script defer src="{up}js/comunidad.js" data-raiz="{up}"></script>')


def head(title, desc, up, og_img=None, og_type='website', canonical_path=None, actual='Noticias'):
    meta = [f'<meta name="description" content="{e(desc)}">',
            f'<meta property="og:site_name" content="TheFlashCycling">',
            f'<meta property="og:type" content="{og_type}">',
            f'<meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(desc)}">',
            '<meta property="og:locale" content="es_ES">',
            '<meta name="twitter:card" content="summary_large_image">']
    if SITE_URL and og_img:
        meta.append(f'<meta property="og:image" content="{e(SITE_URL + "/" + og_img)}">')
    if SITE_URL and canonical_path is not None:
        url = SITE_URL + '/' + canonical_path
        meta += [f'<link rel="canonical" href="{e(url)}">', f'<meta property="og:url" content="{e(url)}">']
    return f'''<!doctype html><html lang="es" class="background-victorias"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">{''.join(meta)}
    <meta name="theme-color" content="#141414">
    <title>{e(title)} | TheFlashCycling</title><link rel="icon" href="{up}media/flash-icon.png"><link rel="stylesheet" href="{up}{CSS}"></head>
  <body class="palette-clasico"><div class="season-collage" aria-hidden="true"><div class="season-photo-vian"></div><div class="season-photo-cepa"></div><div class="season-photo-alvarez"></div><div class="season-photo-valenti"></div><div class="season-photo-ormazabal"></div><div class="season-photo-perez"></div></div><a class="skip" href="#contenido">Saltar al contenido</a><header class="header"><div class="wrap header-line">
    <a class="brand" href="{up}index.html" aria-label="TheFlashCycling, inicio"><span class="brand-art" aria-hidden="true"><img src="{up}media/flashcycling-marca.png" alt="" width="1080" height="1350"></span></a></div>
    {nav(up, actual)}</header>
'''


def foot(up):
    return f'''  <footer class="footer"><div class="wrap footer-line"><div><a class="brand" href="{up}index.html" aria-label="TheFlashCycling, inicio"><span class="brand-art" aria-hidden="true"><img src="{up}media/flashcycling-marca.png" alt="" width="1080" height="1350"></span></a><p>Medio y comunidad del ciclismo amateur.</p></div>
    <div class="footer-links"><a href="https://www.instagram.com/theflashcycling/">Instagram</a><a href="{up}normas/index.html">Normas</a><a href="{up}privacidad/index.html">Privacidad</a><a href="{up}creditos/index.html">Créditos</a></div></div></footer></body></html>
'''


def tags(a):
    t = f'<span class="tag">{e(a["category"])}</span><time datetime="{a["date"]}">{fecha(a["date"])}</time>'
    if a.get('instagram_url'):
        t += '<span class="tag">Instagram</span>'
    return f'<div class="tags">{t}</div>'


def block(p):
    p = p.strip()
    return p if p.startswith('<') else f'<p>{p}</p>'


def article_page(a):
    up = '../../'
    ig = bool(a.get('instagram_url'))
    cover = a.get('cover')
    parts = [f'<main class="wrap main" id="contenido"><article class="article{" article-instagram" if ig else ""}"><div class="article-actions"><a class="back" href="../index.html">Noticias</a></div>',
             f'    {tags(a)}<h1>{e(a["title"])}</h1><p class="dek">{e(a["dek"])}</p>']
    if cover:
        parts.append(f'    <figure><img src="{up}{e(cover["src"])}" alt="{e(cover["alt"])}" fetchpriority="high"></figure>')
    body = ''.join(block(p) for p in a['paragraphs'])
    src = ''
    if a.get('sources'):
        items = ''.join(f'<li><a href="{e(s["url"])}">{e(s["label"])}</a></li>' for s in a['sources'])
        note = '<p class="note">Resumen preparado con IA a partir de estas fuentes.</p>' if a.get('ai_summary') else ''
        src = f'<section class="article-sources" aria-label="Fuentes consultadas"><h2>Fuentes consultadas</h2>{note}<ul>{items}</ul></section>'
    gal = ''
    if a.get('gallery'):
        figs = ''.join(f'<figure><img src="{up}{e(g["src"])}" alt="{e(g["alt"])}" loading="lazy" decoding="async"></figure>' for g in a['gallery'])
        gal = f'<section class="article-gallery" aria-label="Imágenes de la publicación"><h2>Más imágenes de la publicación</h2><div class="gallery-grid">{figs}</div></section>'
    igl = f'<p class="ig-link"><a href="{e(a["instagram_url"])}">Ver publicación original en Instagram</a></p>' if ig else ''
    com = (f'<section class="comentarios" id="comentarios" data-noticia="{e(a["slug"])}" aria-labelledby="comentarios-titulo" hidden>'
           f'<h2 id="comentarios-titulo">Comentarios</h2><div class="com-cuerpo"></div></section>')
    parts.append(f'    <div class="prose">{body}</div>{gal}{src}{igl}{com}</article></main>{scripts_comunidad(up)}')
    og = cover['src'] if cover else None
    return head(a['title'], a['dek'], up, og, 'article', f'noticias/{a["slug"]}/') + '  ' + '\n'.join(parts) + '\n' + foot(up)


def list_item(a):
    cover = a.get('cover')
    img = f'<img class="news-photo" src="../{e(cover["src"])}" alt="" loading="lazy" decoding="async">' if cover else ''
    cls = ' class="news-with-photo"' if cover else ''
    return (f'<article{cls}>{img}<div>{tags(a)}'
            f'<h2><a href="{a["slug"]}/index.html">{e(a["title"])}</a></h2><p>{e(a["dek"])}</p></div></article>')


def list_page(items):
    up = '../'
    body = ('<main class="wrap main" id="contenido"><header class="page-head"><div><h1>Noticias</h1><p>Actualidad, fichajes, entrevistas y resultados del ciclismo amateur.</p></div></header>\n'
            f'    <div class="news-list">{"".join(list_item(a) for a in items)}</div></main>\n')
    return head('Noticias', 'Actualidad, fichajes, entrevistas y resultados del ciclismo amateur español: élite y sub-23.', up, None, 'website', 'noticias/') + '  ' + body + foot(up)


def update_home(items):
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    lis = ''.join(f'<li><span class="tag">{e(a["category"])}</span><strong><a href="noticias/{a["slug"]}/index.html">{e(a["title"])}</a></strong></li>' for a in items[:3])
    s2, n = re.subn(r'(<section class="front-news".*?<ul>).*?(</ul>)', lambda m: m.group(1) + lis + m.group(2), s, count=1, flags=re.S)
    if n != 1:
        sys.exit('No encuentro el bloque «Últimas noticias» en index.html')
    open(p, 'w', encoding='utf-8').write(s2)


def update_hero(items):
    """Pone en la portada la foto elegida en fuente/portada.json y, si hay, la noticia de la semana."""
    cfg_path = os.path.join(ROOT, 'fuente', 'portada.json')
    if not os.path.exists(cfg_path):
        return
    cfg = json.load(open(cfg_path, encoding='utf-8'))
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    img = f'<img src="{e(cfg["archivo"])}" width="1500" height="1000" alt="{e(cfg.get("alt", ""))}" fetchpriority="high">'
    s, n = re.subn(r'(<article class="hero[^"]*">\s*)<img [^>]*>', lambda m: m.group(1) + img, s, count=1)
    if n != 1:
        sys.exit('No encuentro la foto de portada en index.html')
    semana = ''
    noticia = next((a for a in items if a['slug'] == cfg.get('noticia')), None)
    if noticia:
        semana = f'<a class="hero-week" href="noticias/{noticia["slug"]}/index.html"><span>La noticia de la semana</span>{e(noticia["title"])}</a>'
    # Toda la foto lleva a la noticia de la semana (enlace extra solo para ratón; el accesible es hero-week).
    foto = f'<!--foto--><a class="hero-foto" href="noticias/{noticia["slug"]}/index.html" tabindex="-1" aria-hidden="true"></a><!--/foto-->' if noticia else ''
    s = re.sub(r'<!--foto-->.*?<!--/foto-->', '', s, flags=re.S)
    s = s.replace('<div class="hero-content">', foto + '<div class="hero-content">', 1)
    s = re.sub(r'<!--semana-->.*?<!--/semana-->', '', s, flags=re.S)
    s = s.replace('Ver calendario</a></div></article>', f'Ver calendario</a><!--semana-->{semana}<!--/semana--></div></article>', 1)
    open(p, 'w', encoding='utf-8').write(s)


def contacto_legal():
    if LEGAL['email']:
        return f'<a href="mailto:{e(LEGAL["email"])}">{e(LEGAL["email"])}</a>'
    return 'un mensaje directo a <a href="https://www.instagram.com/theflashcycling/">@theflashcycling</a> en Instagram'


NORMAS = """<article class="article legal"><h1>Normas del foro y los comentarios</h1>
<div class="prose">
<p>El foro y los comentarios son un espacio para que el ciclismo amateur se encuentre: corredores, equipos, entrenadores, auxiliares, organizadores y marcas. Para que siga siendo útil, al registrarte aceptas estas normas.</p>
<h2>Qué se puede publicar</h2>
<ul><li>Anuncios reales relacionados con el ciclismo: búsqueda de equipo o de corredores, ofertas de entrenamiento, trabajos de auxiliar o staff, servicios deportivos, carreras y eventos, patrocinio y salidas en grupo.</li>
<li>Cada anuncio en su sección. Como máximo 5 anuncios al día por persona. Los anuncios caducan a los 90 días.</li>
<li>Comentarios sobre las noticias, con respeto aunque no se esté de acuerdo.</li></ul>
<h2>Qué no se puede publicar</h2>
<ul><li>Insultos, acoso, discriminación o ataques personales.</li>
<li>Datos personales de otras personas sin su permiso.</li>
<li>Compraventa de material, publicidad ajena al ciclismo, spam o enlaces engañosos.</li>
<li>Información falsa sobre fichajes, resultados o personas.</li>
<li>Ofertas que pidan pagos por adelantado para «conseguir equipo» o similares.</li></ul>
<h2>Moderación</h2>
<p>Los anuncios y comentarios se publican al momento. Cualquier usuario puede denunciarlos con el botón «Denunciar», y el equipo de TheFlashCycling puede ocultar el contenido que incumpla estas normas y bloquear las cuentas que las incumplan de forma reiterada.</p>
<h2>Tu responsabilidad</h2>
<p>Cada persona es responsable de lo que publica. Los datos de contacto que pongas en un anuncio los verán todos los usuarios registrados: pon solo los que quieras compartir. TheFlashCycling no interviene en los acuerdos entre usuarios; desconfía de quien te pida dinero por adelantado.</p>
<p>Para cualquier duda o reclamación escríbenos a {contacto}.</p>
</div></article>"""

PRIVACIDAD = """<article class="article legal"><h1>Política de privacidad</h1>
<div class="prose">
<p><strong>Responsable:</strong> {responsable}. Contacto: {contacto}.</p>
<h2>Qué datos tratamos y para qué</h2>
<ul><li><strong>Cuenta</strong> (correo electrónico, contraseña cifrada, nombre y perfil): para que puedas entrar, publicar en el foro y comentar. Base legal: las condiciones que aceptas al registrarte.</li>
<li><strong>Anuncios y comentarios</strong>: se muestran a los usuarios registrados junto a tu nombre y tu perfil.</li>
<li><strong>Resumen diario por correo</strong>: solo si lo activas. Base legal: tu consentimiento, que guardamos con su fecha y que puedes retirar en cualquier momento desde «Mi cuenta» o con el enlace de baja de cada correo.</li></ul>
<h2>Quién más los trata</h2>
<p>Para funcionar usamos proveedores que tratan los datos por nuestra cuenta: Supabase (cuentas y base de datos), Brevo (envío de correos), GitHub (alojamiento de la web) y Google (publicidad). No vendemos ni cedemos tus datos a nadie.</p>
<h2>Cuánto tiempo los guardamos</h2>
<p>Mientras mantengas la cuenta. Los anuncios caducan a los 90 días. Si borras tu cuenta desde «Mi cuenta», se eliminan tu perfil, tus anuncios y tus comentarios.</p>
<h2>Tus derechos</h2>
<p>Puedes acceder a tus datos, corregirlos, borrarlos, oponerte a su uso, pedir su portabilidad o limitar su tratamiento escribiéndonos a {contacto}. Si crees que no los tratamos bien, puedes reclamar ante la Agencia Española de Protección de Datos (aepd.es).</p>
<h2>Cookies</h2>
<p>Al iniciar sesión, tu navegador guarda la sesión de tu cuenta, necesaria para usar el foro y los comentarios.</p>
<h2>Publicidad</h2>
<p>La web muestra anuncios de Google AdSense. Google y sus socios pueden usar cookies para mostrar anuncios y medir su rendimiento; los anuncios personalizados solo se muestran si das tu consentimiento en el aviso de cookies, que puedes cambiar en cualquier momento. Más información en <a href="https://policies.google.com/technologies/ads?hl=es" rel="noopener">policies.google.com/technologies/ads</a>.</p>
</div></article>"""


def paginas_comunidad():
    """Páginas de la comunidad: foro, cuenta, baja de avisos, administración y textos legales."""
    c = contacto_legal()
    paginas = {
        'foro': ('Foro', 'Foro de TheFlashCycling: corredores que buscan equipo, equipos que buscan corredores, entrenadores, auxiliares, servicios, carreras, patrocinio y grupetas.', 'Foro',
                 '<header class="page-head"><div><h1>Foro</h1><p>El tablón del ciclismo amateur: corredores, equipos, entrenadores, auxiliares, carreras y patrocinio.</p></div></header>'
                 '<div id="foro" class="comunidad" aria-live="polite"><p class="cargando">Cargando…</p></div>'),
        'cuenta': ('Mi cuenta', 'Crea tu cuenta en TheFlashCycling para publicar en el foro, comentar las noticias y recibir el resumen diario.', 'Cuenta',
                   '<header class="page-head"><div><h1>Mi cuenta</h1><p>Entra o crea tu cuenta para publicar en el foro y comentar las noticias.</p></div></header>'
                   '<div id="cuenta" class="comunidad" aria-live="polite"><p class="cargando">Cargando…</p></div>'),
        'baja': ('Darse de baja', 'Baja del resumen diario de TheFlashCycling.', '',
                 '<header class="page-head"><div><h1>Resumen diario</h1></div></header>'
                 '<div id="baja" class="comunidad" aria-live="polite"><p class="cargando">Procesando…</p></div>'),
        'admin': ('Moderación', 'Moderación del foro y los comentarios.', '',
                  '<header class="page-head"><div><h1>Moderación</h1><p>Denuncias pendientes del foro y de los comentarios.</p></div></header>'
                  '<div id="admin" class="comunidad" aria-live="polite"><p class="cargando">Cargando…</p></div>'),
        'normas': ('Normas del foro', 'Normas de uso del foro y los comentarios de TheFlashCycling.', '',
                   NORMAS.format(contacto=c)),
        'privacidad': ('Política de privacidad', 'Cómo trata TheFlashCycling los datos de las personas registradas.', '',
                       PRIVACIDAD.format(contacto=c, responsable=e(LEGAL['responsable']))),
    }
    for carpeta, (titulo, desc, actual, cuerpo) in paginas.items():
        up = '../'
        html = (head(titulo, desc, up, None, 'website', f'{carpeta}/', actual)
                + f'  <main class="wrap main" id="contenido">{cuerpo}</main>{scripts_comunidad(up)}\n' + foot(up))
        if carpeta in ('baja', 'admin'):
            html = html.replace('<meta name="viewport"', '<meta name="robots" content="noindex"><meta name="viewport"', 1)
        os.makedirs(os.path.join(ROOT, carpeta), exist_ok=True)
        open(os.path.join(ROOT, carpeta, 'index.html'), 'w', encoding='utf-8').write(html)


def update_nav():
    """Mismo menú en las páginas que no genera este script."""
    for ruta, up, actual in (('index.html', '', 'Inicio'), ('calendario/index.html', '../', 'Calendario'), ('creditos/index.html', '../', '')):
        p = os.path.join(ROOT, ruta)
        s = open(p, encoding='utf-8').read()
        s = re.sub(r'<nav class="wrap nav" aria-label="Principal">.*?</nav>', lambda m: nav(up, actual), s, count=1, flags=re.S)
        pie = (f'<div class="footer-links"><a href="https://www.instagram.com/theflashcycling/">Instagram</a><a href="{up}normas/index.html">Normas</a>'
               f'<a href="{up}privacidad/index.html">Privacidad</a><a href="{up}creditos/index.html">Créditos</a></div>')
        s = re.sub(r'<div class="footer-links">.*?</div>', lambda m: pie, s, count=1, flags=re.S)
        open(p, 'w', encoding='utf-8').write(s)


def sitemap(items):
    if not SITE_URL:
        return
    today = date.today().isoformat()
    urls = [('', today), ('noticias/', items[0]['date'] if items else today), ('calendario/', today), ('flashback-dr/', today), ('creditos/', today), ('foro/', today), ('normas/', today), ('privacidad/', today)]
    urls += [(f'noticias/{a["slug"]}/', a['date']) for a in items]
    xml = ''.join(f'<url><loc>{e(SITE_URL + "/" + u)}</loc><lastmod>{d}</lastmod></url>' for u, d in urls)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>\n')
    open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(
        f'User-agent: *\nDisallow: /fuente/\nSitemap: {SITE_URL}/sitemap.xml\n')


def adsense():
    """Mete el código de AdSense en todas las páginas públicas y crea ads.txt."""
    for dirpath, dirs, files in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        if rel.split(os.sep)[0] in ('.git', '.github', 'fuente', 'scripts', 'supabase', 'node_modules') + SIN_ANUNCIOS:
            continue
        for f in files:
            if not f.endswith('.html'):
                continue
            path = os.path.join(dirpath, f)
            html = open(path, encoding='utf-8').read()
            if 'adsbygoogle.js' in html or '</head>' not in html:
                continue
            open(path, 'w', encoding='utf-8').write(html.replace('</head>', ADSENSE_TAG + '</head>', 1))
    open(os.path.join(ROOT, 'ads.txt'), 'w', encoding='utf-8').write(
        f'google.com, {ADSENSE_ID.replace("ca-", "")}, DIRECT, f08c47fec0942fa0\n')


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    slugs = [a['slug'] for a in data]
    if len(slugs) != len(set(slugs)):
        sys.exit('Hay slugs repetidos en noticias.json')
    for a in data:
        for k in ('slug', 'title', 'dek', 'date', 'category', 'paragraphs'):
            if not a.get(k):
                sys.exit(f'Falta «{k}» en la noticia {a.get("slug")}')
        if a.get('cover') and os.environ.get('CHECK_IMAGES', '1') == '1' and not os.path.exists(os.path.join(ROOT, a['cover']['src'])):
            sys.exit(f'No existe la imagen {a["cover"]["src"]} ({a["slug"]}). Usa CHECK_IMAGES=0 si las imágenes ya están publicadas.')
    # Más reciente primero; a igual fecha se respeta el orden del JSON.
    items = sorted(data, key=lambda a: a['date'], reverse=True)
    for a in items:
        d = os.path.join(ROOT, 'noticias', a['slug'])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(article_page(a))
    open(os.path.join(ROOT, 'noticias', 'index.html'), 'w', encoding='utf-8').write(list_page(items))
    update_home(items)
    update_hero(items)
    update_nav()
    paginas_comunidad()
    adsense()
    sitemap(items)
    print(f'{len(items)} noticias generadas. Portada: ' + ' | '.join(a['title'] for a in items[:3]))


if __name__ == '__main__':
    main()
