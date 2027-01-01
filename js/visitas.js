/* TheFlashCycling · contador de visitas propio. Sin cookies, sin almacenamiento en el navegador,
   sin IP ni identificadores: solo página, web de origen, idioma y tipo de pantalla.
   Respeta «No rastrear». Necesita js/config.js y supabase/estadisticas.sql. */
(() => {
  const C = window.TFC_CONFIG || {};
  if (!C.supabaseUrl || !C.supabaseKey) return;
  if (navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.webdriver) return;
  if (/bot|crawl|spider|headless|lighthouse|preview/i.test(navigator.userAgent)) return;
  if (/^(localhost|127\.0\.0\.1)$/.test(location.hostname)) return;
  let ref = '';
  try { const u = new URL(document.referrer); if (u.hostname !== location.hostname) ref = u.origin; } catch (e) { /* sin referente */ }
  const utm = new URLSearchParams(location.search).get('utm_source') || '';
  fetch(`${C.supabaseUrl}/rest/v1/rpc/registrar_visita`, {
    method: 'POST', keepalive: true,
    headers: { apikey: C.supabaseKey, 'Content-Type': 'application/json' },
    body: JSON.stringify({ p_ruta: location.pathname, p_referrer: ref, p_utm: utm, p_idioma: navigator.language || '', p_ancho: window.innerWidth || 0 }),
  }).catch(() => {});
})();
