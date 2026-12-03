-- =====================================================================
-- TheFlashCycling · comunidad (foro de anuncios, comentarios y avisos)
-- Ejecutar una sola vez en Supabase → SQL Editor → New query → Run.
-- Se puede volver a ejecutar sin perder datos.
-- =====================================================================

-- ---------- Perfiles ----------
create table if not exists public.perfiles (
  id uuid primary key references auth.users on delete cascade,
  nombre text not null check (char_length(nombre) between 2 and 60),
  tipo text not null default 'aficionado'
    check (tipo in ('corredor','equipo','entrenador','auxiliar','organizador','marca','aficionado')),
  avisos_email boolean not null default false,
  avisos_consentimiento timestamptz,
  baja_token uuid not null default gen_random_uuid() unique,
  es_admin boolean not null default false,
  creado timestamptz not null default now()
);

-- Crea el perfil al registrarse, con los datos del formulario.
create or replace function public.crear_perfil() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  t text := coalesce(new.raw_user_meta_data->>'tipo', 'aficionado');
  a boolean := coalesce((new.raw_user_meta_data->>'avisos_email')::boolean, false);
begin
  if t not in ('corredor','equipo','entrenador','auxiliar','organizador','marca','aficionado') then t := 'aficionado'; end if;
  insert into public.perfiles (id, nombre, tipo, avisos_email, avisos_consentimiento)
  values (new.id,
          left(coalesce(nullif(trim(new.raw_user_meta_data->>'nombre'), ''), split_part(new.email, '@', 1)), 60),
          t, a, case when a then now() end)
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists al_registrarse on auth.users;
create trigger al_registrarse after insert on auth.users
  for each row execute function public.crear_perfil();

-- Guarda cuándo se dio el permiso para los avisos (prueba del consentimiento).
create or replace function public.registrar_consentimiento() returns trigger
language plpgsql as $$
begin
  if new.avisos_email and not coalesce(old.avisos_email, false) then new.avisos_consentimiento := now(); end if;
  if not new.avisos_email then new.avisos_consentimiento := null; end if;
  return new;
end $$;
drop trigger if exists consentimiento on public.perfiles;
create trigger consentimiento before update on public.perfiles
  for each row execute function public.registrar_consentimiento();

create or replace function public.es_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select es_admin from public.perfiles where id = auth.uid()), false)
$$;

alter table public.perfiles enable row level security;
drop policy if exists "perfiles visibles para registrados" on public.perfiles;
create policy "perfiles visibles para registrados" on public.perfiles for select to authenticated using (true);
drop policy if exists "cada uno edita su perfil" on public.perfiles;
create policy "cada uno edita su perfil" on public.perfiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid());
-- Los demás usuarios solo ven nombre y tipo; nadie puede cambiarse a admin.
revoke all on public.perfiles from anon, authenticated;
grant select (id, nombre, tipo, es_admin) on public.perfiles to authenticated;
grant update (nombre, tipo, avisos_email) on public.perfiles to authenticated;

-- Perfil completo del usuario que ha iniciado sesión.
create or replace function public.mi_perfil()
returns table (id uuid, nombre text, tipo text, avisos_email boolean, es_admin boolean)
language sql stable security definer set search_path = public as $$
  select id, nombre, tipo, avisos_email, es_admin from public.perfiles where id = auth.uid()
$$;

-- Baja de los avisos desde el enlace del correo, sin iniciar sesión.
create or replace function public.darse_de_baja(token uuid) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  update public.perfiles set avisos_email = false where baja_token = token;
  return found;
end $$;

-- Borrar la propia cuenta y todos sus datos (derecho de supresión).
create or replace function public.borrar_mi_cuenta() returns void
language plpgsql security definer set search_path = public, auth as $$
begin
  if auth.uid() is null then raise exception 'Sin sesión'; end if;
  delete from auth.users where id = auth.uid();
end $$;

-- ---------- Anuncios del foro ----------
create table if not exists public.anuncios (
  id bigint generated always as identity primary key,
  autor uuid not null default auth.uid() references public.perfiles(id) on delete cascade,
  categoria text not null check (categoria in
    ('corredor-busca-equipo','equipo-busca-corredores','auxiliares','entrenadores',
     'servicios','carreras-eventos','patrocinio','grupetas')),
  titulo text not null check (char_length(titulo) between 5 and 120),
  texto text not null check (char_length(texto) between 20 and 3000),
  zona text check (char_length(zona) <= 80),
  contacto text check (char_length(contacto) <= 200),
  oculto boolean not null default false,
  creado timestamptz not null default now(),
  caduca timestamptz not null default now() + interval '90 days'
);
create index if not exists anuncios_recientes on public.anuncios (creado desc);

alter table public.anuncios enable row level security;
drop policy if exists "ver anuncios" on public.anuncios;
create policy "ver anuncios" on public.anuncios for select to authenticated
  using ((not oculto and caduca > now()) or autor = auth.uid() or public.es_admin());
drop policy if exists "publicar anuncio" on public.anuncios;
create policy "publicar anuncio" on public.anuncios for insert to authenticated
  with check (autor = auth.uid() and not oculto);
drop policy if exists "editar anuncio" on public.anuncios;
create policy "editar anuncio" on public.anuncios for update to authenticated
  using (autor = auth.uid() or public.es_admin()) with check (autor = auth.uid() or public.es_admin());
drop policy if exists "borrar anuncio" on public.anuncios;
create policy "borrar anuncio" on public.anuncios for delete to authenticated
  using (autor = auth.uid() or public.es_admin());
revoke all on public.anuncios from anon, authenticated;
grant select, delete on public.anuncios to authenticated;
grant insert (categoria, titulo, texto, zona, contacto) on public.anuncios to authenticated;
grant update (categoria, titulo, texto, zona, contacto, oculto) on public.anuncios to authenticated;

-- Solo un admin puede ocultar o mostrar; como mucho 5 anuncios por persona y día.
create or replace function public.control_anuncios() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    if (select count(*) from public.anuncios where autor = new.autor and creado > now() - interval '1 day') >= 5 then
      raise exception 'Has llegado al máximo de 5 anuncios al día';
    end if;
  elsif new.oculto is distinct from old.oculto and not public.es_admin() then
    raise exception 'Solo la administración puede ocultar anuncios';
  end if;
  return new;
end $$;
drop trigger if exists control on public.anuncios;
create trigger control before insert or update on public.anuncios
  for each row execute function public.control_anuncios();

-- ---------- Comentarios en las noticias ----------
create table if not exists public.comentarios (
  id bigint generated always as identity primary key,
  noticia text not null check (noticia ~ '^[A-Za-z0-9_-]{1,120}$'),
  autor uuid not null default auth.uid() references public.perfiles(id) on delete cascade,
  texto text not null check (char_length(texto) between 2 and 1500),
  oculto boolean not null default false,
  creado timestamptz not null default now()
);
create index if not exists comentarios_noticia on public.comentarios (noticia, creado);

alter table public.comentarios enable row level security;
drop policy if exists "ver comentarios" on public.comentarios;
create policy "ver comentarios" on public.comentarios for select to authenticated
  using (not oculto or autor = auth.uid() or public.es_admin());
drop policy if exists "comentar" on public.comentarios;
create policy "comentar" on public.comentarios for insert to authenticated
  with check (autor = auth.uid() and not oculto);
drop policy if exists "moderar comentario" on public.comentarios;
create policy "moderar comentario" on public.comentarios for update to authenticated
  using (public.es_admin()) with check (public.es_admin());
drop policy if exists "borrar comentario" on public.comentarios;
create policy "borrar comentario" on public.comentarios for delete to authenticated
  using (autor = auth.uid() or public.es_admin());
revoke all on public.comentarios from anon, authenticated;
grant select, delete on public.comentarios to authenticated;
grant insert (noticia, texto) on public.comentarios to authenticated;
grant update (oculto) on public.comentarios to authenticated;

create or replace function public.control_comentarios() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if (select count(*) from public.comentarios where autor = new.autor and creado > now() - interval '1 hour') >= 20 then
    raise exception 'Demasiados comentarios seguidos; espera un poco';
  end if;
  return new;
end $$;
drop trigger if exists control on public.comentarios;
create trigger control before insert on public.comentarios
  for each row execute function public.control_comentarios();

-- ---------- Denuncias ----------
create table if not exists public.denuncias (
  id bigint generated always as identity primary key,
  denunciante uuid not null default auth.uid() references public.perfiles(id) on delete cascade,
  tipo text not null check (tipo in ('anuncio','comentario')),
  objetivo bigint not null,
  motivo text check (char_length(motivo) <= 500),
  resuelta boolean not null default false,
  creado timestamptz not null default now(),
  unique (denunciante, tipo, objetivo)
);
alter table public.denuncias enable row level security;
drop policy if exists "denunciar" on public.denuncias;
create policy "denunciar" on public.denuncias for insert to authenticated with check (denunciante = auth.uid());
drop policy if exists "admin ve denuncias" on public.denuncias;
create policy "admin ve denuncias" on public.denuncias for select to authenticated using (public.es_admin());
drop policy if exists "admin resuelve" on public.denuncias;
create policy "admin resuelve" on public.denuncias for update to authenticated using (public.es_admin()) with check (public.es_admin());
revoke all on public.denuncias from anon, authenticated;
grant insert (tipo, objetivo, motivo) on public.denuncias to authenticated;
grant select on public.denuncias to authenticated;
grant update (resuelta) on public.denuncias to authenticated;

-- ---------- Funciones expuestas ----------
revoke all on function public.mi_perfil() from public;
revoke all on function public.borrar_mi_cuenta() from public;
revoke all on function public.darse_de_baja(uuid) from public;
grant execute on function public.mi_perfil() to authenticated;
grant execute on function public.borrar_mi_cuenta() to authenticated;
grant execute on function public.darse_de_baja(uuid) to anon, authenticated;
grant execute on function public.es_admin() to authenticated;

-- ---------- Hacerse administrador ----------
-- Tras registraros en la web, ejecutad (cambiando el correo):
-- update public.perfiles set es_admin = true
--   where id = (select id from auth.users where email = 'vuestro@correo.com');
