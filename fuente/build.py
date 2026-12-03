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
SITE_URL = os.environ.get('SITE_URL', '').rstrip('/')  # p. ej. https://theflashcycling.com
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic']
e = lambda s: html.escape(s or '', quote=True)


def fecha(iso):
    y, m, d = map(int, iso.split('-'))
    return f'{d} {MESES[m-1]} {y}'


def head(title, desc, up, og_img=None, og_type='website', canonical_path=None):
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
    <nav class="wrap nav" aria-label="Principal"><a href="{up}index.html">Inicio</a><a href="{up}noticias/index.html" aria-current="page">Noticias</a><a href="{up}calendario/index.html">Calendario</a><a href="{up}flashback-dr/index.html">FlashBack.DR</a></nav></header>
'''


def foot(up):
    return f'''  <footer class="footer"><div class="wrap footer-line"><div><a class="brand" href="{up}index.html" aria-label="TheFlashCycling, inicio"><span class="brand-art" aria-hidden="true"><img src="{up}media/flashcycling-marca.png" alt="" width="1080" height="1350"></span></a><p>Medio y comunidad del ciclismo amateur.</p></div>
    <div class="footer-links"><a href="https://www.instagram.com/theflashcycling/">Instagram</a><a href="{up}creditos/index.html">Créditos</a></div></div></footer></body></html>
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
    parts.append(f'    <div class="prose">{body}</div>{gal}{src}{igl}</article></main>')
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
    s = re.sub(r'<!--semana-->.*?<!--/semana-->', '', s, flags=re.S)
    s = s.replace('Ver calendario</a></div></article>', f'Ver calendario</a><!--semana-->{semana}<!--/semana--></div></article>', 1)
    open(p, 'w', encoding='utf-8').write(s)


def sitemap(items):
    if not SITE_URL:
        return
    today = date.today().isoformat()
    urls = [('', today), ('noticias/', items[0]['date'] if items else today), ('calendario/', today), ('flashback-dr/', today), ('creditos/', today)]
    urls += [(f'noticias/{a["slug"]}/', a['date']) for a in items]
    xml = ''.join(f'<url><loc>{e(SITE_URL + "/" + u)}</loc><lastmod>{d}</lastmod></url>' for u, d in urls)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>\n')
    open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(
        f'User-agent: *\nDisallow: /fuente/\nSitemap: {SITE_URL}/sitemap.xml\n')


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
    sitemap(items)
    print(f'{len(items)} noticias generadas. Portada: ' + ' | '.join(a['title'] for a in items[:3]))


if __name__ == '__main__':
    main()
