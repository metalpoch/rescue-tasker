-- Tabla de leads de la landing «Rescatadores de Tareas».
--
-- SEGURIDAD (importante):
--   * RLS activada y SIN políticas para `anon` ni `authenticated`:
--     con RLS activa y ninguna política, esos roles no pueden leer ni escribir.
--   * Solo el backend FastAPI escribe, con la clave `service_role`, que salta RLS.
--     Esa clave vive solo en variables de entorno del servidor.
--   * Además se revocan los privilegios de tabla a anon/authenticated
--     (defensa en profundidad; Supabase suele concederlos por defecto).
--
-- Este fichero NO se ha aplicado a ningún proyecto. Ver README.md.

create table if not exists public.leads (
    id          uuid primary key default gen_random_uuid(),
    name        text        not null check (char_length(name) between 1 and 100),
    email       text        not null check (char_length(email) between 3 and 254),
    consent     boolean     not null check (consent is true),
    consent_at  timestamptz,
    source      text        check (source is null or char_length(source) <= 50),
    created_at  timestamptz not null default now()
);

-- Unicidad de email sin distinguir mayúsculas/minúsculas.
create unique index if not exists leads_email_lower_key
    on public.leads (lower(email));

alter table public.leads enable row level security;

revoke all on table public.leads from anon, authenticated;

comment on table public.leads is
    'Leads de la landing. Solo escribe el backend con service_role; sin políticas RLS para anon/authenticated.';
