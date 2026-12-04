# New Year tree (season Dec 4 – Jan 7)

## What
During the New Year season every friendship test is shown as the owner's **New Year tree**: each friend who
took the test is an ornament at the level they reached (correct answers, 0–15; 15 = the star).

- A friend who finishes gets the tree picture (own ornament highlighted, "X is K levels above you")
  with 🔁 Climb again · 🎄 Create my tree · 📤 Share this tree.
- One retake per friend per tree per day (Asia/Tashkent). The tree shows each friend's best level.
- Reopening the test link in season shows the tree instead of "already taken".
- Owner: alert comes with the tree, only when the friend went up; "🎄 My tree" button in My tests.
- Friends who get passed receive "⚡ X just climbed past you" (max once per person per tree per day).
- Remaking a test in season asks for confirmation when the tree has ornaments.
- Test buttons get New Year names in season ("🎄 Archangizni yarating", "🎄 Mening archam", …;
  `tree_translations.NY_BUTTONS`); the tree picture button in My tests is "🖼 Archa rasmi".
- New Year share wording for the owner's own share links. Broadcast text in `new_year_broadcast.py` (manual only).

Outside the season the bot behaves exactly as before.

## Why
Seasonal, competitive and shareable version of the existing test, before New Year. Decisions:
`docs/superpowers/specs/2026-12-04-new-year-tree-design.md`, `docs/adr/0001-new-year-tree-images-not-mini-app.md`.

## Files
- `new_year_tree.py` — season, levels, storage, layout, Pillow renderer, handlers, notifications
- `tree_translations.py` — uz/ru/en texts
- `assets/new_year_tree/` — background, ornaments, Nunito font (SIL OFL, `fonts/OFL.txt`); rebuild with `tools/build_tree_assets.py`
- `migrations/2026-12-04_new_year_tree_climbs*.sql` — new table + rollback
- `main.py`, `start_handler.py` — integration points (all behind `is_season()`)
- `new_year_broadcast.py` — New Year broadcast text, reuses `friends_message.py` menu
- `tests/` — pytest suite (`pip install -r requirements-dev.txt`, then `python3 -m pytest tests -q`)

## Deploy
1. **Check the bot's Supabase key first.** The new table has row-level security on and no policies, so only a
   `service_role` / `sb_secret_…` key can use it. In the Supabase dashboard (Project Settings → API keys) confirm
   which key `ACTIVITY_SUPABASE_KEY` is — do not paste it anywhere. If it is the anon/publishable key, the tree
   silently falls back to text and the daily limit is not enforced: switch the bot to the secret key, or tell the
   developer to add a policy instead.
2. Run `migrations/2026-12-04_new_year_tree_climbs.sql` in the Supabase SQL editor (check `tests.id` is `uuid`).
   Then confirm the bot can write: after one in-season test run, `select count(*) from new_year_tree_climbs;` > 0.
3. `pip install -r requirements.txt` (adds `Pillow`, already used by certificates).
4. Optional: `NEW_YEAR_START=YYYY-MM-DD`, `NEW_YEAR_END=YYYY-MM-DD` to move the season (defaults 2026-12-04 / 2027-01-07; start moved from Dec 15 to Dec 4 so the launch broadcast can go out now).

## How to test
- Automated: `python3 -m pytest tests -q` (64 tests).
- Manual, on a **test bot** with `NEW_YEAR_START` = today: owner creates a test; friend A finishes (tree photo,
  owner gets tree alert); friend B scores higher than A (A gets "passed you"); A taps Climb again (works once,
  second time "come back tomorrow"); A reopens the test link (tree, not "already taken"); owner taps My tests →
  My tree; owner taps Recreate (confirmation with ornament count). Set `NEW_YEAR_END` to yesterday → old behaviour.

## Rollback
- Fast: set `NEW_YEAR_END` to a past date and restart — every tree path is skipped.
- Full: revert the branch, then run `migrations/2026-12-04_new_year_tree_climbs_rollback.sql` (drops only the new table).
