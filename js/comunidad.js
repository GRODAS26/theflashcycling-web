/* TheFlashCycling · comunidad: cuentas, foro, comentarios, baja de avisos y moderación.
   Usa Supabase (configurado en js/config.js). Todo el contenido de usuarios se inserta
   como texto (esc / textContent), nunca como HTML. */
{
  const SCRIPT = document.currentScript;
  const RAIZ = (SCRIPT && SCRIPT.dataset.raiz) || '';
  const CFG = window.TFC_CONFIG || {};

  const CATEGORIAS = [
    ['corredor-busca-equipo', 'Corredores', 'Corredores que buscan equipo'],
    ['equipo-busca-corredores', 'Equipos', 'Equipos que buscan corredores'],
    ['auxiliares', 'Auxiliares', 'Auxiliares y staff: mecánicos, masajistas, directores, conductores'],
    ['entrenadores', 'Entrenadores', 'Entrenadores y preparadores'],
    ['servicios', 'Servicios', 'Servicios: nutrición, fisio, biomecánica, fotografía…'],
    ['carreras-eventos', 'Carreras', 'Carreras y eventos: inscripciones, voluntarios, organización'],
    ['patrocinio', 'Patrocinio', 'Patrocinio: marcas y equipos'],
    ['grupetas', 'Grupetas', 'Salidas y grupetas'],
  ];
  const CAT = Object.fromEntries(CATEGORIAS.map(([id, corto, largo]) => [id, { corto, largo }]));
  const TIPOS = { corredor: 'Corredor/a', equipo: 'Equipo', entrenador: 'Entrenador/a', auxiliar: 'Auxiliar / staff',
                  organizador: 'Organizador/a', marca: 'Marca', aficionado: 'Aficionado/a' };

  const EDADES = ['-18', '18-24', '25-34', '35-44', '45-54', '55+'];

  const $ = (sel, raiz = document) => raiz.querySelector(sel);
  const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const parrafos = (t) => esc(t).replace(/\n{2,}/g, '</p><p>').replace(/\n/g, '<br>');
  const fecha = (iso) => new Date(iso).toLocaleDateString('es-ES', { day: 'numeric', month: 'short', year: 'numeric' });
  const hace = (iso) => {
    const m = Math.round((Date.now() - new Date(iso)) / 60000);
    if (m < 1) return 'ahora';
    if (m < 60) return `hace ${m} min`;
    if (m < 1440) return `hace ${Math.round(m / 60)} h`;
    return fecha(iso);
  };
  const errorTexto = (err) => {
    const m = (err && (err.message || err.error_description)) || 'Algo ha fallado. Inténtalo de nuevo.';
    if (/Invalid login credentials/i.test(m)) return 'Correo o contraseña incorrectos.';
    if (/Email not confirmed/i.test(m)) return 'Todavía no has confirmado tu correo. Revisa tu bandeja de entrada (y el spam).';
    if (/already registered/i.test(m)) return 'Ya hay una cuenta con ese correo. Prueba a entrar o a recuperar la contraseña.';
    if (/Password should be at least/i.test(m)) return 'La contraseña tiene que tener al menos 8 caracteres.';
    if (/rate limit|too many/i.test(m)) return 'Demasiados intentos seguidos. Espera unos minutos.';
    if (/Failed to fetch|NetworkError/i.test(m)) return 'No hay conexión. Revisa tu internet e inténtalo de nuevo.';
    return m;
  };
  const urlCuenta = () => `${RAIZ}cuenta/index.html?volver=${encodeURIComponent(location.pathname + location.search + location.hash)}`;

  let sb = null;
  try {
    if (CFG.supabaseUrl && CFG.supabaseKey && window.supabase) sb = window.supabase.createClient(CFG.supabaseUrl, CFG.supabaseKey);
  } catch (e) { sb = null; }

  let perfilCache;
  async function sesion() {
    if (!sb) return null;
    const { data } = await sb.auth.getSession();
    return data.session;
  }
  async function miPerfil(forzar) {
    if (perfilCache !== undefined && !forzar) return perfilCache;
    const { data, error } = await sb.rpc('mi_perfil');
    perfilCache = error ? null : (data && data[0]) || null;
    return perfilCache;
  }
  function pronto(el) {
    el.innerHTML = '<div class="puerta"><p><strong>La comunidad de TheFlashCycling abre muy pronto.</strong></p><p>Podrás publicar anuncios en el foro, comentar las noticias y recibir un resumen diario por correo.</p></div>';
  }
  function puerta(el, titulo, texto) {
    el.innerHTML = `<div class="puerta"><p><strong>${esc(titulo)}</strong></p><p>${esc(texto)}</p>
      <div class="puerta-acciones"><a class="button" href="${urlCuenta()}">Entrar</a><a class="button button-secundario" href="${urlCuenta()}#registro">Crear cuenta gratis</a></div></div>`;
  }
  function mensaje(el, texto, tipo = 'ok') {
    if (!el) return;
    el.textContent = texto;
    el.className = `mensaje mensaje-${tipo}`;
    el.hidden = !texto;
  }
  async function denunciar(tipo, id, boton) {
    boton.disabled = true;
    const { error } = await sb.from('denuncias').insert({ tipo, objetivo: id });
    boton.textContent = error && !/duplicate/i.test(error.message) ? 'No se pudo enviar' : 'Denunciado · lo revisaremos';
  }

  /* ---------------- FORO ---------------- */
  async function foro(el) {
    if (!sb) return pronto(el);
    if (!(await sesion())) {
      return puerta(el, 'El foro es solo para personas registradas.',
        'Crea tu cuenta gratis para ver los anuncios y publicar el tuyo: corredores que buscan equipo, equipos que buscan corredores, entrenadores, auxiliares, carreras, patrocinio y grupetas.');
    }
    const yo = await miPerfil();
    const filtros = ['<button type="button" class="chip" data-cat="" aria-pressed="true">Todos <span data-n=""></span></button>']
      .concat(CATEGORIAS.map(([id, corto]) => `<button type="button" class="chip" data-cat="${id}" aria-pressed="false">${corto} <span data-n="${id}"></span></button>`)).join('');
    el.innerHTML = `
      <div class="foro-barra">
        <div class="chips" role="group" aria-label="Filtrar por sección">${filtros}</div>
        <div class="foro-acciones">
          <label class="buscar"><span class="sr-only">Buscar en el foro</span><input type="search" id="foro-buscar" placeholder="Buscar: escalador, Galicia, sub-23…"></label>
          <button type="button" class="button" id="foro-nuevo" aria-expanded="false" aria-controls="foro-form">Publicar anuncio</button>
        </div>
      </div>
      <form id="foro-form" class="tarjeta formulario" hidden>
        <h2>Nuevo anuncio</h2>
        <label>Sección<select name="categoria" required>${CATEGORIAS.map(([id, , largo]) => `<option value="${id}">${esc(largo)}</option>`).join('')}</select></label>
        <label>Título<input name="titulo" required minlength="5" maxlength="120" placeholder="Ej.: Escalador sub-23 busca equipo élite para 2027"></label>
        <label>Descripción<textarea name="texto" required minlength="20" maxlength="3000" rows="6" placeholder="Cuéntalo con detalle: experiencia, resultados, qué buscas y qué ofreces."></textarea></label>
        <div class="dos-columnas">
          <label>Zona <small>(opcional)</small><input name="zona" maxlength="80" placeholder="Ej.: Galicia, Madrid, toda España"></label>
          <label>Contacto <small>(opcional)</small><input name="contacto" maxlength="200" placeholder="Correo, teléfono o Instagram"></label>
        </div>
        <p class="nota">Lo verán todos los usuarios registrados. Pon solo los datos de contacto que quieras compartir. Al publicar aceptas las <a href="${RAIZ}normas/index.html">normas del foro</a>.</p>
        <div class="form-acciones"><button class="button" type="submit">Publicar</button><button class="button button-secundario" type="button" id="foro-cancelar">Cancelar</button></div>
        <p class="mensaje" hidden></p>
      </form>
      <p class="foro-resumen" id="foro-resumen"></p>
      <div class="anuncios" id="anuncios"><p class="cargando">Cargando anuncios…</p></div>`;

    const lista = $('#anuncios', el), form = $('#foro-form', el), boton = $('#foro-nuevo', el);
    let anuncios = [];
    let filtro = (location.hash.slice(1) && CAT[location.hash.slice(1)]) ? location.hash.slice(1) : '';
    let q = '';

    const abrir = (abierto) => { form.hidden = !abierto; boton.setAttribute('aria-expanded', String(abierto)); if (abierto) form.titulo.focus(); };
    boton.addEventListener('click', () => abrir(form.hidden));
    $('#foro-cancelar', el).addEventListener('click', () => abrir(false));

    function pintar() {
      el.querySelectorAll('.chip').forEach((c) => c.setAttribute('aria-pressed', String(c.dataset.cat === filtro)));
      el.querySelectorAll('[data-n]').forEach((s) => {
        const n = s.dataset.n ? anuncios.filter((a) => a.categoria === s.dataset.n).length : anuncios.length;
        s.textContent = n ? `(${n})` : '';
      });
      const t = q.toLowerCase();
      const vis = anuncios.filter((a) => (!filtro || a.categoria === filtro) &&
        (!t || [a.titulo, a.texto, a.zona].join(' ').toLowerCase().includes(t)));
      $('#foro-resumen', el).textContent = vis.length === 1 ? '1 anuncio' : `${vis.length} anuncios`;
      if (!vis.length) {
        lista.innerHTML = `<div class="vacio"><p>${anuncios.length ? 'No hay anuncios con ese filtro.' : 'Todavía no hay anuncios.'}</p><p>¿Buscas algo? <button type="button" class="enlace" data-accion="publicar">Publica el primero</button>.</p></div>`;
        return;
      }
      lista.innerHTML = vis.map((a) => {
        const autor = a.perfiles || {};
        const mio = yo && a.autor === yo.id;
        return `<article class="anuncio tarjeta${a.oculto ? ' oculto' : ''}" data-id="${a.id}">
          <p class="anuncio-meta"><span class="tag">${esc(CAT[a.categoria] ? CAT[a.categoria].corto : a.categoria)}</span>${a.zona ? `<span class="zona">${esc(a.zona)}</span>` : ''}<time datetime="${esc(a.creado)}">${hace(a.creado)}</time>${a.oculto ? '<span class="tag tag-aviso">Oculto</span>' : ''}</p>
          <h3>${esc(a.titulo)}</h3>
          <div class="anuncio-texto"><p>${parrafos(a.texto)}</p></div>
          ${a.contacto ? `<p class="contacto"><strong>Contacto:</strong> ${esc(a.contacto)}</p>` : ''}
          <p class="autor">${esc(autor.nombre || 'Usuario')} · ${esc(TIPOS[autor.tipo] || '')}</p>
          <div class="acciones">
            ${mio ? '' : '<button type="button" class="enlace" data-accion="denunciar">Denunciar</button>'}
            ${mio || (yo && yo.es_admin) ? '<button type="button" class="enlace peligro" data-accion="borrar">Borrar</button>' : ''}
            ${yo && yo.es_admin ? `<button type="button" class="enlace" data-accion="ocultar">${a.oculto ? 'Mostrar' : 'Ocultar'}</button>` : ''}
          </div></article>`;
      }).join('');
    }

    async function cargar() {
      const { data, error } = await sb.from('anuncios')
        .select('id,categoria,titulo,texto,zona,contacto,oculto,creado,autor,perfiles(nombre,tipo)')
        .order('creado', { ascending: false }).limit(300);
      if (error) { lista.innerHTML = `<p class="mensaje mensaje-error">${esc(errorTexto(error))}</p>`; return; }
      anuncios = data || [];
      pintar();
    }

    el.querySelector('.chips').addEventListener('click', (ev) => {
      const c = ev.target.closest('.chip'); if (!c) return;
      filtro = c.dataset.cat;
      history.replaceState(null, '', filtro ? `#${filtro}` : location.pathname + location.search);
      pintar();
    });
    $('#foro-buscar', el).addEventListener('input', (ev) => { q = ev.target.value.trim(); pintar(); });
    lista.addEventListener('click', async (ev) => {
      const b = ev.target.closest('[data-accion]'); if (!b) return;
      if (b.dataset.accion === 'publicar') return abrir(true);
      const id = Number(b.closest('[data-id]').dataset.id);
      const a = anuncios.find((x) => x.id === id);
      if (b.dataset.accion === 'denunciar') return denunciar('anuncio', id, b);
      if (b.dataset.accion === 'borrar') {
        if (!confirm('¿Borrar este anuncio? No se puede deshacer.')) return;
        const { error } = await sb.from('anuncios').delete().eq('id', id);
        if (error) return alert(errorTexto(error));
        anuncios = anuncios.filter((x) => x.id !== id); pintar();
      }
      if (b.dataset.accion === 'ocultar') {
        const { error } = await sb.from('anuncios').update({ oculto: !a.oculto }).eq('id', id);
        if (error) return alert(errorTexto(error));
        a.oculto = !a.oculto; pintar();
      }
    });
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const f = new FormData(form), aviso = $('.mensaje', form), enviar = form.querySelector('[type=submit]');
      const datos = { categoria: f.get('categoria'), titulo: f.get('titulo').trim(), texto: f.get('texto').trim(),
                      zona: f.get('zona').trim() || null, contacto: f.get('contacto').trim() || null };
      enviar.disabled = true;
      const { error } = await sb.from('anuncios').insert(datos);
      enviar.disabled = false;
      if (error) return mensaje(aviso, errorTexto(error), 'error');
      form.reset(); abrir(false);
      filtro = datos.categoria; await cargar();
    });
    cargar();
  }

  /* ---------------- COMENTARIOS ---------------- */
  async function comentarios(sec) {
    if (!sb) return; // sin configurar: la sección queda oculta
    sec.hidden = false;
    const cuerpo = $('.com-cuerpo', sec), noticia = sec.dataset.noticia;
    if (!(await sesion())) {
      return puerta(cuerpo, 'Los comentarios son para personas registradas.', 'Crea tu cuenta gratis para leer los comentarios y dar tu opinión sobre esta noticia.');
    }
    const yo = await miPerfil();
    cuerpo.innerHTML = `<div class="com-lista"><p class="cargando">Cargando comentarios…</p></div>
      <form class="com-form formulario">
        <label><span class="sr-only">Tu comentario</span><textarea name="texto" rows="3" required minlength="2" maxlength="1500" placeholder="Escribe tu comentario…"></textarea></label>
        <div class="form-acciones"><button class="button" type="submit">Comentar</button><span class="nota">Comentas como <strong>${esc(yo ? yo.nombre : '')}</strong>. <a href="${RAIZ}normas/index.html">Normas</a></span></div>
        <p class="mensaje" hidden></p>
      </form>`;
    const lista = $('.com-lista', cuerpo), form = $('.com-form', cuerpo);
    let items = [];
    const pintar = () => {
      lista.innerHTML = items.length ? items.map((c) => {
        const mio = yo && c.autor === yo.id;
        return `<article class="comentario${c.oculto ? ' oculto' : ''}" data-id="${c.id}">
          <p class="comentario-meta"><strong>${esc((c.perfiles || {}).nombre || 'Usuario')}</strong> · <span>${esc(TIPOS[(c.perfiles || {}).tipo] || '')}</span> · <time datetime="${esc(c.creado)}">${hace(c.creado)}</time>${c.oculto ? ' <span class="tag tag-aviso">Oculto</span>' : ''}</p>
          <p>${parrafos(c.texto)}</p>
          <div class="acciones">
            ${mio ? '' : '<button type="button" class="enlace" data-accion="denunciar">Denunciar</button>'}
            ${mio || (yo && yo.es_admin) ? '<button type="button" class="enlace peligro" data-accion="borrar">Borrar</button>' : ''}
            ${yo && yo.es_admin ? `<button type="button" class="enlace" data-accion="ocultar">${c.oculto ? 'Mostrar' : 'Ocultar'}</button>` : ''}
          </div></article>`;
      }).join('') : '<p class="vacio">Todavía no hay comentarios. Sé el primero.</p>';
    };
    const cargar = async () => {
      const { data, error } = await sb.from('comentarios').select('id,texto,oculto,creado,autor,perfiles(nombre,tipo)')
        .eq('noticia', noticia).order('creado', { ascending: true }).limit(500);
      if (error) { lista.innerHTML = `<p class="mensaje mensaje-error">${esc(errorTexto(error))}</p>`; return; }
      items = data || []; pintar();
    };
    lista.addEventListener('click', async (ev) => {
      const b = ev.target.closest('[data-accion]'); if (!b) return;
      const id = Number(b.closest('[data-id]').dataset.id), c = items.find((x) => x.id === id);
      if (b.dataset.accion === 'denunciar') return denunciar('comentario', id, b);
      if (b.dataset.accion === 'borrar') {
        if (!confirm('¿Borrar este comentario?')) return;
        const { error } = await sb.from('comentarios').delete().eq('id', id);
        if (error) return alert(errorTexto(error));
        items = items.filter((x) => x.id !== id); pintar();
      }
      if (b.dataset.accion === 'ocultar') {
        const { error } = await sb.from('comentarios').update({ oculto: !c.oculto }).eq('id', id);
        if (error) return alert(errorTexto(error));
        c.oculto = !c.oculto; pintar();
      }
    });
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const texto = form.texto.value.trim(), aviso = $('.mensaje', form), b = form.querySelector('[type=submit]');
      if (texto.length < 2) return;
      b.disabled = true;
      const { error } = await sb.from('comentarios').insert({ noticia, texto });
      b.disabled = false;
      if (error) return mensaje(aviso, errorTexto(error), 'error');
      form.reset(); mensaje(aviso, ''); await cargar();
    });
    cargar();
  }

  /* ---------------- CUENTA ---------------- */
  async function cuenta(el) {
    if (!sb) return pronto(el);
    const volver = new URLSearchParams(location.search).get('volver');
    const destino = volver && volver.startsWith('/') && !volver.startsWith('//') ? volver : null;
    const redirect = `${location.origin}${location.pathname}`;

    sb.auth.onAuthStateChange((evento) => { if (evento === 'PASSWORD_RECOVERY') nuevaClave(); });

    function nuevaClave() {
      el.innerHTML = `<form class="tarjeta formulario estrecho" id="f-clave"><h2>Nueva contraseña</h2>
        <label>Contraseña nueva<input type="password" name="clave" required minlength="8" autocomplete="new-password"></label>
        <button class="button" type="submit">Guardar contraseña</button><p class="mensaje" hidden></p></form>`;
      const f = $('#f-clave', el);
      f.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const { error } = await sb.auth.updateUser({ password: f.clave.value });
        if (error) return mensaje($('.mensaje', f), errorTexto(error), 'error');
        mensaje($('.mensaje', f), 'Contraseña cambiada. Ya puedes usar tu cuenta.');
        setTimeout(() => location.replace(redirect), 1500);
      });
    }

    async function conectado() {
      const yo = await miPerfil(true);
      if (destino) { location.replace(destino); return; }
      if (!yo) { el.innerHTML = '<p class="mensaje mensaje-error">No se pudo cargar tu perfil. Recarga la página.</p>'; return; }
      el.innerHTML = `
        ${yo.es_admin ? `<div class="tarjeta panel-admin"><h2>Administración</h2><div class="acciones">
          <a class="button button-grande" href="${RAIZ}admin/index.html">Moderación: denuncias</a>
          <a class="button button-grande" href="${RAIZ}estadisticas/index.html">Estadísticas de la web</a></div></div>` : ''}
        <div class="cuenta-grid">
          <form class="tarjeta formulario" id="f-perfil"><h2>Tu perfil</h2>
            <label>Nombre público<input name="nombre" required minlength="2" maxlength="60" value="${esc(yo.nombre)}"></label>
            <label>Perfil<select name="tipo">${Object.entries(TIPOS).map(([k, v]) => `<option value="${k}"${k === yo.tipo ? ' selected' : ''}>${v}</option>`).join('')}</select></label>
            <label>Franja de edad (opcional)<select name="edad"><option value="">Prefiero no decirlo</option>${EDADES.map((x) => `<option value="${x}"${x === yo.franja_edad ? ' selected' : ''}>${x === '-18' ? 'Menos de 18' : x === '55+' ? '55 o más' : x.replace('-', ' a ')}</option>`).join('')}</select></label>
            <p class="nota">Solo se usa en estadísticas agrupadas, nunca se muestra a otras personas.</p>
            <label class="check"><input type="checkbox" name="avisos"${yo.avisos_email ? ' checked' : ''}><span>Quiero recibir por correo un resumen diario con las noticias y los anuncios nuevos del foro.</span></label>
            <p class="nota">Puedes darte de baja cuando quieras desde aquí o desde el enlace de cada correo.</p>
            <button class="button" type="submit">Guardar cambios</button><p class="mensaje" hidden></p>
          </form>
          <div class="tarjeta"><h2>Tus anuncios</h2><div id="mis-anuncios"><p class="cargando">Cargando…</p></div>
            <p><a class="button" href="${RAIZ}foro/index.html">Ir al foro</a></p>
          </div>
          <div class="tarjeta"><h2>Sesión</h2>
            <p><button class="button button-secundario" type="button" id="b-salir">Cerrar sesión</button></p>
            <details><summary>Borrar mi cuenta</summary><p>Se borrarán tu perfil, tus anuncios y tus comentarios. No se puede deshacer.</p>
              <button class="button peligro" type="button" id="b-borrar">Borrar mi cuenta definitivamente</button></details>
          </div>
        </div>`;
      const fp = $('#f-perfil', el);
      fp.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const cambios = { nombre: fp.nombre.value.trim(), tipo: fp.tipo.value, avisos_email: fp.avisos.checked };
        if ((fp.edad.value || null) !== (yo.franja_edad || null)) cambios.franja_edad = fp.edad.value || null;
        const { error } = await sb.from('perfiles').update(cambios).eq('id', yo.id);
        mensaje($('.mensaje', fp), error ? errorTexto(error) : 'Guardado.', error ? 'error' : 'ok');
        if (!error) perfilCache = undefined;
      });
      $('#b-salir', el).addEventListener('click', async () => { await sb.auth.signOut(); location.replace(redirect); });
      $('#b-borrar', el).addEventListener('click', async () => {
        if (!confirm('¿Seguro que quieres borrar tu cuenta y todo lo que has publicado?')) return;
        const { error } = await sb.rpc('borrar_mi_cuenta');
        if (error) return alert(errorTexto(error));
        await sb.auth.signOut(); location.replace(`${RAIZ}index.html`);
      });
      const { data: mios } = await sb.from('anuncios').select('id,titulo,categoria,creado,caduca,oculto').eq('autor', yo.id).order('creado', { ascending: false });
      const ma = $('#mis-anuncios', el);
      ma.innerHTML = mios && mios.length ? `<ul class="mis-anuncios">${mios.map((a) => `<li data-id="${a.id}"><span>${esc(a.titulo)}</span> <small>${esc(CAT[a.categoria] ? CAT[a.categoria].corto : '')} · ${new Date(a.caduca) < new Date() ? 'caducado' : `caduca el ${fecha(a.caduca)}`}${a.oculto ? ' · oculto por moderación' : ''}</small> <button type="button" class="enlace peligro">Borrar</button></li>`).join('')}</ul>` : '<p>Todavía no has publicado ningún anuncio.</p>';
      ma.addEventListener('click', async (ev) => {
        const b = ev.target.closest('button'); if (!b || !confirm('¿Borrar este anuncio?')) return;
        const li = b.closest('li'); const { error } = await sb.from('anuncios').delete().eq('id', Number(li.dataset.id));
        if (!error) li.remove();
      });
    }

    function desconectado() {
      el.innerHTML = `
        <div class="cuenta-grid dos">
          <form class="tarjeta formulario" id="f-entrar"><h2>Entrar</h2>
            <label>Correo<input type="email" name="email" required autocomplete="email"></label>
            <label>Contraseña<input type="password" name="clave" required autocomplete="current-password"></label>
            <button class="button" type="submit">Entrar</button>
            <button class="enlace" type="button" id="b-olvido">He olvidado mi contraseña</button>
            <p class="mensaje" hidden></p>
          </form>
          <form class="tarjeta formulario" id="registro"><h2>Crear cuenta</h2>
            <label>Nombre público<input name="nombre" required minlength="2" maxlength="60" autocomplete="name" placeholder="Cómo te verán en el foro"></label>
            <label>Correo<input type="email" name="email" required autocomplete="email"></label>
            <label>Contraseña <small>(mínimo 8 caracteres)</small><input type="password" name="clave" required minlength="8" autocomplete="new-password"></label>
            <label>¿Quién eres?<select name="tipo">${Object.entries(TIPOS).map(([k, v]) => `<option value="${k}"${k === 'aficionado' ? ' selected' : ''}>${v}</option>`).join('')}</select></label>
            <label class="check"><input type="checkbox" name="normas" required><span>Acepto las <a href="${RAIZ}normas/index.html">normas del foro</a> y la <a href="${RAIZ}privacidad/index.html">política de privacidad</a>.</span></label>
            <label class="check"><input type="checkbox" name="avisos"><span>Quiero recibir por correo un resumen diario con las noticias y los anuncios nuevos del foro. <small>(Opcional; puedes darte de baja cuando quieras.)</small></span></label>
            <button class="button" type="submit">Crear cuenta</button>
            <p class="mensaje" hidden></p>
          </form>
        </div>`;
      const fe = $('#f-entrar', el), fr = $('#registro', el);
      fe.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const b = fe.querySelector('[type=submit]'); b.disabled = true;
        const { error } = await sb.auth.signInWithPassword({ email: fe.email.value.trim(), password: fe.clave.value });
        b.disabled = false;
        if (error) return mensaje($('.mensaje', fe), errorTexto(error), 'error');
        conectado();
      });
      $('#b-olvido', el).addEventListener('click', async () => {
        const email = fe.email.value.trim();
        if (!email) { fe.email.focus(); return mensaje($('.mensaje', fe), 'Escribe tu correo arriba y vuelve a pulsar.', 'error'); }
        const { error } = await sb.auth.resetPasswordForEmail(email, { redirectTo: redirect });
        mensaje($('.mensaje', fe), error ? errorTexto(error) : 'Si hay una cuenta con ese correo, te hemos enviado un enlace para cambiar la contraseña.', error ? 'error' : 'ok');
      });
      fr.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const b = fr.querySelector('[type=submit]'); b.disabled = true;
        const { data, error } = await sb.auth.signUp({
          email: fr.email.value.trim(), password: fr.clave.value,
          options: { emailRedirectTo: redirect, data: { nombre: fr.nombre.value.trim(), tipo: fr.tipo.value, avisos_email: fr.avisos.checked } },
        });
        b.disabled = false;
        if (error) return mensaje($('.mensaje', fr), errorTexto(error), 'error');
        if (data.session) return conectado();
        fr.innerHTML = `<h2>Revisa tu correo</h2><p>Te hemos enviado un enlace a <strong>${esc(fr.email.value)}</strong> para confirmar la cuenta. Ábrelo y ya podrás entrar. Si no lo ves, mira en la carpeta de spam.</p>`;
      });
      if (location.hash === '#registro') fr.scrollIntoView();
    }

    // Si vuelve de un enlace de recuperación, Supabase lanzará PASSWORD_RECOVERY.
    if (/type=recovery/.test(location.hash)) return;
    (await sesion()) ? conectado() : desconectado();
  }

  /* ---------------- BAJA ---------------- */
  async function baja(el) {
    if (!sb) return pronto(el);
    const token = new URLSearchParams(location.search).get('t');
    if (!token || !/^[0-9a-f-]{36}$/i.test(token)) { el.innerHTML = '<p>El enlace de baja no es válido. Puedes darte de baja desde <a href="../cuenta/index.html">Mi cuenta</a>.</p>'; return; }
    const { data, error } = await sb.rpc('darse_de_baja', { token });
    el.innerHTML = error || !data
      ? '<p>No hemos podido darte de baja con este enlace. Hazlo desde <a href="../cuenta/index.html">Mi cuenta</a>.</p>'
      : '<div class="puerta"><p><strong>Listo: ya no recibirás el resumen diario.</strong></p><p>Puedes volver a activarlo cuando quieras desde <a href="../cuenta/index.html">Mi cuenta</a>.</p></div>';
  }

  /* ---------------- MODERACIÓN ---------------- */
  async function admin(el) {
    if (!sb) return pronto(el);
    if (!(await sesion())) return puerta(el, 'Zona de moderación.', 'Entra con una cuenta de administración.');
    const yo = await miPerfil();
    if (!yo || !yo.es_admin) { el.innerHTML = '<p>Esta zona es solo para la administración.</p>'; return; }
    const { data: den, error } = await sb.from('denuncias').select('id,tipo,objetivo,motivo,creado').eq('resuelta', false).order('creado');
    if (error) { el.innerHTML = `<p class="mensaje mensaje-error">${esc(errorTexto(error))}</p>`; return; }
    if (!den.length) { el.innerHTML = '<p class="vacio">No hay denuncias pendientes.</p>'; return; }
    const ids = (t) => [...new Set(den.filter((d) => d.tipo === t).map((d) => d.objetivo))];
    const [{ data: an }, { data: co }] = await Promise.all([
      ids('anuncio').length ? sb.from('anuncios').select('id,titulo,texto,oculto').in('id', ids('anuncio')) : { data: [] },
      ids('comentario').length ? sb.from('comentarios').select('id,texto,noticia,oculto').in('id', ids('comentario')) : { data: [] },
    ]);
    const contenido = (d) => (d.tipo === 'anuncio' ? (an || []) : (co || [])).find((x) => x.id === d.objetivo);
    el.innerHTML = den.map((d) => {
      const c = contenido(d);
      return `<article class="tarjeta denuncia" data-id="${d.id}" data-tipo="${d.tipo}" data-obj="${d.objetivo}">
        <p class="anuncio-meta"><span class="tag">${d.tipo === 'anuncio' ? 'Anuncio' : 'Comentario'}</span><time>${hace(d.creado)}</time>${c && c.oculto ? '<span class="tag tag-aviso">Ya oculto</span>' : ''}</p>
        ${c ? `<h3>${esc(c.titulo || `Comentario en ${c.noticia}`)}</h3><p>${parrafos((c.texto || '').slice(0, 600))}</p>` : '<p><em>El contenido ya no existe.</em></p>'}
        <div class="acciones">${c && !c.oculto ? '<button type="button" class="button peligro" data-accion="ocultar">Ocultar contenido</button>' : ''}<button type="button" class="button button-secundario" data-accion="resolver">Marcar como revisada</button></div></article>`;
    }).join('');
    el.addEventListener('click', async (ev) => {
      const b = ev.target.closest('[data-accion]'); if (!b) return;
      const art = b.closest('[data-id]'), tabla = art.dataset.tipo === 'anuncio' ? 'anuncios' : 'comentarios';
      if (b.dataset.accion === 'ocultar') await sb.from(tabla).update({ oculto: true }).eq('id', Number(art.dataset.obj));
      await sb.from('denuncias').update({ resuelta: true }).eq('id', Number(art.dataset.id));
      art.remove();
      if (!el.querySelector('.denuncia')) el.innerHTML = '<p class="vacio">No hay denuncias pendientes.</p>';
    });
  }

  /* ---------------- ESTADÍSTICAS ---------------- */
  async function estadisticas(el) {
    if (!sb) return pronto(el);
    if (!(await sesion())) return puerta(el, 'Zona de administración.', 'Entra con una cuenta de administración.');
    const yo = await miPerfil();
    if (!yo || !yo.es_admin) { el.innerHTML = '<p>Esta zona es solo para la administración.</p>'; return; }
    const SEC = { inicio: 'Inicio', noticias: 'Noticias', equipos: 'Equipos', corredores: 'Corredores', foro: 'Foro', calendario: 'Calendario',
                  'flashback-dr': 'FlashBack.DR', cuenta: 'Mi cuenta', normas: 'Normas', privacidad: 'Privacidad', creditos: 'Créditos',
                  'quienes-somos': 'Quiénes somos', anunciate: 'Anúnciate', otras: 'Otras' };
    const num = (n) => Number(n).toLocaleString('es-ES');
    const barras = (filas, etiqueta, vacio = 'Todavía no hay datos.') => {
      if (!filas || !filas.length) return `<p class="vacio">${vacio}</p>`;
      const max = Math.max(...filas.map((f) => f.n)), total = filas.reduce((a, f) => a + f.n, 0);
      return `<ul class="stat-barras">${filas.map((f) => `<li><span class="stat-k">${esc(etiqueta(f))}</span><span class="stat-b"><i style="width:${Math.max(2, Math.round(100 * f.n / max))}%"></i></span><span class="stat-n">${num(f.n)} <small>${Math.round(100 * f.n / total)}%</small></span></li>`).join('')}</ul>`;
    };
    const caja = (titulo, cuerpo, nota) => `<div class="tarjeta"><h2>${titulo}</h2>${cuerpo}${nota ? `<p class="nota">${nota}</p>` : ''}</div>`;
    const ruta = (r) => (r === '/' ? 'Portada' : r);
    async function pintar(dias) {
      el.innerHTML = '<p class="cargando">Cargando…</p>';
      const { data: d, error } = await sb.rpc('estadisticas', { p_dias: dias });
      if (error) {
        el.innerHTML = `<p class="mensaje mensaje-error">${esc(/function .* does not exist|schema cache/i.test(error.message || '') ? 'Falta ejecutar supabase/estadisticas.sql en Supabase (ver supabase/CONFIGURAR.md).' : errorTexto(error))}</p>`;
        return;
      }
      const porDia = d.por_dia || [], maxDia = Math.max(1, ...porDia.map((x) => x.n));
      const tipos = [...new Set((d.seccion_origen || []).map((x) => x.t))];
      const secs = (d.secciones || []).map((s) => s.k);
      const celda = (s, t) => { const f = (d.seccion_origen || []).find((x) => x.s === s && x.t === t); return f ? num(f.n) : '·'; };
      el.innerHTML = `
        <div class="stat-barra-top"><label>Periodo <select id="stat-dias">${[7, 30, 90, 365].map((n) => `<option value="${n}"${n === d.dias ? ' selected' : ''}>Últimos ${n} días</option>`).join('')}</select></label>
          <p><strong>${num(d.total)}</strong> páginas vistas · <strong>${num(d.registrados)}</strong> cuentas registradas</p></div>
        <div class="stat-grid">
          ${caja('Visitas por día', porDia.length ? `<div class="stat-dias">${porDia.map((x) => `<span title="${esc(x.k)}: ${num(x.n)}" style="height:${Math.max(3, Math.round(100 * x.n / maxDia))}%"></span>`).join('')}</div>
            <ul class="stat-lista-dias">${porDia.slice(-14).reverse().map((x) => `<li><span>${esc(new Date(x.k + 'T12:00:00').toLocaleDateString('es-ES', { weekday: 'short', day: 'numeric', month: 'short' }))}</span><strong>${num(x.n)}</strong></li>`).join('')}</ul>` : '<p class="vacio">Todavía no hay visitas registradas. Se cuentan desde que se ejecutó el SQL; abre la portada en otra pestaña (sin «No rastrear») y recarga este panel.</p>',
            'Son páginas vistas, no personas: sin cookies no se puede saber si una misma persona vuelve.')}
          ${caja('Secciones más visitadas', barras(d.secciones, (f) => SEC[f.k] || f.k))}
          ${caja('Páginas más vistas', barras(d.paginas, (f) => ruta(f.k)))}
          ${caja('De dónde vienen', barras(d.origen_tipos, (f) => f.k), 'Directo = escriben la web, favoritos o apps que no indican origen.')}
          ${caja('Webs y redes de origen', barras(d.origenes, (f) => `${f.k} (${f.t})`))}
          ${caja('Qué páginas encuentran en buscadores', barras(d.entradas_buscador, (f) => ruta(f.k)), 'Google ya no facilita las palabras exactas que se buscan. Para verlas, usa Google Search Console (Rendimiento → Consultas).')}
          ${caja('Idioma del navegador', barras(d.idiomas, (f) => f.k), 'Aproximación: la web no guarda país ni IP.')}
          ${caja('Dispositivo', barras(d.dispositivos, (f) => f.k))}
          ${caja('Franja de edad (cuentas registradas)', barras(d.edades, (f) => (f.k === '-18' ? 'Menos de 18' : f.k === '55+' ? '55 o más' : f.k.replace('-', ' a '))), 'Solo de quien la ha indicado en Mi cuenta. No es la edad de todos los visitantes: la web no puede conocerla.')}
          ${caja('Tipo de perfil (cuentas registradas)', barras(d.registrados_tipo, (f) => TIPOS[f.k] || f.k))}
        </div>
        ${caja('Secciones según el origen de la visita', tipos.length ? `<div class="stat-tabla"><table><thead><tr><th>Sección</th>${tipos.map((t) => `<th>${esc(t)}</th>`).join('')}</tr></thead><tbody>${secs.map((s) => `<tr><th>${esc(SEC[s] || s)}</th>${tipos.map((t) => `<td>${celda(s, t)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : '<p class="vacio">Todavía no hay datos.</p>')}`;
      $('#stat-dias', el).addEventListener('change', (ev) => pintar(Number(ev.target.value)));
    }
    await pintar(30);
  }

  const arrancar = () => {
    const tareas = [['#foro', foro], ['#cuenta', cuenta], ['#baja', baja], ['#admin', admin], ['#estadisticas', estadisticas]];
    tareas.forEach(([sel, fn]) => { const n = $(sel); if (n) fn(n).catch((e) => { n.innerHTML = `<p class="mensaje mensaje-error">${esc(errorTexto(e))}</p>`; }); });
    const sec = $('.comentarios[data-noticia]');
    if (sec) comentarios(sec).catch(() => {});
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', arrancar); else arrancar();
}
