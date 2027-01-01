# Configurar la comunidad (foro, comentarios y resumen diario)

## 1. Supabase (cuentas y base de datos)

1. Crea una cuenta en supabase.com y un proyecto nuevo (región **West EU (Ireland)** o **Central EU (Frankfurt)**). Guarda la contraseña de la base de datos en un sitio seguro.
2. **SQL Editor → New query**: pega todo `supabase/esquema.sql` y pulsa **Run**.
3. **Authentication → URL Configuration**
   - *Site URL*: la dirección de la web (de momento `https://theflashcycling.com`).
   - *Redirect URLs*: añade `https://theflashcycling.com/**` (y la del dominio propio cuando lo tengáis).
4. **Authentication → Sign In / Providers → Email**: deja activados *Enable Email provider* y *Confirm email*.
5. **Authentication → Emails → SMTP Settings**: activa *Custom SMTP* con los datos SMTP de Brevo (paso 2). Sin esto, Supabase solo envía unos pocos correos por hora.
6. **Authentication → Emails → Templates**: cambia los textos a español (ver abajo).
7. **Project Settings → API**: copia *Project URL*, la clave **anon / publishable** y la clave **service_role / secret**.

## 2. Brevo (envío de correos)

1. Crea una cuenta en brevo.com (plan gratuito: 300 correos al día).
2. **Senders, domains & dedicated IPs → Senders**: añade y verifica el correo remitente (p. ej. `hola@tudominio.com`). Con dominio propio, autentica también el dominio (DKIM y DMARC) para no ir a spam.
3. **SMTP & API → API keys**: crea una clave de API.
4. **SMTP & API → SMTP**: copia servidor, puerto, usuario y clave SMTP para el paso 1.5 de Supabase.

## 3. GitHub (Settings → Secrets and variables → Actions)

| Tipo | Nombre | Valor |
|---|---|---|
| Variable | `SUPABASE_URL` | Project URL de Supabase |
| Variable | `SUPABASE_ANON_KEY` | clave anon / publishable (es pública) |
| Variable | `SITE_URL` | `https://theflashcycling.com` (o el dominio) |
| Variable | `REMITENTE_EMAIL` | correo remitente verificado en Brevo |
| Variable | `CONTACTO_EMAIL` | correo de contacto para las páginas legales |
| Secreto | `SUPABASE_SERVICE_KEY` | clave service_role / secret (¡nunca en la web!) |
| Secreto | `BREVO_API_KEY` | clave de la API de Brevo |

Después: **Actions → Publicar web → Run workflow**.

## 4. Haceros administradores

Registraos en la web, confirmad el correo y en **SQL Editor** ejecutad:

```sql
update public.perfiles set es_admin = true
  where id = (select id from auth.users where email = 'vuestro@correo.com');
```

## 5. Estadísticas de visitas

En **SQL Editor** ejecuta una vez `supabase/estadisticas.sql`. Después, entrando como administrador, el panel está en `/estadisticas/`
(también enlazado desde «Mi cuenta»). Cuenta páginas vistas por sección y página, procedencia (buscador, red social, directo, otra web),
idioma y dispositivo, sin cookies ni IP. La edad solo sale de quien la indica en «Mi cuenta». Para marcar campañas usa `?utm_source=nombre` en los enlaces.
Las palabras exactas que se buscan en Google solo las da Google Search Console.

## Plantillas de correo en español

**Confirm signup** · Asunto: `Confirma tu cuenta en TheFlashCycling`

```html
<h2>¡Bienvenido/a a TheFlashCycling!</h2>
<p>Para activar tu cuenta y entrar en el foro, confirma tu correo:</p>
<p><a href="{{ .ConfirmationURL }}">Confirmar mi cuenta</a></p>
<p>Si no te has registrado, ignora este correo.</p>
```

**Reset password** · Asunto: `Cambia tu contraseña de TheFlashCycling`

```html
<h2>Cambiar la contraseña</h2>
<p>Pulsa el enlace para elegir una contraseña nueva:</p>
<p><a href="{{ .ConfirmationURL }}">Cambiar mi contraseña</a></p>
<p>Si no lo has pedido tú, ignora este correo.</p>
```

**Change email address** · Asunto: `Confirma tu nuevo correo`

```html
<p>Confirma el cambio de correo de tu cuenta de TheFlashCycling:</p>
<p><a href="{{ .ConfirmationURL }}">Confirmar el nuevo correo</a></p>
```
