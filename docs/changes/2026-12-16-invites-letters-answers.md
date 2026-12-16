# Invites, marathon, letters, friends' answers (2026-12-16)

## What
- **Invite points** (`invites.py`, `/invite`): +1 point when a person who is new to the bot arrives through a `ref_`, `s_`
  (test), `letter_` or `streak_` link and then finishes or creates a test. The first inviter wins.
- **Daily marathon** (`/marathon`, season only): top 100 inviters per Tashkent day win 50/30/20/10/5/2 points. Paid at 00:05;
  missed days (up to 3) are paid after a restart. Nothing is paid twice.
- **Letters** (`letters.py`, `/letters`): friends write through `letter_<id>` links. Hints only until Jan 1: word count, then the
  first letter of the name (1 day), then the first word (3 days). At 00:05 on Jan 1 owners are told the box is open.
- **Friends' answers** (`friend_answers.py`): button in My tests. Only tests taken after this release; test takers are told.
- **Recreate test** now works, and deletes the old test only after the new one is saved (before, the old one was
  deleted at once and the answer buttons did nothing).
- **Premium**: yearly plan = 12 months; Premium ends at `premium_until`.

Points can't be spent yet (planned: gifts).

## Deploy
1. **Yearly buyers first.** Anyone approved on the 1-year plan has `premium_until` one month after approval, and will now lose
   Premium on that date. Find them in the admin approval messages (140,000 UZS) and correct `premium_until`.
2. Confirm `ACTIVITY_SUPABASE_KEY` is the service_role / secret key.
3. Check that `tests.id` is `uuid`, then run `migrations/2026-12-16_invites_letters_answers.sql`. Not yet run on any Postgres.
4. `pip install -r requirements.txt`, restart the bot.
5. Premium requests for the 1-year plan still waiting in the admin chat have an old button that gives 1 month: ask those users to
   choose the plan again.

Optional: `LETTERS_OPEN=YYYY-MM-DD` (default 2027-01-01). The season dates also control letters and the marathon.

## Rollback
Revert the code first, then run the `_rollback.sql` file. It permanently deletes invites, points, letters and saved answers.
