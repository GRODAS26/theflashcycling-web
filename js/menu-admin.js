/* TheFlashCycling · añade «Estadísticas» y «Moderación» al menú, solo si quien entra es administrador.
   Lee la sesión que ya guarda Supabase al iniciar sesión; si no hay sesión no hace nada. */
(() => {
  const C = window.TFC_CONFIG || {};
  const nav = document.querySelector('nav.nav');
  if (!nav || !C.supabaseUrl || !C.supabaseKey) return;
  let token = '';
  try {
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (/^sb-.*-auth-token$/.test(k)) token = (JSON.parse(localStorage.getItem(k)) || {}).access_token || '';
    }
  } catch (e) { return; }
  if (!token) return;
  const raiz = (nav.querySelector('a') || {}).getAttribute ? nav.querySelector('a').getAttribute('href').replace(/[^/]*$/, '') : '';
  fetch(`${C.supabaseUrl}/rest/v1/rpc/mi_perfil`, { method: 'POST', headers: { apikey: C.supabaseKey, Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: '{}' })
    .then((r) => (r.ok ? r.json() : []))
    .then((d) => {
      if (!d || !d[0] || !d[0].es_admin) return;
      const anadir = (texto, ruta) => { const a = document.createElement('a'); a.href = `${raiz}${ruta}/index.html`; a.textContent = texto; nav.insertBefore(a, nav.querySelector('.nav-cuenta')); };
      anadir('Estadísticas', 'estadisticas');
      anadir('Moderación', 'admin');
    }).catch(() => {});
})();
