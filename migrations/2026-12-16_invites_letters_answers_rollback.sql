-- WARNING: permanently deletes all invites, points, letters and saved friends' answers.
begin;
drop view if exists public.daily_invite_counts;
drop view if exists public.point_balances;
drop table if exists public.test_taker_answers;
drop table if exists public.new_year_letters;
drop table if exists public.point_events;
drop table if exists public.friend_invites;
commit;
