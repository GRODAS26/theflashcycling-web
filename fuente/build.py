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
import html, json, os, re, shutil, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noticias  # noqa: E402  (fuente/noticias.py: carga y valida las noticias)
import equipos  # noqa: E402  (fuente/equipos.py: plantillas y resultados)

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..'))
CSS = 'site.d0d64c3b7e95848c.css'
SITE_URL = (os.environ.get('SITE_URL') or 'https://theflashcycling.com').rstrip('/')  # p. ej. https://theflashcycling.com
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic']
e = lambda s: html.escape(s or '', quote=True)


def fecha(iso):
    y, m, d = map(int, iso.split('-'))
    return f'{d} {MESES[m-1]} {y}'


MENU = [('Inicio', 'index.html'), ('Noticias', 'noticias/index.html'), ('Equipos', 'equipos/index.html'), ('Foro', 'foro/index.html'),
        ('Calendario', 'calendario/index.html'), ('FlashBack.DR', 'flashback-dr/index.html')]
ADSENSE_ID = 'ca-pub-7139753089942921'
ADSENSE_TAG = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_ID}" crossorigin="anonymous"></script>'
# Sin anuncios: páginas de servicio, legales o sin contenido editorial propio (política de AdSense).
SIN_CONTADOR = ('admin', 'estadisticas', 'baja')
SIN_ANUNCIOS = ('admin', 'estadisticas', 'baja', 'cuenta', 'foro', 'normas', 'privacidad', 'creditos', 'quienes-somos', 'anunciate')
NOINDEX = '<meta name="robots" content="noindex">'
SUPABASE_JS = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.js'
# Datos para las páginas legales. Rellenar el correo antes de lanzar.
LEGAL = {'responsable': 'TheFlashCycling', 'email': os.environ.get('CONTACTO_EMAIL') or 'flashbackdiegorodas@gmail.com'}
# Correo para marcas en /anunciate/.
PUBLICIDAD_EMAIL = os.environ.get('PUBLICIDAD_EMAIL') or 'flashbackdiegorodas@gmail.com'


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
    <div class="footer-links"><a href="https://www.instagram.com/theflashcycling/">Instagram</a><a href="{up}normas/index.html">Normas</a><a href="{up}privacidad/index.html">Privacidad</a><a href="{up}creditos/index.html">Créditos</a><a href="{up}quienes-somos/index.html">Quiénes somos</a><a href="{up}anunciate/index.html">Anúnciate</a></div></div></footer></body></html>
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
<h2>Estadísticas de visitas</h2>
<p>Para saber qué secciones se leen más y de dónde llegan las visitas, contamos cada página vista con nuestro propio sistema, sin cookies y sin guardar tu dirección IP ni ningún identificador: solo la página, la web de la que vienes (por ejemplo, Google o Instagram), el idioma del navegador y si es móvil u ordenador. No seguimos a nadie de una visita a otra. Si tu navegador envía la señal «No rastrear», no contamos nada.</p>
<p>Si, en «Mi cuenta», eliges voluntariamente tu franja de edad, la usamos solo en estadísticas agrupadas de las personas registradas. Puedes quitarla cuando quieras.</p>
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
        'estadisticas': ('Estadísticas', 'Estadísticas de visitas de TheFlashCycling.', '',
                        '<header class="page-head"><div><h1>Estadísticas</h1><p>Visitas, secciones, procedencia y perfil de las personas registradas.</p></div></header>'
                        '<div id="estadisticas" class="comunidad" aria-live="polite"><p class="cargando">Cargando…</p></div>'),
        'normas': ('Normas del foro', 'Normas de uso del foro y los comentarios de TheFlashCycling.', '',
                   NORMAS.format(contacto=c)),
        'privacidad': ('Política de privacidad', 'Cómo trata TheFlashCycling los datos de las personas registradas.', '',
                       PRIVACIDAD.format(contacto=c, responsable=e(LEGAL['responsable']))),
    }
    for carpeta, (titulo, desc, actual, cuerpo) in paginas.items():
        up = '../'
        html = (head(titulo, desc, up, None, 'website', f'{carpeta}/', actual)
                + f'  <main class="wrap main" id="contenido">{cuerpo}</main>{scripts_comunidad(up)}\n' + foot(up))
        if carpeta in ('baja', 'admin', 'estadisticas'):
            html = html.replace('<meta name="viewport"', NOINDEX + '<meta name="viewport"', 1)
        os.makedirs(os.path.join(ROOT, carpeta), exist_ok=True)
        open(os.path.join(ROOT, carpeta, 'index.html'), 'w', encoding='utf-8').write(html)


ANUNCIATE = """<article class="article legal"><h1>Anúnciate en TheFlashCycling</h1>
<div class="prose">
<p>TheFlashCycling es un medio y una comunidad del ciclismo amateur, élite y sub-23 en España. Contamos lo que pasa en las carreras, los fichajes y las plantillas de los equipos, y cada día lo publicamos en la web, en Instagram y en un resumen por correo.</p>
<h2>A quién llegas</h2>
<ul><li>Corredores élite, sub-23 y juveniles, y sus familias.</li>
<li>Directores, auxiliares y entrenadores de los equipos.</li>
<li>Organizadores de carreras y aficionados que siguen el calendario nacional.</li></ul>
<p>Hoy la web reúne {noticias} noticias, las plantillas de {equipos} equipos élite y sub-23 y un foro para buscar equipo, corredores, entrenadores o patrocinio.</p>
<h2>Qué ofrecemos</h2>
<ul><li><strong>Patrocinio de sección:</strong> tu marca junto al calendario, las plantillas de los equipos o el resumen diario.</li>
<li><strong>Contenido patrocinado:</strong> un artículo o una serie sobre tu producto, tu carrera o tu servicio.</li>
<li><strong>Publicaciones en Instagram:</strong> post o historias en @theflashcycling.</li>
<li><strong>Carreras y equipos:</strong> cobertura de una prueba, promoción de inscripciones o ficha destacada del equipo.</li></ul>
<p>Preparamos cada propuesta a medida, según lo que quieras conseguir y tu presupuesto.</p>
<h2>Cómo lo hacemos</h2>
<ul><li>Todo el contenido pagado se señala como «Publicidad» o «Patrocinado por…».</li>
<li>El patrocinio no cambia lo que contamos de los resultados, los equipos ni los corredores.</li>
<li>Solo trabajamos con marcas y servicios relacionados con el deporte y el ciclismo.</li></ul>
<h2>Contacto</h2>
<p>Escríbenos {contacto} contándonos quién eres y qué quieres anunciar, y te enviamos el dossier con formatos y tarifas.</p>
</div></article>"""


def contacto_publicidad():
    if PUBLICIDAD_EMAIL:
        return f'a <a href="mailto:{e(PUBLICIDAD_EMAIL)}?subject=Publicidad%20en%20TheFlashCycling">{e(PUBLICIDAD_EMAIL)}</a>'
    return 'por mensaje directo a <a href="https://www.instagram.com/theflashcycling/">@theflashcycling</a> en Instagram'


def pagina_anunciate(items):
    """Página para marcas, equipos y organizadores que quieren anunciarse."""
    n_equipos = len(equipos.cargar(ROOT)['equipos'])
    cuerpo = ANUNCIATE.format(noticias=len(items), equipos=n_equipos, contacto=contacto_publicidad())
    up = '../'
    html = (head('Anúnciate', 'Publicidad y patrocinio en TheFlashCycling: web, Instagram y resumen diario del ciclismo amateur, élite y sub-23.',
                 up, None, 'website', 'anunciate/', '')
            + f'  <main class="wrap main" id="contenido">{cuerpo}</main>\n' + foot(up))
    os.makedirs(os.path.join(ROOT, 'anunciate'), exist_ok=True)
    open(os.path.join(ROOT, 'anunciate', 'index.html'), 'w', encoding='utf-8').write(html)


def update_nav():
    """Mismo menú en las páginas que no genera este script."""
    for ruta, up, actual in (('index.html', '', 'Inicio'), ('calendario/index.html', '../', 'Calendario'), ('creditos/index.html', '../', '')):
        p = os.path.join(ROOT, ruta)
        s = open(p, encoding='utf-8').read()
        s = re.sub(r'<nav class="wrap nav" aria-label="Principal">.*?</nav>', lambda m: nav(up, actual), s, count=1, flags=re.S)
        pie = (f'<div class="footer-links"><a href="https://www.instagram.com/theflashcycling/">Instagram</a><a href="{up}normas/index.html">Normas</a>'
               f'<a href="{up}privacidad/index.html">Privacidad</a><a href="{up}creditos/index.html">Créditos</a>'
               f'<a href="{up}quienes-somos/index.html">Quiénes somos</a>'
               f'<a href="{up}anunciate/index.html">Anúnciate</a></div>')
        s = re.sub(r'<div class="footer-links">.*?</div>', lambda m: pie, s, count=1, flags=re.S)
        open(p, 'w', encoding='utf-8').write(s)


def sitemap(items, extra=()):
    if not SITE_URL:
        return
    today = date.today().isoformat()
    urls = [('', today), ('noticias/', items[0]['date'] if items else today), ('calendario/', today), ('flashback-dr/', today), ('creditos/', today), ('foro/', today), ('normas/', today), ('privacidad/', today), ('quienes-somos/', today), ('anunciate/', today)]
    urls += [(f'noticias/{a["slug"]}/', a['date']) for a in items]
    urls += [(u, today) for u in extra]
    xml = ''.join(f'<url><loc>{e(SITE_URL + "/" + u)}</loc><lastmod>{d}</lastmod></url>' for u, d in urls)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>\n')
    open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(
        f'User-agent: *\nDisallow: /fuente/\nSitemap: {SITE_URL}/sitemap.xml\n')


CSP = ("default-src 'self'; script-src 'self' https://cdn.jsdelivr.net https://challenges.cloudflare.com https://*.googlesyndication.com "
       "https://*.google.com https://*.googletagservices.com https://*.doubleclick.net https://*.gstatic.com https://*.adtrafficquality.google "
       "https://fundingchoicesmessages.google.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self'; "
       "connect-src 'self' https://*.supabase.co wss://*.supabase.co https:; frame-src https://challenges.cloudflare.com https:; "
       "base-uri 'self'; form-action 'self'; object-src 'none'; upgrade-insecure-requests")
SEGURIDAD_META = (f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
                  '<meta name="referrer" content="strict-origin-when-cross-origin">')


def seguridad():
    """Política de seguridad dentro de cada página (GitHub Pages no permite cabeceras propias)."""
    for dirpath, dirs, files in os.walk(ROOT):
        if os.path.relpath(dirpath, ROOT).split(os.sep)[0] in ('.git', '.github', 'fuente', 'scripts', 'supabase', 'node_modules'):
            continue
        for f in files:
            if f.endswith('.html'):
                path = os.path.join(dirpath, f)
                html = open(path, encoding='utf-8').read()
                if 'http-equiv="Content-Security-Policy"' in html or '<meta charset="utf-8">' not in html:
                    continue
                open(path, 'w', encoding='utf-8').write(html.replace('<meta charset="utf-8">', '<meta charset="utf-8">' + SEGURIDAD_META, 1))


def version_js():
    """Añade ?v=<huella> a los scripts propios, para que cada publicación se vea enseguida."""
    import hashlib
    huellas = {}
    for f in os.listdir(os.path.join(ROOT, 'js')):
        if f.endswith('.js'):
            huellas[f] = hashlib.sha256(open(os.path.join(ROOT, 'js', f), 'rb').read()).hexdigest()[:10]
    patron = re.compile(r'(src="(?:\.\./)*js/)(' + '|'.join(map(re.escape, huellas)) + r')(?:\?v=[0-9a-f]+)?"')
    for dirpath, dirs, files in os.walk(ROOT):
        if os.path.relpath(dirpath, ROOT).split(os.sep)[0] in ('.git', '.github', 'fuente', 'scripts', 'supabase', 'node_modules', 'tests'):
            continue
        for f in files:
            if f.endswith('.html'):
                path = os.path.join(dirpath, f)
                html = open(path, encoding='utf-8').read()
                nuevo = patron.sub(lambda m: f'{m.group(1)}{m.group(2)}?v={huellas[m.group(2)]}"', html)
                if nuevo != html:
                    open(path, 'w', encoding='utf-8').write(nuevo)


def version_css():
    """Añade ?v=<huella> a las hojas de estilo propias: si cambian, navegadores y Cloudflare descargan la nueva."""
    import hashlib
    huellas = {}
    for f in os.listdir(ROOT):
        if f.endswith('.css'):
            huellas[f] = hashlib.sha256(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()[:10]
    patron = re.compile(r'(href="(?:\.\./)*)(' + '|'.join(map(re.escape, huellas)) + r')(?:\?v=[0-9a-f]+)?"')
    for dirpath, dirs, files in os.walk(ROOT):
        if os.path.relpath(dirpath, ROOT).split(os.sep)[0] in ('.git', '.github', 'fuente', 'scripts', 'supabase', 'node_modules'):
            continue
        for f in files:
            if f.endswith('.html'):
                path = os.path.join(dirpath, f)
                html = open(path, encoding='utf-8').read()
                nuevo = patron.sub(lambda m: f'{m.group(1)}{m.group(2)}?v={huellas[m.group(2)]}"', html)
                if nuevo != html:
                    open(path, 'w', encoding='utf-8').write(nuevo)


def menu_admin():
    """Mete js/menu-admin.js (enlaces de administración en el menú) en todas las páginas."""
    for dirpath, dirs, files in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        if rel.split(os.sep)[0] in ('.git', '.github', 'fuente', 'scripts', 'supabase', 'node_modules', 'tests'):
            continue
        up = '../' * (0 if rel == '.' else rel.count(os.sep) + 1)
        for f in files:
            if not f.endswith('.html'):
                continue
            path = os.path.join(dirpath, f)
            html = open(path, encoding='utf-8').read()
            if 'menu-admin.js' in html or '</body>' not in html or 'class="wrap nav"' not in html:
                continue
            tag = f'<script src="{up}js/config.js"></script>' if 'js/config.js' not in html else ''
            tag += f'<script defer src="{up}js/menu-admin.js"></script>'
            open(path, 'w', encoding='utf-8').write(html.replace('</body>', tag + '</body>', 1))


def analitica():
    """Mete el contador de visitas propio (js/visitas.js, sin cookies) en todas las páginas públicas."""
    for dirpath, dirs, files in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        raiz = rel.split(os.sep)[0]
        if raiz in ('.git', '.github', 'fuente', 'scripts', 'supabase', 'node_modules', 'tests') + SIN_CONTADOR:
            continue
        up = '../' * (0 if rel == '.' else rel.count(os.sep) + 1)
        for f in files:
            if not f.endswith('.html'):
                continue
            path = os.path.join(dirpath, f)
            html = open(path, encoding='utf-8').read()
            if 'visitas.js' in html or '</body>' not in html:
                continue
            tag = f'<script src="{up}js/config.js"></script>' if 'js/config.js' not in html else ''
            tag += f'<script defer src="{up}js/visitas.js"></script>'
            open(path, 'w', encoding='utf-8').write(html.replace('</body>', tag + '</body>', 1))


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
            if 'adsbygoogle.js' in html or '</head>' not in html or NOINDEX in html:
                continue
            open(path, 'w', encoding='utf-8').write(html.replace('</head>', ADSENSE_TAG + '</head>', 1))
    open(os.path.join(ROOT, 'ads.txt'), 'w', encoding='utf-8').write(
        f'google.com, {ADSENSE_ID.replace("ca-", "")}, DIRECT, f08c47fec0942fa0\n')


# ---- Equipos élite y sub-23 (datos en fuente/equipos.json, módulo fuente/equipos.py) ----

MOV = {'renueva': 'Renueva', 'ficha': 'Fichaje', 'continua': 'Continúa'}


def _texto_noticia(a):
    return ' ' + equipos.normaliza(' '.join([a['title'], a['dek']] + [re.sub('<[^>]+>', ' ', p) for p in a['paragraphs']])) + ' '


def _relacionadas(textos, items, nombres, maximo=6):
    claves = [' ' + equipos.normaliza(n) + ' ' for n in nombres if n]
    return [a for a, t in zip(items, textos) if any(k in t for k in claves)][:maximo]


def _lista_noticias(rel, up):
    if not rel:
        return ''
    lis = ''.join(f'<li><a href="{up}noticias/{a["slug"]}/index.html">{e(a["title"])}</a> <time datetime="{a["date"]}">{fecha(a["date"])}</time></li>' for a in rel)
    return f'<section class="eq-bloque"><h2>Noticias</h2><ul class="eq-noticias">{lis}</ul></section>'


TITULOS = {}  # URL de noticia propia -> título, para mostrar fuentes legibles


def _dominio(u):
    m = re.search(r'theflashcycling\.com/noticias/([^/]+)', u)
    if m and m.group(1) in TITULOS:
        return 'TheFlashCycling · ' + TITULOS[m.group(1)]
    return re.sub(r'^https?://(www\.)?', '', u).split('/')[0]


def _fuentes(urls):
    urls = list(dict.fromkeys(u for u in urls if u))
    if not urls:
        return ''
    lis = ''.join(f'<li><a href="{e(u)}" rel="noopener">{e(_dominio(u))}</a></li>' for u in urls)
    return f'<section class="article-sources eq-fuentes" aria-label="Fuentes"><h2>Fuentes</h2><ul>{lis}</ul></section>'


def _pagina(ruta, titulo, desc, cuerpo, up, indexar=True):
    html = head(titulo, desc, up, None, 'website', ruta, 'Equipos') + f'  <main class="wrap main" id="contenido">{cuerpo}</main>\n' + foot(up)
    if not indexar:
        html = html.replace('<meta name="viewport"', NOINDEX + '<meta name="viewport"', 1)
    d = os.path.join(ROOT, *ruta.strip('/').split('/'))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html)


def ficha_completa(c):
    """True si la ficha del corredor aporta datos propios (resultados, palmarés o trayectoria), no solo nombre y equipo."""
    return bool(c.get('resultados') or c.get('destacados') or len(c.get('trayectoria', [])) >= 2)


QUIENES = """<article class="article legal"><h1>Quiénes somos</h1>
<div class="prose">
<p>TheFlashCycling es un medio y una comunidad del ciclismo amateur en España, con especial atención a las categorías élite y sub-23. Nació en Instagram como <a href="https://www.instagram.com/theflashcycling/">@theflashcycling</a> y en diciembre de 2026 estrenó esta web.</p>
<p>Detrás de TheFlashCycling estamos Diego y Gabriel, los mismos que impulsamos <a href="../flashback-dr/index.html">FlashBack.DR</a>, nuestro proyecto de comunicación y marketing digital para deportistas, equipos y marcas.</p>
<h2>Qué encontrarás</h2>
<ul><li><strong>Noticias:</strong> fichajes, renovaciones, resultados, entrevistas y movimientos del pelotón amateur. Hoy hay {noticias} publicadas.</li>
<li><strong>Equipos:</strong> las plantillas de {equipos} equipos élite y sub-23, con renovaciones, fichajes, salidas, victorias y podios de cada corredor.</li>
<li><strong>Calendario:</strong> las fechas de las principales carreras élite y sub-23, femeninas y otras citas destacadas.</li>
<li><strong>Foro:</strong> un espacio gratuito para debatir y publicar anuncios para quien busca equipo, corredores, auxiliares o patrocinio.</li></ul>
<h2>Cómo trabajamos</h2>
<ul><li>Cada dato que publicamos de un corredor o de un equipo (fichajes, bajas, resultados, trayectoria) lleva la fuente que lo confirma: el comunicado del equipo, la federación o un medio especializado. Si no hay fuente, no lo publicamos.</li>
<li>Los rumores se señalan como «no oficial» y citamos dónde se publicaron.</li>
<li>Las opiniones y análisis se presentan como opinión de TheFlashCycling, separados de la información.</li>
<li>El contenido patrocinado se señala siempre como publicidad.</li>
<li>Si ves un error, escríbenos y lo corregimos.</li></ul>
<h2>Contacto</h2>
<p>Para noticias, correcciones, notas de prensa de equipos y carreras o cualquier consulta, escríbenos a {contacto} o por mensaje directo en <a href="https://www.instagram.com/theflashcycling/">Instagram</a>.</p>
</div></article>"""


def pagina_quienes(items):
    """Página «Quiénes somos» con la línea editorial y el contacto."""
    cuerpo = QUIENES.format(noticias=len(items), equipos=len(equipos.cargar(ROOT)['equipos']), contacto=contacto_legal())
    up = '../'
    html = (head('Quiénes somos', 'Qué es TheFlashCycling, cómo trabajamos las noticias del ciclismo amateur, élite y sub-23 y cómo contactar con nosotros.',
                 up, None, 'website', 'quienes-somos/', '')
            + f'  <main class="wrap main" id="contenido">{cuerpo}</main>\n' + foot(up))
    os.makedirs(os.path.join(ROOT, 'quienes-somos'), exist_ok=True)
    open(os.path.join(ROOT, 'quienes-somos', 'index.html'), 'w', encoding='utf-8').write(html)


def paginas_equipos(items):
    """Genera /equipos/, una página por equipo y una por corredor. Devuelve las rutas para el sitemap."""
    try:
        datos = equipos.cargar(ROOT)
    except equipos.DatoInvalido as err:
        sys.exit(str(err))
    temp = datos['temporada']
    TITULOS.update({a['slug']: a['title'] for a in items})
    textos = [_texto_noticia(a) for a in items]
    shutil.rmtree(os.path.join(ROOT, 'equipos'), ignore_errors=True)
    shutil.rmtree(os.path.join(ROOT, 'corredores'), ignore_errors=True)
    rutas = ['equipos/']
    tarjetas = []
    for eq in datos['equipos']:
        cs = eq.get('corredores', [])
        vic = sum(equipos.resumen(c, temp)[0] for c in cs)
        pod = sum(equipos.resumen(c, temp)[1] for c in cs)
        estado = 'Plantilla en construcción' if len(cs) < 10 else f'{len(cs)} corredores'
        en_copa = eq.get('copa', True)
        pos_txt = f'{eq["posicion"]:02d}' if en_copa else ''
        pos_tag = f'N.º {eq["posicion"]} · ' if en_copa else ''
        tarjetas.append(
            f'<li class="eq-tarjeta"><span class="eq-pos">{pos_txt}</span><div><h2><a href="{eq["slug"]}/index.html">{e(eq["nombre"])}</a></h2>'
            f'<p>{e(eq.get("region") or "")}{" · " if eq.get("region") else ""}{estado}{f" · {vic} victorias" if vic else ""}</p></div></li>')
        # Página del equipo
        up = '../../'
        filas = []
        for c in cs:
            v, p = equipos.resumen(c, temp)
            mov = MOV[c['movimiento']] + (' · no oficial' if c.get('oficial') is False else '')
            filas.append(f'<tr><th scope="row"><a href="{up}corredores/{c["slug"]}/index.html">{e(c["nombre"])}</a></th>'
                         f'<td><span class="eq-mov eq-mov-{c["movimiento"]}">{e(mov)}</span></td><td>{e(c.get("desde", ""))}</td>'
                         f'<td class="num">{v or ""}</td><td class="num">{p or ""}</td></tr>')
        tabla = (f'<div class="eq-tabla-wrap"><table class="eq-tabla"><caption>Plantilla {temp}</caption><thead><tr><th scope="col">Corredor</th><th scope="col">Situación</th>'
                 f'<th scope="col">Procede de</th><th scope="col" class="num">Victorias</th><th scope="col" class="num">Podios</th></tr></thead><tbody>{"".join(filas)}</tbody></table></div>'
                 if filas else '')
        aviso = ('<p class="eq-aviso">Plantilla en construcción: vamos añadiendo corredores según los equipos los anuncian.</p>' if len(cs) < 10 else '')
        bajas = ''
        if eq.get('bajas'):
            lis = ''.join(f'<li>{e(b["nombre"])}{" → " + e(b["destino"]) if b.get("destino") else ""}</li>' for b in eq['bajas'])
            bajas = f'<section class="eq-bloque"><h2>Salidas</h2><ul class="eq-bajas">{lis}</ul></section>'
        resultados = sorted(((r, c) for c in cs for r in c['resultados'] if r['fecha'].startswith(str(temp)) and r['puesto'] <= 3), key=lambda x: x[0]['fecha'], reverse=True)
        res = ''
        if resultados:
            lis = ''.join(f'<li><span class="eq-puesto p{r["puesto"]}">{r["puesto"]}.º</span> <a href="{up}corredores/{c["slug"]}/index.html">{e(c["nombre"])}</a> · {e(r["carrera"])} <time datetime="{r["fecha"]}">{fecha(r["fecha"])}</time></li>' for r, c in resultados)
            res = f'<section class="eq-bloque"><h2>Victorias y podios {temp}</h2><ul class="eq-resultados">{lis}</ul></section>'
        nombres = [eq['nombre']] + eq.get('alias', [])
        desc_eq = f'<p>{e(eq["descripcion"])}</p>' if eq.get('descripcion') else ''
        rel = _lista_noticias(_relacionadas(textos, items, nombres), up)
        urls = eq.get('fuentes', []) + [c['fuente'] for c in cs] + [b['fuente'] for b in eq.get('bajas', [])]
        cuerpo = (f'<div class="article-actions"><a class="back" href="../index.html">Equipos</a></div>'
                  f'<header class="page-head eq-head"><div><p class="tag">{pos_tag}Élite y sub-23 · {temp}</p><h1>{e(eq["nombre"])}</h1>'
                  f'{desc_eq}</div>'
                  f'<dl class="eq-cifras"><div><dt>Corredores</dt><dd>{len(cs)}</dd></div><div><dt>Fichajes</dt><dd>{sum(c["movimiento"] == "ficha" for c in cs)}</dd></div>'
                  f'<div><dt>Victorias {temp}</dt><dd>{vic}</dd></div><div><dt>Podios {temp}</dt><dd>{pod}</dd></div></dl></header>'
                  f'{aviso}{tabla}{res}{bajas}{rel}{_fuentes(urls)}')
        _pagina(f'equipos/{eq["slug"]}/', f'{eq["nombre"]}: plantilla {temp}', f'Plantilla {temp} del {eq["nombre"]}: renovaciones, fichajes, salidas, victorias y podios del equipo élite y sub-23.', cuerpo, up)
        rutas.append(f'equipos/{eq["slug"]}/')
        # Página de cada corredor
        for c in cs:
            v, p = equipos.resumen(c, temp)
            res_c = ''
            if c['resultados']:
                lis = ''.join(f'<li><span class="eq-puesto p{min(r["puesto"], 4)}">{r["puesto"]}.º</span> {e(r["carrera"])} <time datetime="{r["fecha"]}">{fecha(r["fecha"])}</time></li>' for r in c['resultados'])
                res_c = f'<section class="eq-bloque"><h2>Resultados</h2><ul class="eq-resultados">{lis}</ul></section>'
            dest = ''
            if c.get('destacados'):
                lis = ''.join(f'<li><strong>{d["temporada"]}</strong> · {e(d["texto"])}</li>' for d in sorted(c['destacados'], key=lambda d: -d['temporada']))
                dest = f'<section class="eq-bloque"><h2>Palmarés</h2><ul class="eq-destacados">{lis}</ul></section>'
            pf = c.get('perfil', {})
            nac = pf.get('nacimiento') or c.get('nacimiento')
            ficha = [('Equipo', f'<a href="{up}equipos/{eq["slug"]}/index.html">{e(eq["nombre"])}</a>'), ('Situación', e(MOV[c["movimiento"]] + (" (no oficial)" if c.get("oficial") is False else "")))]
            if c.get('desde'):
                ficha.append(('Procede de', e(c['desde'])))
            if nac:
                edad = date.today().year - int(nac[:4]) - (1 if len(nac) == 10 and date.today().strftime('%m-%d') < nac[5:] else 0)
                ficha.append(('Nacimiento', e((fecha(nac) if len(nac) == 10 else nac) + (f' ({edad} años)' if len(nac) == 10 else ''))))
                ficha.append(('Categoría ' + str(temp), 'Sub-23' if temp - int(nac[:4]) <= 22 else 'Élite'))
            for k, etiqueta in (('lugar', 'Lugar de nacimiento'), ('nacionalidad', 'Nacionalidad')):
                if pf.get(k):
                    ficha.append((etiqueta, e(pf[k])))
            if pf.get('altura'):
                ficha.append(('Altura', f'{pf["altura"]:.2f} m'.replace('.', ',')))
            if pf.get('peso'):
                ficha.append(('Peso', f'{pf["peso"]:g} kg'))
            tray = ''
            if c.get('trayectoria'):
                lis = ''.join(f'<li><strong>{e(t["temporadas"])}</strong> {e(t["equipo"])}</li>' for t in c['trayectoria'])
                tray = f'<section class="eq-bloque"><h2>Trayectoria</h2><ul class="eq-trayectoria">{lis}</ul></section>'
            foto = ''
            if c.get('foto'):
                foto = f'<figure class="eq-foto"><img src="{up}{e(c["foto"]["src"])}" alt="{e(c["nombre"])}" width="320" height="400"><figcaption>Foto: {e(c["foto"]["credito"])}</figcaption></figure>'
            dl = ''.join(f'<div><dt>{k}</dt><dd>{val}</dd></div>' for k, val in ficha)
            sub_c = f'<p>{e(pf["completo"])}</p>' if pf.get('completo') and pf['completo'] != c['nombre'] else ''
            rel_c = _lista_noticias(_relacionadas(textos, items, [c['nombre']]), up)
            urls_c = [c['fuente'], pf.get('fuente')] + [r['fuente'] for r in c['resultados']] + [d['fuente'] for d in c.get('destacados', [])] + [t['fuente'] for t in c.get('trayectoria', [])]
            cuerpo = (f'<div class="article-actions"><a class="back" href="{up}equipos/{eq["slug"]}/index.html">{e(eq["nombre"])}</a></div>'
                      f'<header class="page-head eq-head"><div><p class="tag">Corredor · {temp}</p><h1>{e(c["nombre"])}</h1>{sub_c}</div>'
                      f'<dl class="eq-cifras"><div><dt>Victorias {temp}</dt><dd>{v}</dd></div><div><dt>Podios {temp}</dt><dd>{p}</dd></div></dl></header>'
                      f'<div class="eq-perfil">{foto}<dl class="eq-ficha">{dl}</dl></div>{res_c}{dest}{tray}{rel_c}{_fuentes(urls_c)}')
            # Una ficha sin resultados, palmarés ni trayectoria es contenido escaso: no se indexa ni lleva anuncios.
            completa = ficha_completa(c)
            _pagina(f'corredores/{c["slug"]}/', f'{c["nombre"]} ({eq["nombre"]})', f'{c["nombre"]}, corredor del {eq["nombre"]} en {temp}: ficha, victorias, podios y noticias.', cuerpo, up, completa)
            if completa:
                rutas.append(f'corredores/{c["slug"]}/')
    r = datos['ranking']
    cuerpo = (f'<header class="page-head"><div><h1>Equipos</h1><p>Los equipos élite y sub-23 de España en {temp}: plantillas, fichajes y resultados de cada corredor, '
              f'en el orden del ranking de la Copa de España.</p></div></header>'
              f'<p class="eq-nota">{e(r.get("nota", ""))}</p>'
              f'<ol class="eq-lista">{"".join(t for t, eq in zip(tarjetas, datos["equipos"]) if eq.get("copa", True))}</ol>'
              f'<h2 class="eq-subtitulo">Más equipos élite y sub-23</h2>'
              f'<p class="eq-nota">Otros equipos del ranking de la RFEC y nuevos proyectos para {temp}. Vamos completando sus plantillas.</p>'
              f'<ul class="eq-lista">{"".join(t for t, eq in zip(tarjetas, datos["equipos"]) if not eq.get("copa", True))}</ul>')
    _pagina('equipos/', 'Equipos élite y sub-23', f'Plantillas {temp} de los equipos élite y sub-23 de España: renovaciones, fichajes, victorias y podios de cada corredor.', cuerpo, '../')
    return rutas


def main():
    try:
        items = noticias.cargar(ROOT, os.environ.get('CHECK_IMAGES', '1') == '1')
    except noticias.NoticiaInvalida as err:
        sys.exit(str(err))
    for a in items:
        d = os.path.join(ROOT, 'noticias', a['slug'])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(article_page(a))
    open(os.path.join(ROOT, 'noticias', 'index.html'), 'w', encoding='utf-8').write(list_page(items))
    update_home(items)
    update_hero(items)
    update_nav()
    paginas_comunidad()
    pagina_quienes(items)
    pagina_anunciate(items)
    rutas_equipos = paginas_equipos(items)
    adsense()
    analitica()
    menu_admin()
    seguridad()
    version_css()
    version_js()
    sitemap(items, rutas_equipos)
    print(f'{len(items)} noticias generadas. Portada: ' + ' | '.join(a['title'] for a in items[:3]))


if __name__ == '__main__':
    main()
