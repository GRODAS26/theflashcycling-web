#!/usr/bin/env python3
"""Genera las plantillas de correo de Supabase (Authentication → Emails → Templates).

Uso: python3 supabase/correos/generar.py   → escribe un .html por plantilla en esta carpeta.
Cada archivo se pega tal cual en el «Body» de su plantilla; el asunto va en ASUNTOS.md.
"""
import os

WEB = 'https://theflashcycling.com'
AQUI = os.path.dirname(os.path.abspath(__file__))
ROJO, CORAL, FONDO, CAJA, TEXTO, SUAVE = '#b52029', '#ff6b6b', '#141414', '#211a1f', '#f2eef1', '#c3bec6'


def correo(previa, titulo, intro, boton, extra, aviso):
    return f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{titulo}</title></head>
<body style="margin:0;padding:0;background:{FONDO}">
<div style="display:none;max-height:0;overflow:hidden">{previa}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{FONDO}"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;background:{CAJA};font-family:Arial,Helvetica,sans-serif">
  <tr><td><a href="{WEB}"><img src="{WEB}/media/email/cabecera.jpg" width="600" alt="TheFlashCycling" style="display:block;width:100%;height:auto;border:0"></a></td></tr>
  <tr><td style="padding:36px 36px 8px">
    <h1 style="margin:0 0 14px;color:{TEXTO};font-size:26px;line-height:1.25">{titulo}</h1>
    <p style="margin:0 0 26px;color:{SUAVE};font-size:16px;line-height:1.6">{intro}</p>
    <table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="background:{ROJO};border-radius:4px">
      <a href="{{{{ .ConfirmationURL }}}}" style="display:inline-block;padding:15px 28px;color:#ffffff;font-size:16px;font-weight:bold;text-decoration:none">{boton}</a>
    </td></tr></table>
    <p style="margin:18px 0 0;color:#8f8a90;font-size:12px;line-height:1.5">Si el botón no funciona, copia este enlace en el navegador:<br><a href="{{{{ .ConfirmationURL }}}}" style="color:{CORAL};word-break:break-all">{{{{ .ConfirmationURL }}}}</a></p>
  </td></tr>
  {extra}
  <tr><td style="padding:20px 36px 32px"><p style="margin:0;color:#8f8a90;font-size:13px;line-height:1.5">{aviso}</p></td></tr>
  <tr><td style="background:{FONDO};padding:24px 36px;border-top:4px solid {ROJO}">
    <p style="margin:0 0 8px;color:{TEXTO};font-size:14px;font-weight:bold">TheFlashCycling · Medio y comunidad del ciclismo amateur</p>
    <p style="margin:0;font-size:13px;line-height:1.8">
      <a href="{WEB}/noticias/" style="color:{CORAL};text-decoration:none">Noticias</a> &nbsp;·&nbsp;
      <a href="{WEB}/foro/" style="color:{CORAL};text-decoration:none">Foro</a> &nbsp;·&nbsp;
      <a href="{WEB}/calendario/" style="color:{CORAL};text-decoration:none">Calendario</a> &nbsp;·&nbsp;
      <a href="https://www.instagram.com/theflashcycling/" style="color:{CORAL};text-decoration:none">Instagram</a>
    </p>
    <p style="margin:10px 0 0;color:#6f6a70;font-size:11px">Has recibido este correo porque alguien usó esta dirección en theflashcycling.com. <a href="{WEB}/privacidad/" style="color:#8f8a90">Privacidad</a></p>
  </td></tr>
</table></td></tr></table>
</body></html>
'''


def fila(icono, titulo, texto):
    return (f'<tr><td style="padding:10px 0;vertical-align:top;width:44px;font-size:22px">{icono}</td>'
            f'<td style="padding:10px 0;vertical-align:top"><p style="margin:0;color:{TEXTO};font-size:15px;font-weight:bold">{titulo}</p>'
            f'<p style="margin:3px 0 0;color:{SUAVE};font-size:14px;line-height:1.5">{texto}</p></td></tr>')


BIENVENIDA = f'''<tr><td style="padding:30px 36px 6px">
    <p style="margin:0 0 6px;color:{CORAL};font-size:12px;font-weight:bold;letter-spacing:2px;text-transform:uppercase">Con tu cuenta puedes</p>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
      {fila("📋", "Publicar en el foro", "Busca equipo o corredores, ofrece tus servicios como entrenador o auxiliar, anuncia carreras, patrocinios y grupetas.")}
      {fila("💬", "Comentar las noticias", "Fichajes, resultados y entrevistas del ciclismo amateur élite y sub-23, cada día.")}
      {fila("📬", "Recibir el resumen diario", "Si lo activas en «Mi cuenta», te enviamos un correo con las noticias y anuncios nuevos. Te das de baja con un clic.")}
    </table>
  </td></tr>'''

PLANTILLAS = {
    'confirmar-registro': ('Confirma tu cuenta en TheFlashCycling', correo(
        'Un clic y ya formas parte de la comunidad del ciclismo amateur.',
        '¡Bienvenido/a a TheFlashCycling!',
        'Ya casi está. Confirma tu correo para activar tu cuenta y entrar en la comunidad del ciclismo amateur.',
        'Confirmar mi cuenta', BIENVENIDA,
        'Si no te has registrado tú, ignora este correo: no se creará ninguna cuenta.')),
    'cambiar-contrasena': ('Cambia tu contraseña de TheFlashCycling', correo(
        'Elige una contraseña nueva para tu cuenta.',
        'Cambiar la contraseña',
        'Hemos recibido una petición para cambiar la contraseña de tu cuenta. Pulsa el botón para elegir una nueva. El enlace caduca en una hora.',
        'Elegir contraseña nueva', '',
        'Si no lo has pedido tú, ignora este correo: tu contraseña actual sigue funcionando.')),
    'cambiar-correo': ('Confirma tu nuevo correo en TheFlashCycling', correo(
        'Confirma el cambio de correo de tu cuenta.',
        'Confirma tu nuevo correo',
        'Has pedido usar esta dirección en tu cuenta de TheFlashCycling. Confírmala para terminar el cambio.',
        'Confirmar el nuevo correo', '',
        'Si no has pedido este cambio, ignora este correo y tu cuenta seguirá igual.')),
    'enlace-acceso': ('Tu enlace para entrar en TheFlashCycling', correo(
        'Tu enlace de acceso a TheFlashCycling.',
        'Entra en tu cuenta',
        'Pulsa el botón para entrar en tu cuenta sin contraseña. El enlace solo sirve una vez.',
        'Entrar en TheFlashCycling', '',
        'Si no lo has pedido tú, ignora este correo.')),
}

if __name__ == '__main__':
    asuntos = ['# Asuntos de las plantillas de correo\n',
               'Supabase → Authentication → Emails → Templates. Pega el asunto en «Subject» y el archivo .html en «Body».\n']
    nombres = {'confirmar-registro': 'Confirm signup', 'cambiar-contrasena': 'Reset password',
               'cambiar-correo': 'Change email address', 'enlace-acceso': 'Magic link'}
    for nombre, (asunto, html) in PLANTILLAS.items():
        open(os.path.join(AQUI, f'{nombre}.html'), 'w', encoding='utf-8').write(html)
        asuntos.append(f'- **{nombres[nombre]}** → `{nombre}.html` · Asunto: `{asunto}`')
    open(os.path.join(AQUI, 'ASUNTOS.md'), 'w', encoding='utf-8').write('\n'.join(asuntos) + '\n')
    print('Plantillas generadas:', ', '.join(PLANTILLAS))
