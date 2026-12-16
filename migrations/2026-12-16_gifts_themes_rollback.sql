-- WARNING: permanently deletes all gifts and test themes. Points spent on gifts are given back.
-- Themed tests would then show the standard questions, so delete them first if there are any.
begin;
drop function if exists public.send_gift(uuid, text, text, text, integer, text, integer);
drop view if exists public.gift_counts;
drop table if exists public.new_year_gifts;
delete from public.point_events where reason = 'gift';
alter table public.tests drop column if exists theme;
commit;
