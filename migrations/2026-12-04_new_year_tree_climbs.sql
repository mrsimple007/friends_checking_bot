-- New Year tree: best level per friend per test, daily retake + "passed you" notice bookkeeping.
-- Spec: docs/superpowers/specs/2026-12-04-new-year-tree-design.md
-- Rollback: migrations/2026-12-04_new_year_tree_climbs_rollback.sql
-- NOTE: test_id type must match tests.id. If tests.id is text (not uuid), change `uuid` below to `text`.

create table if not exists public.new_year_tree_climbs (
  test_id               uuid        not null references public.tests(id) on delete cascade,
  user_id               text        not null,
  best_level            smallint    not null check (best_level between 0 and 15),
  best_reached_at       timestamptz not null default now(),
  attempts              smallint    not null default 0,
  last_retake_on        date,
  last_passed_notice_on date,
  primary key (test_id, user_id)
);

-- Only the bot's server-side key may read/write; no public policies on purpose.
-- REQUIRES the bot to use the service_role / sb_secret_ key (bypasses RLS). With the anon key every
-- read returns [] and writes fail with 42501: the tree then silently falls back to text.
alter table public.new_year_tree_climbs enable row level security;
