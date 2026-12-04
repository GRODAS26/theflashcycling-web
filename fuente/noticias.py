#!/usr/bin/env python3
"""Noticias de TheFlashCycling: cargar las publicadas y pasar posts de Instagram de pendiente a publicado.

Es el único sitio que conoce la forma de una noticia y las carpetas de fuente/instagram/.
Lo usan build.py, scripts/resumen_diario.py y la tarea programada que redacta las noticias.

Uso por línea de órdenes (desde la raíz del repo):
  python3 fuente/noticias.py pendientes [N]             lista los próximos N pendientes en orden de trabajo
  python3 fuente/noticias.py publicar CODIGO texto.json  publica el post con la redacción de texto.json
  python3 fuente/noticias.py descartar CODIGO "motivo"   lo retira sin publicar

texto.json (lo único que se redacta):
  {"title", "dek", "category": Actualidad|Fichajes|Resultados|Entrevistas,
   "paragraphs": [...], "sources": [{"label", "url"}], "cover_alt", "slug" (opcional)}
"""
import json, os, re, shutil, sys, unicodedata
from datetime import date, timedelta

CATEGORIAS = ('Actualidad', 'Fichajes', 'Resultados', 'Entrevistas')
OBLIGATORIOS = ('slug', 'title', 'dek', 'date', 'category', 'paragraphs')


class NoticiaInvalida(ValueError):
    pass


def _rutas(root):
    ig = os.path.join(root, 'fuente', 'instagram')
    return (os.path.join(root, 'fuente', 'noticias.json'), os.path.join(ig, 'pendientes'),
            os.path.join(ig, 'procesados'), os.path.join(ig, 'diapositivas'))


def _leer(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def _escribir(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(tmp, path)


def validar(a, root, comprobar_imagenes=True):
    """Lanza NoticiaInvalida si a la noticia le falta algo para poder publicarse."""
    for k in OBLIGATORIOS:
        if not a.get(k):
            raise NoticiaInvalida(f'Falta «{k}» en la noticia {a.get("slug")}')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,120}', a['slug']):  # lo mismo que acepta la tabla de comentarios
        raise NoticiaInvalida(f'Slug no válido: {a["slug"]}')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', a['date']):
        raise NoticiaInvalida(f'Fecha no válida en {a["slug"]}: {a["date"]}')
    cover = a.get('cover')
    if cover and comprobar_imagenes and not os.path.exists(os.path.join(root, cover['src'])):
        raise NoticiaInvalida(f'No existe la imagen {cover["src"]} ({a["slug"]}). Usa CHECK_IMAGES=0 si las imágenes ya están publicadas.')


def cargar(root, comprobar_imagenes=True):
    """Noticias publicadas, validadas, de la más reciente a la más antigua (a igual fecha, el orden del JSON)."""
    data = _leer(_rutas(root)[0])
    slugs = [a.get('slug') for a in data]
    if len(slugs) != len(set(slugs)):
        raise NoticiaInvalida('Hay slugs repetidos en noticias.json')
    for a in data:
        validar(a, root, comprobar_imagenes)
    return sorted(data, key=lambda a: a['date'], reverse=True)


def pendientes(root, hoy=None):
    """Posts por redactar: primero los de los últimos 3 días, luego el resto; siempre del más reciente al más antiguo."""
    pend = _rutas(root)[1]
    if not os.path.isdir(pend):
        return []
    posts = [_leer(os.path.join(pend, f)) for f in os.listdir(pend) if f.endswith('.json')]
    limite = ((hoy or date.today()) - timedelta(days=3)).isoformat()
    return sorted(posts, key=lambda p: (p['fecha'] >= limite, p['fecha']), reverse=True)


def _slug_base(texto):
    s = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    palabras = re.findall(r'[a-z0-9]+', s)
    return '-'.join(palabras)[:70].strip('-') or 'noticia'


def _retirar(root, codigo):
    """Mueve el pendiente a procesados y borra sus diapositivas."""
    _, pend, proc, slides = _rutas(root)
    os.makedirs(proc, exist_ok=True)
    os.replace(os.path.join(pend, f'{codigo}.json'), os.path.join(proc, f'{codigo}.json'))
    shutil.rmtree(os.path.join(slides, codigo), ignore_errors=True)


def _pendiente(root, codigo):
    path = os.path.join(_rutas(root)[1], f'{codigo}.json')
    if not os.path.exists(path):
        raise NoticiaInvalida(f'No hay ningún pendiente con código {codigo}')
    return _leer(path)


def publicar(root, codigo, texto):
    """Convierte el pendiente CODIGO en noticia con la redacción `texto`. Devuelve el slug publicado.

    Fecha, enlace de Instagram y portada salen del pendiente; el slug se hace único si ya existe.
    Si algo no es válido no toca ningún archivo.
    """
    post = _pendiente(root, codigo)
    if texto.get('category') not in CATEGORIAS:
        raise NoticiaInvalida(f'Categoría no válida: {texto.get("category")} (usa {", ".join(CATEGORIAS)})')
    datos = _rutas(root)[0]
    actuales = _leer(datos)
    usados = {a['slug'] for a in actuales}
    base = _slug_base(texto.get('slug') or texto.get('title', ''))
    slug, n = base, 2
    while slug in usados:
        slug, n = f'{base}-{n}', n + 1
    noticia = {
        'slug': slug, 'title': texto.get('title', '').strip(), 'dek': texto.get('dek', '').strip(),
        'date': post['fecha'], 'category': texto['category'], 'instagram_url': post['permalink'],
        'cover': {'src': post['portada'], 'alt': texto.get('cover_alt') or texto.get('title', '')} if post.get('portada') else None,
        'paragraphs': [p for p in texto.get('paragraphs', []) if p.strip()],
        'sources': texto.get('sources', []), 'ai_summary': False, 'gallery': [],
    }
    if not noticia['cover']:
        del noticia['cover']
    validar(noticia, root)
    _escribir(datos, [noticia] + actuales)
    _retirar(root, codigo)
    return slug


def descartar(root, codigo, motivo):
    """Retira el pendiente CODIGO sin publicarlo, guardando el motivo."""
    post = _pendiente(root, codigo)
    post['descartado'] = motivo
    _escribir(os.path.join(_rutas(root)[1], f'{codigo}.json'), post)
    _retirar(root, codigo)


def _main(argv):
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    orden = argv[1] if len(argv) > 1 else ''
    try:
        if orden == 'pendientes':
            lista = pendientes(root)
            n = int(argv[2]) if len(argv) > 2 else len(lista)
            for p in lista[:n]:
                print(f'{p["codigo"]}  {p["fecha"]}  {p.get("tipo", "")}  diapositivas: {len(p.get("diapositivas") or [])}')
            print(f'Total pendientes: {len(lista)}')
        elif orden == 'publicar' and len(argv) == 4:
            print('Publicada:', publicar(root, argv[2], _leer(argv[3])))
        elif orden == 'descartar' and len(argv) == 4:
            descartar(root, argv[2], argv[3])
            print('Descartado:', argv[2])
        else:
            sys.exit(__doc__)
    except NoticiaInvalida as err:
        sys.exit(f'Error: {err}')


if __name__ == '__main__':
    _main(sys.argv)
