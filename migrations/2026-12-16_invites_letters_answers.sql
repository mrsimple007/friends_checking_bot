-- Invite points, daily marathon, New Year letters, friends' answers.
-- Rollback: migrations/2026-12-16_invites_letters_answers_rollback.sql
-- REQUIRES the bot to use the service_role / sb_secret_ key (RLS on, no public policies on purpose).
-- NOTE: test_taker_answers.test_id must match the type of tests.id. If tests.id is text, change `uuid` to `text`.

begin;

-- Who brought a new user. The first inviter wins; the invite counts once qualified_at is set.
create table if not exists public.friend_invites (
  invitee_id   text        primary key,
  inviter_id   text        not null,
  source       text        not null,
  created_at   timestamptz not null default now(),
  qualified_at timestamptz,
  qualified_on date,                       -- Asia/Tashkent day, used by the marathon
  check (invitee_id <> inviter_id)
);
create index if not exists friend_invites_day_idx on public.friend_invites (qualified_on, inviter_id);
create index if not exists friend_invites_inviter_idx on public.friend_invites (inviter_id);

-- Points ledger. The primary key makes every award happen at most once.
create table if not exists public.point_events (
  user_id    text        not null,
  reason     text        not null,         -- 'invite' | 'marathon'
  ref        text        not null,         -- invitee id | day
  amount     integer     not null,
  created_at timestamptz not null default now(),
  primary key (user_id, reason, ref)
);

create or replace view public.point_balances as
  select user_id, sum(amount)::int as balance from public.point_events group by user_id;

create or replace view public.daily_invite_counts as
  select qualified_on as day, inviter_id, count(*)::int as invites, max(qualified_at) as last_at
  from public.friend_invites where qualified_on is not null
  group by qualified_on, inviter_id;

-- One letter per sender, recipient and season. Sending again before New Year replaces the text.
create table if not exists public.new_year_letters (
  recipient_id text        not null,
  sender_id    text        not null,
  season       smallint    not null,       -- year in which the letters open
  body         text        not null check (char_length(body) between 1 and 1000),
  created_at   timestamptz not null default now(),
  notified_at  timestamptz,                -- recipient was told that the box is open
  primary key (recipient_id, sender_id, season),
  check (recipient_id <> sender_id)
);
create index if not exists new_year_letters_pending_idx
  on public.new_year_letters (season, recipient_id) where notified_at is null;

-- A friend's latest answers, so the test owner can see them.
create table if not exists public.test_taker_answers (
  test_id    uuid        not null references public.tests(id) on delete cascade,
  user_id    text        not null,
  answers    jsonb       not null,
  updated_at timestamptz not null default now(),
  primary key (test_id, user_id)
);

alter table public.friend_invites     enable row level security;
alter table public.point_events       enable row level security;
alter table public.new_year_letters   enable row level security;
alter table public.test_taker_answers enable row level security;

-- Views bypass table RLS, so close them (and the tables) to the public keys.
revoke all on public.friend_invites, public.point_events, public.new_year_letters,
  public.test_taker_answers, public.point_balances, public.daily_invite_counts from anon, authenticated;
grant select, insert, update, delete on public.friend_invites, public.point_events,
  public.new_year_letters, public.test_taker_answers to service_role;
grant select on public.point_balances, public.daily_invite_counts to service_role;

commit;
