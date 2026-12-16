-- Second release: themed tests and gifts bought with points.
-- Run AFTER migrations/2026-12-16_invites_letters_answers.sql (gifts use point_events).
-- Rollback: migrations/2026-12-16_gifts_themes_rollback.sql

begin;

alter table public.tests add column if not exists theme text not null default 'friends';

create table if not exists public.new_year_gifts (
  id           uuid        primary key,    -- made by the bot, so a repeated tap can't buy twice
  sender_id    text        not null,
  recipient_id text        not null,
  gift         text        not null,       -- key in gifts.py CATALOG
  price        integer     not null check (price > 0),
  note         text        check (char_length(note) <= 200),
  season       integer     not null,
  created_at   timestamptz not null default now(),
  check (sender_id <> recipient_id)
);
create index if not exists new_year_gifts_recipient_idx
  on public.new_year_gifts (recipient_id, season, created_at desc);

create or replace view public.gift_counts as
  select recipient_id, season, gift, count(*)::int as n
  from public.new_year_gifts group by recipient_id, season, gift;

-- Checks the balance, takes the points and saves the gift in one transaction.
-- The lock makes two purchases by the same person wait for each other, so points can't be spent twice.
create or replace function public.send_gift(
  p_id uuid, p_sender text, p_recipient text, p_gift text, p_price integer, p_note text, p_season integer
) returns table (result text, points_left integer)
language plpgsql set search_path = public as $$
declare
  v_balance integer;
begin
  if p_price is null or p_price <= 0 or p_sender = p_recipient then
    raise exception 'invalid gift';
  end if;
  perform pg_advisory_xact_lock(hashtext('points:' || p_sender));

  select coalesce(sum(e.amount), 0)::integer into v_balance
  from public.point_events e where e.user_id = p_sender;

  if exists (select 1 from public.new_year_gifts g where g.id = p_id) then
    return query select 'duplicate'::text, v_balance;
    return;
  end if;
  if v_balance < p_price then
    return query select 'poor'::text, v_balance;
    return;
  end if;

  insert into public.new_year_gifts (id, sender_id, recipient_id, gift, price, note, season)
  values (p_id, p_sender, p_recipient, p_gift, p_price, p_note, p_season);
  insert into public.point_events (user_id, reason, ref, amount)
  values (p_sender, 'gift', p_id::text, -p_price);
  return query select 'ok'::text, v_balance - p_price;
end;
$$;

alter table public.new_year_gifts enable row level security;
revoke all on public.new_year_gifts, public.gift_counts from anon, authenticated;
grant select, insert, update, delete on public.new_year_gifts to service_role;
grant select on public.gift_counts to service_role;
revoke all on function public.send_gift(uuid, text, text, text, integer, text, integer) from public, anon, authenticated;
grant execute on function public.send_gift(uuid, text, text, text, integer, text, integer) to service_role;

commit;

notify pgrst, 'reload schema';
