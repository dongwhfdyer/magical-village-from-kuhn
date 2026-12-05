-- Run once in your Supabase project's SQL Editor to persist visitor flowers.
-- Each visitor gets one flower (upserted by their persistent visitor_id UUID).

create table if not exists public.village_flowers (
  visitor_id text primary key check (visitor_id ~* '^[0-9a-f-]{36}$'),
  name text not null default 'Traveler' check (char_length(name) <= 48),
  x double precision not null check (x between -150 and 150),
  y double precision not null check (y between -47 and 155),
  z double precision not null check (z between -150 and 150),
  kind smallint not null default 0 check (kind between 0 and 5),
  is_golden boolean not null default false,
  note text not null default '' check (char_length(note) <= 140),
  note_author text not null default '' check (char_length(note_author) <= 48),
  note_updated_at timestamptz,
  updated_at timestamptz not null default now()
);

alter table public.village_flowers enable row level security;

create policy "Anyone can view village flowers"
  on public.village_flowers for select
  to anon, authenticated
  using (true);

create policy "Anyone can plant a flower"
  on public.village_flowers for insert
  to anon, authenticated
  with check (true);

create policy "Anyone can move their flower"
  on public.village_flowers for update
  to anon, authenticated
  using (true)
  with check (true);
