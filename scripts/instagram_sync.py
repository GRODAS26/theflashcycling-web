#!/usr/bin/env python3
"""Sincroniza las publicaciones de @theflashcycling con la API oficial de Instagram.

Descarga los posts que todavía no están en la web y los deja en
fuente/instagram/pendientes/<CODIGO>.json, con su portada en
contenido/imagenes/ig-<CODIGO>.jpg y, para los posts recientes, todas las
diapositivas en fuente/instagram/diapositivas/<CODIGO>/.

Claude recoge después cada pendiente, lo amplía con información contrastada,
lo añade a fuente/noticias.json y lo mueve a fuente/instagram/procesados/.

Variables de entorno:
  IG_TOKEN   token de larga duración de la API de Instagram (Instagram Login)
  BACKFILL   "1" para recorrer todo el historial de la cuenta (primera vez)
"""
import io, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    sys.exit('Falta Pillow: pip install pillow')

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
IG = os.path.join(ROOT, 'fuente', 'instagram')
PEND, DONE, SLIDES = (os.path.join(IG, d) for d in ('pendientes', 'procesados', 'diapositivas'))
IMGS = os.path.join(ROOT, 'contenido', 'imagenes')
API = 'https://graph.instagram.com'
FIELDS = 'id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,children{media_type,media_url,thumbnail_url}'
IGNORAR = {'DY2atHmoQJj', 'DY2ZRsComey', 'DY2ausDIN_-'}  # posts fijados de presentación (mayo 2026)
DIAS_CON_DIAPOSITIVAS = 45   # a los posts más antiguos solo se les baja la portada
MAX_ANCHO = 1080


def get_json(url):
    for intento in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            cuerpo = e.read().decode('utf-8', 'replace')
            if e.code in (429, 500, 502, 503) and intento < 3:
                time.sleep(10 * (intento + 1)); continue
            # No imprimimos la URL: contiene el token.
            sys.exit(f'Error {e.code} de la API de Instagram: {cuerpo[:300]}')
        except urllib.error.URLError:
            if intento < 3:
                time.sleep(10); continue
            raise


def bajar_imagen(url, destino):
    with urllib.request.urlopen(url, timeout=60) as r:
        im = Image.open(io.BytesIO(r.read())).convert('RGB')
    if im.width > MAX_ANCHO:
        im = im.resize((MAX_ANCHO, round(im.height * MAX_ANCHO / im.width)), Image.LANCZOS)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    im.save(destino, quality=82, optimize=True, progressive=True)
    return os.path.relpath(destino, ROOT).replace(os.sep, '/')


def codigo(permalink):
    m = re.search(r'/(?:p|reel|tv)/([^/?#]+)', permalink or '')
    return m.group(1) if m else None


def conocidos():
    vistos = set(IGNORAR)
    datos = json.load(open(os.path.join(ROOT, 'fuente', 'noticias.json'), encoding='utf-8'))
    for a in datos:
        c = codigo(a.get('instagram_url'))
        if c:
            vistos.add(c)
    for carpeta in (PEND, DONE):
        for f in os.listdir(carpeta):
            if f.endswith('.json'):
                vistos.add(f[:-5])
    return vistos


def url_imagen(item):
    return item.get('thumbnail_url') if item.get('media_type') == 'VIDEO' else item.get('media_url')


def main():
    token = ''.join((os.environ.get('IG_TOKEN') or '').split()).strip('"\'')
    if not token:
        sys.exit('Falta el secreto IG_TOKEN')
    # Diagnóstico sin revelar el token: tipo según su prefijo y longitud.
    tipo = 'Instagram (correcto)' if token.startswith('IG') else ('Facebook/Meta' if token.startswith('EA') else 'desconocido')
    print(f'Token recibido: {len(token)} caracteres, tipo {tipo}.')
    backfill = os.environ.get('BACKFILL') == '1'
    for d in (PEND, DONE, SLIDES, IMGS):
        os.makedirs(d, exist_ok=True)
    vistos = conocidos()
    limite_diapos = datetime.now(timezone.utc) - timedelta(days=DIAS_CON_DIAPOSITIVAS)

    if token.startswith('IG'):
        url = f'{API}/me/media?' + urllib.parse.urlencode({'fields': FIELDS, 'limit': 50, 'access_token': token})
    else:
        # Token de Meta (inicio de sesión unificado o de Facebook). Probamos, por orden:
        # 1) la propia cuenta de Instagram (IG_USER_ID), 2) /me, 3) páginas de Facebook vinculadas.
        fb = 'https://graph.facebook.com/v21.0'
        ig = None
        def probar(u):
            try:
                with urllib.request.urlopen(u, timeout=60) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                print('  ·', json.loads(e.read().decode('utf-8', 'replace')).get('error', {}).get('message', e.code))
                return None
        cand = os.environ.get('IG_USER_ID', '17841476244557615')
        for base in ('https://graph.instagram.com', fb):
            print(f'Probando la cuenta {cand} en {base}…')
            d = probar(f'{base}/{cand}?' + urllib.parse.urlencode({'fields': 'id,username', 'access_token': token}))
            if d and d.get('id'):
                print(f"Acceso correcto a @{d.get('username')}."); ig = d['id']; fb = base; break
        if not ig:
            print('Probando /me…')
            d = probar(f'{fb}/me?' + urllib.parse.urlencode({'fields': 'id,username,name', 'access_token': token}))
            if d and d.get('username'):
                print(f"Acceso correcto a @{d.get('username')}."); ig = d['id']
        if not ig:
            cuentas = probar(f'{fb}/me/accounts?' + urllib.parse.urlencode({'fields': 'name,instagram_business_account{id,username}', 'access_token': token})) or {}
            for pag in cuentas.get('data', []):
                iba = pag.get('instagram_business_account')
                if iba:
                    print(f"Página de Facebook «{pag.get('name')}» vinculada a @{iba.get('username')}.")
                    ig = iba['id']
        if not ig:
            sys.exit('El token no da acceso a la cuenta de Instagram (ver mensajes de arriba).')
        url = f'{fb}/{ig}/media?' + urllib.parse.urlencode({'fields': FIELDS, 'limit': 50, 'access_token': token})
    nuevos, seguidos_conocidos, paginas = 0, 0, 0
    while url:
        pagina = get_json(url); paginas += 1
        for post in pagina.get('data', []):
            c = codigo(post.get('permalink'))
            if not c:
                continue
            if c in vistos:
                seguidos_conocidos += 1
                continue
            seguidos_conocidos = 0
            fecha = datetime.strptime(post['timestamp'], '%Y-%m-%dT%H:%M:%S%z')
            hijos = (post.get('children') or {}).get('data') or [post]
            portada_url = url_imagen(hijos[0]) or url_imagen(post)
            portada = bajar_imagen(portada_url, os.path.join(IMGS, f'ig-{c}.jpg')) if portada_url else None
            diapositivas = []
            if fecha >= limite_diapos:
                for i, h in enumerate(hijos[1:], start=2):
                    u = url_imagen(h)
                    if u:
                        diapositivas.append(bajar_imagen(u, os.path.join(SLIDES, c, f'{i:02d}.jpg')))
            registro = {
                'codigo': c,
                'permalink': post.get('permalink'),
                'fecha': fecha.astimezone(timezone(timedelta(hours=1))).date().isoformat(),
                'tipo': post.get('media_type'),
                'pie': post.get('caption') or '',
                'portada': portada,
                'diapositivas': diapositivas,
                'num_diapositivas': len(hijos),
            }
            json.dump(registro, open(os.path.join(PEND, f'{c}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            vistos.add(c); nuevos += 1
        # Sin backfill paramos en cuanto encadenamos posts ya conocidos.
        if not backfill and seguidos_conocidos >= 12:
            break
        url = (pagina.get('paging') or {}).get('next')
    print(f'{nuevos} publicaciones nuevas en fuente/instagram/pendientes ({paginas} páginas leídas).')


if __name__ == '__main__':
    main()
