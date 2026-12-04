#!/usr/bin/env python3
"""Resumen diario por correo para las personas registradas que lo han pedido.

Junta las noticias publicadas desde ayer (fuente/noticias.json) y los anuncios del foro
de las últimas 24 horas, y lo envía con Brevo a cada usuario con avisos_email = true,
con su enlace personal de baja. Si no hay novedades, no envía nada.

Variables de entorno:
  SUPABASE_URL, SUPABASE_SERVICE_KEY   proyecto de Supabase (clave service_role, secreta)
  BREVO_API_KEY                        clave de la API de Brevo
  REMITENTE_EMAIL                      correo remitente verificado en Brevo
  SITE_URL                             p. ej. https://theflashcycling.com
  DRY_RUN=1                            muestra el resumen sin enviar
"""
import html, json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'fuente'))
from noticias import cargar as cargar_noticias  # noqa: E402
SUPA = os.environ.get('SUPABASE_URL', '').rstrip('/')
KEY = os.environ.get('SUPABASE_SERVICE_KEY', '')
BREVO = os.environ.get('BREVO_API_KEY', '')
BREVO_URL = os.environ.get('BREVO_URL', 'https://api.brevo.com/v3/smtp/email')
REMITENTE = os.environ.get('REMITENTE_EMAIL', '')
SITE = os.environ.get('SITE_URL', '').rstrip('/')
DRY = os.environ.get('DRY_RUN') == '1'
MADRID = timezone(timedelta(hours=1))
CATS = {'corredor-busca-equipo': 'Corredores', 'equipo-busca-corredores': 'Equipos', 'auxiliares': 'Auxiliares',
        'entrenadores': 'Entrenadores', 'servicios': 'Servicios', 'carreras-eventos': 'Carreras',
        'patrocinio': 'Patrocinio', 'grupetas': 'Grupetas'}
e = lambda s: html.escape(str(s or ''), quote=True)


def pedir(url, metodo='GET', cuerpo=None, cabeceras=None):
    req = urllib.request.Request(url, method=metodo, data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                 headers={'Content-Type': 'application/json', **(cabeceras or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode()
            return json.loads(txt) if txt else None
    except urllib.error.HTTPError as err:
        sys.exit(f'Error {err.code} en {url.split("?")[0]}: {err.read().decode()[:300]}')


def supa(ruta):
    return pedir(f'{SUPA}{ruta}', cabeceras={'apikey': KEY, 'Authorization': f'Bearer {KEY}'})


def destinatarios():
    perfiles = supa('/rest/v1/perfiles?select=id,nombre,baja_token&avisos_email=eq.true') or []
    if not perfiles:
        return []
    correos, pagina = {}, 1
    while True:
        r = supa(f'/auth/v1/admin/users?page={pagina}&per_page=1000') or {}
        usuarios = r.get('users', []) if isinstance(r, dict) else r
        for u in usuarios:
            if u.get('email') and u.get('email_confirmed_at'):
                correos[u['id']] = u['email']
        if len(usuarios) < 1000:
            break
        pagina += 1
    return [{'email': correos[p['id']], 'nombre': p['nombre'], 'baja': p['baja_token']} for p in perfiles if p['id'] in correos]


def novedades():
    hoy = datetime.now(MADRID).date()
    desde = (hoy - timedelta(days=1)).isoformat()
    noticias = [a for a in cargar_noticias(ROOT, comprobar_imagenes=False) if a['date'] >= desde]
    hace24 = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%SZ')
    anuncios = supa('/rest/v1/anuncios?' + urllib.parse.urlencode({
        'select': 'id,categoria,titulo,zona', 'oculto': 'eq.false', 'creado': f'gte.{hace24}', 'order': 'creado.desc'})) or []
    return noticias, anuncios


def html_resumen(noticias, anuncios):
    filas = []
    if noticias:
        filas.append('<h2 style="margin:28px 0 10px;font-size:20px;color:#ffffff">Noticias</h2>')
        for a in noticias[:10]:
            img = f'<img src="{e(SITE + "/" + a["cover"]["src"])}" width="96" height="120" alt="" style="display:block;width:96px;height:120px;object-fit:cover;border-radius:2px">' if a.get('cover') else ''
            filas.append(f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 14px"><tr>
<td width="108" valign="top">{img}</td><td valign="top" style="padding-left:12px">
<p style="margin:0 0 4px;font-size:12px;font-weight:700;color:#ff6b6b;text-transform:uppercase">{e(a["category"])}</p>
<a href="{e(SITE)}/noticias/{e(a["slug"])}/" style="color:#ffffff;font-size:17px;font-weight:700;text-decoration:none;line-height:1.25">{e(a["title"])}</a>
<p style="margin:6px 0 0;color:#c3bec6;font-size:14px;line-height:1.45">{e(a["dek"])}</p></td></tr></table>''')
    if anuncios:
        filas.append('<h2 style="margin:28px 0 10px;font-size:20px;color:#ffffff">Nuevo en el foro</h2><ul style="margin:0;padding:0 0 0 18px;color:#f2eef1">')
        for a in anuncios[:15]:
            zona = f' · {e(a["zona"])}' if a.get('zona') else ''
            filas.append(f'<li style="margin:0 0 8px;font-size:15px"><a href="{e(SITE)}/foro/#{e(a["categoria"])}" style="color:#ffffff;font-weight:700">{e(a["titulo"])}</a> <span style="color:#c3bec6">({e(CATS.get(a["categoria"], ""))}{zona})</span></li>')
        if len(anuncios) > 15:
            filas.append(f'<li style="color:#c3bec6">y {len(anuncios) - 15} más en el foro</li>')
        filas.append('</ul>')
    cuerpo = ''.join(filas)
    return f'''<!doctype html><html lang="es"><body style="margin:0;background:#120e11;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#120e11"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#211a1f;border-top:4px solid #c8102e">
<tr><td style="padding:24px 24px 8px"><a href="{e(SITE)}/" style="color:#ffffff;font-size:26px;font-weight:900;font-style:italic;text-decoration:none">THEFLASH CYCLING</a>
<p style="margin:10px 0 0;color:#c3bec6;font-size:15px">Hola, {{{{ params.nombre }}}}. Esto es lo nuevo en el ciclismo amateur:</p></td></tr>
<tr><td style="padding:0 24px 24px">{cuerpo}
<p style="margin:26px 0 0"><a href="{e(SITE)}/noticias/" style="display:inline-block;padding:12px 18px;background:#c8102e;color:#ffffff;font-weight:700;text-decoration:none">Ver todas las noticias</a></p></td></tr>
<tr><td style="padding:16px 24px;border-top:1px solid #52404a;color:#9b929a;font-size:12px;line-height:1.5">
Recibes este correo porque activaste el resumen diario en TheFlashCycling.
<a href="{{{{ params.baja }}}}" style="color:#c3bec6">Darme de baja</a> · <a href="{e(SITE)}/cuenta/" style="color:#c3bec6">Mi cuenta</a></td></tr>
</table></td></tr></table></body></html>'''


def main():
    falta = [n for n, v in (('SUPABASE_URL', SUPA), ('SUPABASE_SERVICE_KEY', KEY), ('SITE_URL', SITE)) if not v]
    if not DRY:
        falta += [n for n, v in (('BREVO_API_KEY', BREVO), ('REMITENTE_EMAIL', REMITENTE)) if not v]
    if falta:
        print('Resumen desactivado: falta configurar ' + ', '.join(falta) + '.')
        return
    noticias, anuncios = novedades()
    if not noticias and not anuncios:
        print('Sin novedades: no se envía nada.')
        return
    gente = destinatarios()
    print(f'{len(noticias)} noticias, {len(anuncios)} anuncios, {len(gente)} destinatarios.')
    if not gente:
        return
    n = len(noticias) + len(anuncios)
    asunto = (f'{noticias[0]["title"]}' + (f' y {n - 1} novedad{"es" if n > 2 else ""} más' if n > 1 else '')) if noticias else f'{len(anuncios)} anuncios nuevos en el foro'
    contenido = html_resumen(noticias, anuncios)
    if DRY:
        print('Asunto:', asunto)
        open('/tmp/resumen.html', 'w', encoding='utf-8').write(contenido.replace('{{ params.nombre }}', gente[0]['nombre']).replace('{{ params.baja }}', '#'))
        return
    for i in range(0, len(gente), 500):
        lote = gente[i:i + 500]
        pedir(BREVO_URL, 'POST', {
            'sender': {'name': 'TheFlashCycling', 'email': REMITENTE},
            'subject': asunto[:150],
            'htmlContent': contenido,
            'headers': {'List-Unsubscribe': f'<{SITE}/cuenta/>'},
            'messageVersions': [{'to': [{'email': g['email'], 'name': g['nombre']}],
                                 'params': {'nombre': g['nombre'], 'baja': f'{SITE}/baja/?t={g["baja"]}'}} for g in lote],
        }, {'api-key': BREVO, 'accept': 'application/json'})
    print(f'Resumen enviado a {len(gente)} personas.')


if __name__ == '__main__':
    main()
