# New Year Tree ("Archa") — Design

Date: 2026-12-04 · Status: approved by owner 2026-12-04 (incl. pass notifications added at approval)

## Intent

For the New Year season, turn the existing "who knows me best" friendship test into a shared,
competitive picture: the test owner's **New Year tree**. Every friend who takes the test becomes an
ornament hung at the height they reached; a perfect score sits on the star. Friends see where they
are relative to others ("Jamshid is 2 levels above you"), which drives retakes and sharing.

Inspired by the *mechanic* of @archa_ai (tree fills as friends answer). We do **not** copy its artwork,
layout or branding; the look is our own (see mockup).

## Goals

- Seasonal skin on the **existing** 15-question test. No new test, no new questions.
- One shared tree per test owner, visible to the owner **and** to every friend after they finish.
- Polished, professional image (1080×1350) sent as a Telegram photo.
- UZ / RU / EN.
- Ship before the season starts (target Dec 15, 2026).

## Non-goals

- Telegram Mini App / web UI (considered, rejected for timeline: needs hosting, auth endpoint, web server).
- New Year-specific questions or a separate "create tree" flow.
- Changes to the certificate feature, streaks, or the weekly leaderboard logic.
- Animation, sound.

## Anti-goals (failure even if it "works")

- Tree looks cheap/simple (owner explicitly rejected the first rough mockups).
- Image is unreadable when many friends have taken the test.
- A friend's retake *drops* them down the tree.
- Picture generation slows or breaks the result flow; on any tree error the user must still get today's text result.

## Decisions (owner)

| Decision | Choice |
|---|---|
| Delivery | B — images in chat (not a Mini App), professional style |
| Tree scope | Shared tree (all climbers on one picture) |
| Who sees it | Owner and every friend who finished |
| Feature shape | Seasonal look on the existing test |
| Name display | Variant A — ornaments with name tags on the tree |
| Retakes in season | B — one retake per day, best result counts |

Reference mockup (approved): `docs/superpowers/specs/assets/2026-12-04-new-year-tree-mockup.png`,
source SVG generator alongside it (`2026-12-04-new-year-tree-mockup.py`).

## Approaches considered (rendering)

1. **Pre-rendered background PNG + Pillow overlay** — chosen. Art (sky, moon, stars, tree tiers,
   garland lights, gifts, snow, star) rendered once to PNG and committed. At runtime Pillow draws only
   dynamic parts. No new Python deps; Pillow is already used by `certificate_generator.py`.
2. Render full SVG per request with `cairosvg` — rejected: native libcairo dependency on the host, no visual gain.
3. Headless browser screenshot — rejected: far too heavy for a polling bot.

## Behaviour

**Season window.** Active between `NEW_YEAR_START` and `NEW_YEAR_END` (defaults 2026-12-15 and
2027-01-07, Asia/Tashkent), configurable via env in `config.py`. Outside the window, everything behaves exactly as today.

**Level.** 15 questions → level = number of correct answers (0–15). New results: use `correct`
from `calculate_test_score` (`main.py:790`). Existing stored results only have `score` %:
`level = round(score * 15 / 100)`. Level 15 = on the star.

**Friend finishes the test (in season).** Replaces the text result at `main.py:847` with a photo:
- tree with up to 10 climbers, the viewer's ornament highlighted (glow + yellow tag "You · N" in their language);
- if the viewer is outside the top 10, they are still drawn (highlighted) and the 10th is dropped;
- bottom card: `LEVEL N / 15` and a nudge line — "<Name> is K levels above you!" (nearest climber above),
  or "You reached the star! ⭐" at 15, or "You're the highest climber!" if nobody is above;
- footer: "+M more climbers · @friend_checking_bot" (omit "+M" when M = 0);
- caption: existing score % and friendship level text (keep `get_friendship_level_message`);
- buttons: 🔁 Climb again (only if today's retake is still available; otherwise caption line
  "Next climb tomorrow 🌙"), 🎄 Create my tree (`create_test`), 📤 Share this tree (shares the
  **owner's** test link with New Year share text, so more friends climb this tree).

**Re-entry (in season).** A friend who opens the owner's test link again gets the tree (same picture
and buttons as above) instead of today's "already taken" text (`start_handler.py:174-203`). This
also covers friends who took the test before the season. The owner gets a "🎄 My tree" button in
My tests (`main.py:my_tests`) which sends their tree.

**Owner notification (in season).** The alert at `main.py:823` is sent as a photo of the owner's
tree with the existing notification text as caption. No "You" highlight; the newest climber's ornament
is highlighted instead. Bottom card: "<N> friends are climbing your tree". On a retake, the owner is
notified only if the climber's level went up.

**Retakes (decided: B).**
- First attempt as today. In season, each friend gets **one retake per calendar day
  (Asia/Tashkent) per tree**. Entry: "🔁 Climb again" button (callback `nyt_retake_<test_id>`), which
  starts the existing taking flow (`show_taking_test_question`) with `taking_test_id` set by test id
  (not by friend id, unlike `handle_quiz_retake`). The daily check is enforced again server-side
  when the retake starts and when it is scored (button can be stale).
- The tree uses the **best** level. `test_results` keeps today's behaviour (upsert of the latest
  attempt, `created_at` overwritten) so the weekly leaderboard and streak code are unchanged.
- Streak interaction is still logged on every attempt (as today).

**Storage.** New table `new_year_tree_climbs`:
`test_id uuid, user_id text, best_level smallint (0–15), best_reached_at timestamptz,
last_attempt_on date, attempts smallint, last_passed_notice_on date, PK (test_id, user_id)`, FK `test_id → tests(id) ON DELETE CASCADE`.
Written on every in-season completion: `best_level = max(old, new)`, `best_reached_at` updated only
when the level strictly increases, `last_attempt_on` = today (Tashkent). RLS enabled with no public
policies (bot uses its server key). Migration + rollback (`DROP TABLE`) in `migrations/`.
For climbers with a `test_results` row but no climbs row (pre-season), level is derived from
`score` and `best_reached_at` = `test_results.created_at`. Tree level = max of both sources.

**"Someone passed you" notifications (added by owner after review).** When a climber's best level
goes up, every other climber on the same tree they **passed** gets a message: passed means
`climber_old_level <= their_level < climber_new_level`. Example: "⚡ Ali just climbed past you on
Sevinch's tree! Ali: 12 · You: 9" with the current tree picture (viewer highlighted) and buttons
🔁 Climb again (if today's retake is available) / 🎄 Open tree. Rules:
- The owner is not in this list (they get their own alert above); the climber is never notified about themselves.
- At most **one such message per person per tree per Tashkent day** (`last_passed_notice_on`);
  for pre-season climbers with no climbs row, a row is created from their derived level to record it.
- Sent in the background after the climber's own result is delivered (`application.create_task`),
  so the climber never waits; spaced to stay under Telegram limits (~25 msg/s).
- Failures (`Forbidden` — user blocked the bot, `BadRequest`) are logged without user details and skipped.
- Language of each recipient from `get_user_language`. Only first names appear, as on the tree.

**Remaking a test in season.** `recreate_test` (`main.py:409`) deletes all results. In season, show a
confirmation first: "This takes down your tree and its N ornaments. Continue?" with Yes / Cancel.

**Title.** "<Owner first name>'s New Year tree" / "<Ism>ning Yangi yil archasi" / "Ёлка <Имя>",
subtitle "Who knows me best? Can you reach the top?" in each language. Texts go in `translations.py`.

**Names.** First name only (from `users.first_name`, fallback `@username`, fallback "Friend").
Emoji are stripped from names; Latin and Cyrillic must render. Truncate to 12 characters + "…".

**Layout rules.**
- Top 10 by level desc, ties broken by earliest `best_reached_at`.
- Level 15 climbers go on the star; the first is in the crown label, others counted as "+k on the star".
- Each level has a y-position (mockup: `level_y`). Ornaments alternate left/right; if two climbers share
  a level, place them side by side; if tags would overlap vertically (<44 px), nudge the lower one down.
- Name tag sits beside the ornament on its outer side, must stay inside the canvas (flip side if not).

**Share text and broadcast (in season).** Add New Year variants of `share_test_text` in `share.py`
("🎄 Climb my New Year tree! Who knows me best?"). Write a New Year broadcast text as a **new**
function/variant in `friends_message.py` without overwriting the owner's current uncommitted text.
The broadcast is **never sent** as part of this work; the owner runs it manually when they choose.

**Failure path.** Any exception while building/sending the tree is logged and falls back to the
current text message. Owner notification falls back to the current text alert.

## Technical shape

- `new_year_tree.py` (new): `is_season(now)`, `get_tree_climbers(test_id)`, `render_tree(owner_name, climbers, viewer_id|None, highlight_id|None, lang) -> BytesIO`.
- `assets/new_year_tree_bg.png` (new): 1080×1350 background rendered from the mockup generator
  (everything except header text, crown label, ornaments, tags, bottom card).
- `assets/fonts/Nunito-ExtraBold.ttf`, `Nunito-Bold.ttf` (new, SIL OFL; include licence file). Must cover Latin + Cyrillic.
- Ornament sprites (6 colours + highlighted) pre-rendered to PNG with alpha, pasted by Pillow — keeps glass look without drawing gradients in Pillow.
- `main.py`: branch in `calculate_test_score` for season (write climbs row, photo result, owner photo alert); "My tree" button in `my_tests`; recreate confirmation; `nyt_retake_` handler.
- `start_handler.py`: in-season re-entry shows the tree instead of "already taken".
- One DB read per render: `test_results` for the test joined with `users` names (two queries if no FK join).
- Target render time < 1 s on the current host.

## Constraints

- python-telegram-bot ≥ 20, polling, Supabase. No new runtime services.
- Telegram photo caption limit 1024 chars.
- Privacy: only first names and levels shown; friends of the same owner see each other (accepted by owner).

## Left to the builder

- Exact pixel positions, sizes and colours (match the mockup).
- Caching rendered images (optional; e.g. keyed by test_id + results hash).
- Test structure; follow repo conventions (`docs/changes/`, `CHANGELOG.md` per org rules).
