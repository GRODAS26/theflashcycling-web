-- =====================================================================
-- TheFlashCycling · estadísticas de visitas (sin cookies, sin IP, sin identificadores)
-- Ejecutar una vez en Supabase → SQL Editor → New query → Run (se puede repetir).
-- Requiere haber ejecutado antes esquema.sql.
-- =====================================================================

-- ---------- Franja de edad voluntaria en el perfil ----------
alter table public.perfiles add column if not exists franja_edad text
  check (franja_edad in ('-18','18-24','25-34','35-44','45-54','55+'));
grant update (franja_edad) on public.perfiles to authenticated;

drop function if exists public.mi_perfil();
create or replace function public.mi_perfil()
returns table (id uuid, nombre text, tipo text, avisos_email boolean, es_admin boolean, franja_edad text)
language sql stable security definer set search_path = public as $$
  select id, nombre, tipo, avisos_email, es_admin, franja_edad from public.perfiles where id = auth.uid()
$$;
revoke all on function public.mi_perfil() from public;
grant execute on function public.mi_perfil() to authenticated;

-- ---------- Visitas ----------
create table if not exists public.visitas (
  id bigint generated always as identity primary key,
  creado timestamptz not null default now(),
  ruta text not null,
  seccion text not null,
  origen text not null,
  origen_tipo text not null,
  idioma text,
  dispositivo text
);
create index if not exists visitas_creado on public.visitas (creado);
alter table public.visitas enable row level security;
revoke all on public.visitas from anon, authenticated;

-- Las páginas llaman a esta función; nadie puede leer ni escribir la tabla directamente.
create or replace function public.registrar_visita(p_ruta text, p_referrer text default '', p_utm text default '',
                                                   p_idioma text default '', p_ancho int default 0)
returns void language plpgsql security definer set search_path = public as $$
declare
  ruta text := left(regexp_replace(coalesce(p_ruta, '/'), '(index\.html)?$', ''), 200);
  sec text;
  host text := regexp_replace(lower(coalesce(substring(p_referrer from '^https?://([^/:?#]+)'), '')), '^(www|m|l)\.', '');
  utm text := left(lower(regexp_replace(coalesce(p_utm, ''), '[^a-zA-Z0-9_.-]', '', 'g')), 40);
  og text; tp text;
begin
  if ruta !~ '^/' then ruta := '/' || ruta; end if;
  sec := coalesce(nullif(split_part(ruta, '/', 2), ''), 'inicio');
  if sec not in ('inicio','noticias','equipos','corredores','foro','calendario','flashback-dr','cuenta',
                 'normas','privacidad','creditos','quienes-somos','anunciate') then sec := 'otras'; end if;
  if utm <> '' then og := utm; tp := 'campaña';
  elsif host = '' then og := 'directo'; tp := 'directo';
  elsif host ~ '(^|\.)(google|bing|duckduckgo|ecosia|yahoo|qwant|yandex|brave|startpage)\.' then og := split_part(host, '.', array_length(string_to_array(host, '.'), 1) - 1); tp := 'buscador';
  elsif host ~ '(^|\.)(instagram|facebook|fb|twitter|x|t|tiktok|youtube|youtu|linkedin|reddit|whatsapp|wa|telegram|threads|pinterest|strava)\.' then og := split_part(host, '.', array_length(string_to_array(host, '.'), 1) - 1); tp := 'red social';
  else og := left(host, 80); tp := 'otra web'; end if;
  insert into public.visitas (ruta, seccion, origen, origen_tipo, idioma, dispositivo)
  values (ruta, sec, og, tp, nullif(left(regexp_replace(coalesce(p_idioma, ''), '[^a-zA-Z-]', '', 'g'), 8), ''),
          case when p_ancho <= 0 then null when p_ancho < 768 then 'móvil' when p_ancho < 1100 then 'tableta' else 'ordenador' end);
end $$;
revoke all on function public.registrar_visita(text, text, text, text, int) from public;
grant execute on function public.registrar_visita(text, text, text, text, int) to anon, authenticated;

-- ---------- Panel (solo administración) ----------
create or replace function public.estadisticas(p_dias int default 30) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare d int := least(greatest(coalesce(p_dias, 30), 1), 365); desde timestamptz; r jsonb;
begin
  if not public.es_admin() then raise exception 'Solo la administración'; end if;
  desde := now() - make_interval(days => d);
  select jsonb_build_object(
    'dias', d,
    'total', (select count(*) from visitas where creado >= desde),
    'por_dia', coalesce((select jsonb_agg(jsonb_build_object('k', dia, 'n', n) order by dia) from (
        select (creado at time zone 'Europe/Madrid')::date dia, count(*) n from visitas where creado >= desde group by 1) x), '[]'),
    'secciones', coalesce((select jsonb_agg(jsonb_build_object('k', seccion, 'n', n) order by n desc) from (
        select seccion, count(*) n from visitas where creado >= desde group by 1) x), '[]'),
    'paginas', coalesce((select jsonb_agg(jsonb_build_object('k', ruta, 'n', n) order by n desc) from (
        select ruta, count(*) n from visitas where creado >= desde group by 1 order by 2 desc limit 20) x), '[]'),
    'origen_tipos', coalesce((select jsonb_agg(jsonb_build_object('k', origen_tipo, 'n', n) order by n desc) from (
        select origen_tipo, count(*) n from visitas where creado >= desde group by 1) x), '[]'),
    'origenes', coalesce((select jsonb_agg(jsonb_build_object('k', origen, 't', origen_tipo, 'n', n) order by n desc) from (
        select origen, origen_tipo, count(*) n from visitas where creado >= desde group by 1, 2 order by 3 desc limit 15) x), '[]'),
    'seccion_origen', coalesce((select jsonb_agg(jsonb_build_object('s', seccion, 't', origen_tipo, 'n', n)) from (
        select seccion, origen_tipo, count(*) n from visitas where creado >= desde group by 1, 2) x), '[]'),
    'entradas_buscador', coalesce((select jsonb_agg(jsonb_build_object('k', ruta, 'n', n) order by n desc) from (
        select ruta, count(*) n from visitas where creado >= desde and origen_tipo = 'buscador' group by 1 order by 2 desc limit 15) x), '[]'),
    'idiomas', coalesce((select jsonb_agg(jsonb_build_object('k', idioma, 'n', n) order by n desc) from (
        select idioma, count(*) n from visitas where creado >= desde and idioma is not null group by 1 order by 2 desc limit 8) x), '[]'),
    'dispositivos', coalesce((select jsonb_agg(jsonb_build_object('k', dispositivo, 'n', n) order by n desc) from (
        select dispositivo, count(*) n from visitas where creado >= desde and dispositivo is not null group by 1) x), '[]'),
    'edades', coalesce((select jsonb_agg(jsonb_build_object('k', franja_edad, 'n', n) order by franja_edad) from (
        select franja_edad, count(*) n from perfiles where franja_edad is not null group by 1) x), '[]'),
    'registrados', (select count(*) from perfiles),
    'registrados_tipo', coalesce((select jsonb_agg(jsonb_build_object('k', tipo, 'n', n) order by n desc) from (
        select tipo, count(*) n from perfiles group by 1) x), '[]')
  ) into r;
  return r;
end $$;
revoke all on function public.estadisticas(int) from public;
grant execute on function public.estadisticas(int) to authenticated;

-- Limpieza: conserva 2 años de visitas (ejecutar de vez en cuando o programar con pg_cron).
-- delete from public.visitas where creado < now() - interval '2 years';
