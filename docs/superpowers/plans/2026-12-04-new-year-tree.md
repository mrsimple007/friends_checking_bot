# New Year Tree Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** During the New Year season, show every friendship test as a shared tree picture: friends hang as ornaments at the level they reached. Friends can retake once per day, and people are told when someone passes them.

**Architecture:** One new module, `new_year_tree.py`, holds the pure logic (season, levels, layout, passed-set), the Supabase access for the new `new_year_tree_climbs` table, and a Pillow renderer that draws on a pre-rendered background PNG. Existing handlers in `main.py` and `start_handler.py` branch into it only when `is_season()` is true, and fall back to today's text on any tree error.

**Tech Stack:** Python 3.12, python-telegram-bot ≥ 20 (polling, job-queue), supabase-py, Pillow, pytest.

**Spec:** `docs/superpowers/specs/2026-12-04-new-year-tree-design.md` (mockup: `docs/superpowers/specs/assets/2026-12-04-new-year-tree-mockup.png`)

## Global Constraints

- Season: `NEW_YEAR_START=2026-12-15`, `NEW_YEAR_END=2027-01-07` (inclusive), timezone `Asia/Tashkent`, overridable by env. Outside the season, behaviour is exactly as today.
- Level = correct answers 0–15. Legacy results: `round(score * 15 / 100)`. Level 15 = star.
- Image 1080×1350 PNG. Top 10 climbers drawn. "+M more climbers · @friend_checking_bot".
- Names: first name only → `@username` → "Friend". Emoji stripped, max 12 chars + "…".
- One retake per friend per tree per Tashkent calendar day. The tree shows the best level. `test_results` behaviour is unchanged.
- Pass notifications: max 1 per recipient per tree per Tashkent day. The owner and the climber are excluded.
- UZ / RU / EN for every user-facing string.
- No new runtime services. New deps only: `Pillow` (already imported by `certificate_generator.py` but missing from `requirements.txt`), and `pytest` in `requirements-dev.txt`.
- Never log full user objects, names with IDs together, or phone numbers. Log `user_id`/`test_id` only.
- Any exception in tree code → log + today's text behaviour. Never break the result flow.
- The broadcast in `friends_message.py` is never executed by this work. The owner's uncommitted text in that file stays untouched.

## Review Focus

1. **Owner with zero climbers taps "My tree"**: renders the empty tree with the bottom card "Be the first to climb!", not an error. (Task 4 test `test_render_empty_tree`)
2. **Name that is only emoji or empty, or a long Cyrillic name**: becomes "Friend" or is shortened to 12 characters + "…", and renders with no tofu boxes. (Task 1 `test_display_name_*`, Task 4 `test_render_cyrillic_name`)
3. **Retake near midnight**: the day boundary is Tashkent time, not UTC, so a retake at 00:30 Tashkent (19:30 UTC the day before) counts as a new day. (Task 2 `test_can_retake_uses_tashkent_day`)
4. **Stale or forged `nyt_retake_<id>` callback** (a test the user never took, non-UUID data, a retake already used today): the user gets a polite refusal and the quiz does not start. (Task 7 `test_retake_rejects_*`)
5. **send_photo fails** (Telegram error or render exception): the friend still gets today's text result, and the owner still gets today's text alert. (Task 6 `test_result_falls_back_to_text`)

---

## File Structure

| File | Responsibility |
|---|---|
| `new_year_tree.py` (create) | season, levels, names, layout, passed-set (pure); climbs repo (Supabase); `render_tree` (Pillow); `send_tree` Telegram helpers |
| `migrations/2026-12-04_new_year_tree_climbs.sql` (+ `_rollback.sql`) (create) | table + RLS |
| `tools/build_tree_assets.py` (create) | offline: renders background + ornament sprites from the mockup SVG via headless Chrome |
| `assets/new_year_tree/bg.png`, `ornament_{0..5}.png`, `ornament_you.png`, `fonts/Nunito-*.ttf`, `fonts/OFL.txt` (create) | committed art |
| `tree_translations.py` (create) | all tree strings ×3 languages (keeps `translations.py` from growing further) |
| `main.py`, `start_handler.py`, `share.py`, `friends_message.py` (modify) | integration points |
| `tests/test_new_year_tree.py`, `tests/test_tree_handlers.py`, `tests/conftest.py` (create) | pytest; `conftest.py` stubs `config.supabase` / env so importing modules doesn't hit the network |

---

### Task 1: Pure core (season, levels, names)

**Files:** Create `new_year_tree.py`, `tests/conftest.py`, `tests/test_new_year_tree.py`, `requirements-dev.txt`. Modify `requirements.txt` (add `Pillow>=10`).

**Interfaces — Produces:**
- `TASHKENT = ZoneInfo("Asia/Tashkent")`
- `is_season(now: datetime | None = None) -> bool`
- `tashkent_today(now: datetime | None = None) -> date`
- `level_from_correct(correct: int) -> int` (clamped 0–15)
- `level_from_score(score: int) -> int`
- `display_name(first_name: str | None, username: str | None) -> str`

- [ ] **Step 1: Write failing tests**
```python
def test_is_season_bounds():
    assert is_season(datetime(2026,12,15,0,1,tzinfo=TASHKENT))
    assert is_season(datetime(2027,1,7,23,59,tzinfo=TASHKENT))
    assert not is_season(datetime(2026,12,14,23,59,tzinfo=TASHKENT))
    assert not is_season(datetime(2027,1,8,0,0,tzinfo=TASHKENT))
def test_is_season_env_override(monkeypatch): ...  # NEW_YEAR_START/END env respected
def test_level_from_score():
    assert [level_from_score(s) for s in (0,6,46,93,100)] == [0,1,7,14,15]
def test_level_from_correct_clamps():
    assert level_from_correct(-1) == 0 and level_from_correct(20) == 15
def test_display_name_strips_emoji_and_truncates():
    assert display_name("🎄🎄", None) == "Friend"
    assert display_name("", "ali_k") == "@ali_k"
    assert display_name("Александрина-Мария", None) == "Александрина…"
    assert display_name("Ali 🔥", None) == "Ali"
```
- [ ] **Step 2:** `pytest tests/test_new_year_tree.py -v` → FAIL (ImportError)
- [ ] **Step 3:** Implement. Read the env in `is_season` at call time, so tests can monkeypatch it. Strip emoji by dropping chars in Unicode categories `So`/`Sk`/`Cs`/`Mn` (variation selectors) plus ZWJ, then `strip()`.
- [ ] **Step 4:** Run → PASS
- [ ] **Step 5:** Commit `feat(tree): season, level and name helpers`

### Task 2: Climbs storage + migration

**Files:** Create `migrations/2026-12-04_new_year_tree_climbs.sql`, `migrations/2026-12-04_new_year_tree_climbs_rollback.sql`. Modify `new_year_tree.py`. Test `tests/test_new_year_tree.py`.

Migration (exact):
```sql
create table if not exists new_year_tree_climbs (
  test_id uuid not null references tests(id) on delete cascade,
  user_id text not null,
  best_level smallint not null check (best_level between 0 and 15),
  best_reached_at timestamptz not null default now(),
  last_attempt_on date,
  attempts smallint not null default 0,
  last_passed_notice_on date,
  primary key (test_id, user_id)
);
alter table new_year_tree_climbs enable row level security;
-- no policies: only the service key used by the bot can access
```
Rollback: `drop table if exists new_year_tree_climbs;`
(Check first that `tests.id` is `uuid` in Supabase. If it's `text`, match that type.)

**Interfaces — Produces:**
- `@dataclass Climber(user_id: str, name: str, level: int, reached_at: datetime)`
- `get_tree_climbers(client, test_id: str) -> list[Climber]`: merges `new_year_tree_climbs` with `test_results` (the max level wins; when only the legacy row exists, `reached_at = test_results.created_at`). Names come from `friends_users` (`telegram_id`, `first_name`, `username`) in one `in_()` query. Excludes the owner (`tests.user_id`).
- `can_retake_today(client, test_id: str, user_id: str, now=None) -> bool`: True if there's no row, or `last_attempt_on < tashkent_today(now)`.
- `record_attempt(client, test_id: str, user_id: str, level: int, now=None) -> tuple[int, int]`: returns `(old_best, new_best)`. Sets `last_attempt_on`, increments `attempts`, and updates `best_reached_at` only when the level strictly rises. `old_best` for a user with only a legacy row = the derived level; for a first-ever attempt `old_best = -1`.
- `claim_pass_notice(client, test_id: str, user_id: str, level: int, now=None) -> bool`: True if no notice was sent today (and records today). Creates the row from `level` if it's missing.

- [ ] **Step 1: Failing tests** using a small in-memory `FakeSupabase` (in `conftest.py`) that supports `table().select().eq().in_().execute()`, `upsert`, `update`:
  - `test_get_tree_climbers_merges_legacy_and_climbs` (legacy score 60 → 9; climbs best 11 → 11; the owner is excluded)
  - `test_record_attempt_keeps_best_and_reached_at` (12 then 8 → best 12, reached_at unchanged; 13 → updated)
  - `test_can_retake_uses_tashkent_day` (last_attempt_on = 2026-12-20; now = 2026-12-20T19:30Z (00:30 on Dec 21 in Tashkent) → True; now = 2026-12-20T18:00Z → False)
  - `test_claim_pass_notice_once_per_day`
- [ ] **Step 2:** Run → FAIL
- [ ] **Step 3:** Implement. Every Supabase call goes through the `client` parameter (main code passes `config.supabase`).
- [ ] **Step 4:** Run → PASS
- [ ] **Step 5:** Apply the migration in the Supabase SQL editor (**human step — the owner runs it**) and confirm the table exists.
- [ ] **Step 6:** Commit `feat(tree): climbs table and storage`

### Task 3: Art assets

**Files:** Create `tools/build_tree_assets.py` and `assets/new_year_tree/*`.

- [ ] **Step 1:** Build `tools/build_tree_assets.py` from `docs/superpowers/specs/assets/2026-12-04-new-year-tree-mockup.py`. It emits: (a) `bg.png`, which is `background()+tree()+star()` with **no** header text, crown label, ornaments, tags or bottom card; (b) 6 ornament sprites at 2× resolution (`ornament_0..5.png`, 120×150 with hook and cap, transparent background); (c) `ornament_you.png`, the gold ornament with glow, 180×200. It renders each SVG with headless Chrome using `--default-background-color=00000000` for transparency. Usage: `python tools/build_tree_assets.py --chrome "<path>" --out assets/new_year_tree`.
- [ ] **Step 2:** Download Nunito `Nunito-Bold.ttf` and `Nunito-ExtraBold.ttf` (static) from the google/fonts GitHub repo (`ofl/nunito`), plus `OFL.txt`, into `assets/new_year_tree/fonts/`. Verify Cyrillic coverage: `python -c "from PIL import ImageFont; f=ImageFont.truetype('assets/new_year_tree/fonts/Nunito-ExtraBold.ttf',40); print(f.getbbox('Ёлка Ш'))"` must print a non-zero box.
- [ ] **Step 3:** Run the build. Open `bg.png` and check it against the mockup: same sky, moon crescent, tree, lights and gifts, with no text.
- [ ] **Step 4:** Commit `feat(tree): background, ornaments and fonts (OFL)`

### Task 4: Layout + renderer

**Files:** Modify `new_year_tree.py`. Test `tests/test_new_year_tree.py`.

**Interfaces — Produces:**
- `@dataclass Placement(climber: Climber, x: int, y: int, side: int, tag_x: int, tag_y: int, highlighted: bool)`
- `layout_climbers(climbers: list[Climber], viewer_id: str | None, highlight_id: str | None) -> tuple[list[Placement], list[Climber], int]`: returns (placements for levels 0–14, climbers on the star, hidden count).
- `render_tree(owner_name: str, climbers: list[Climber], lang: str, viewer_id: str | None = None, highlight_id: str | None = None) -> io.BytesIO` (PNG)

Values from the mockup: `level_y(lv) = 1035 - (lv-1)*(1035-420)/13` for lv 1–14 (lv 0 → 1080, at the base). `half_w(y) = (y-330)/720*385`. Ornament x = `540 + side*half_w(y)*0.55`, with sides alternating starting at +1. Tag 42 px high, beside the ornament on its outer side. If it would leave 0–1080 (24 px margin), flip it to the inner side. Header: title 58 px ExtraBold white at y=105, subtitle 30 px gold `#ffd54f` at y=160. Crown label pill at y=198. Bottom card at y=1150, h=170, with a red `#d64545` level badge.

Algorithm `layout_climbers` (not determined by the tests alone):
```
sort by (-level, reached_at)
star = [c for c in sorted if c.level == 15]
rest = [c for c in sorted if c.level < 15]
shown = rest[:10 - min(len(star),1)]
if viewer/highlight in rest and not in shown: replace shown[-1] with them
hidden = len(rest) - len(shown) + max(len(star)-1, 0)
for each placement in level order: if |y - previous_on_same_side.y| < 44 → y = previous.y + 44
same level → second climber goes to the opposite side
```

- [ ] **Step 1: Failing tests**
  - `test_layout_top10_and_hidden_count` (14 climbers → 10 placed, hidden=4)
  - `test_layout_viewer_outside_top10_is_shown_and_highlighted`
  - `test_layout_ties_by_reached_at`
  - `test_layout_star_climbers` (3 on 15 → crown = earliest, hidden includes +2)
  - `test_layout_tags_inside_canvas_and_no_vertical_overlap` (property check over random 0–15 levels, seed fixed)
  - `test_render_returns_1080x1350_png`
  - `test_render_empty_tree` (the bottom card text equals `t(lang,'tree_empty')`; assert via the returned image size, and that no exception is raised)
  - `test_render_cyrillic_name` (renders "Ёлка"/"Шахзода" without exception)
- [ ] **Step 2:** Run → FAIL
- [ ] **Step 3:** Implement. Load the bg, sprites and fonts once at module import (`functools.lru_cache`). Bottom card text depends on the viewer: see Task 5 keys.
- [ ] **Step 4:** Run → PASS. Also write `scratch/sample_tree.png` with the mockup's data and compare it with the mockup by eye.
- [ ] **Step 5:** Commit `feat(tree): layout and Pillow renderer`

### Task 5: Texts

**Files:** Create `tree_translations.py`. Modify `share.py` (New Year share variants). Test `tests/test_new_year_tree.py`.

**Interfaces — Produces:** `t(lang: str, key: str, **kw) -> str`, falling back to `en`. Keys (all 3 languages):
`tree_title` ("{name}'s New Year tree" / "{name}ning Yangi yil archasi" / "Ёлка {name}"), `tree_subtitle` ("Who knows me best? Can you reach the top?"), `level_badge` ("LEVEL {n} / 15"), `nudge_above` ("{name} is {k} levels above you!"; use the singular form when k=1), `nudge_star` ("You reached the star! ⭐"), `nudge_top` ("You're the highest climber!"), `owner_card` ("{n} friends are climbing your tree"), `tree_empty` ("Be the first to climb!"), `more_climbers` ("+{m} more climbers"), `you` ("You"), `btn_climb_again` ("🔁 Climb again"), `btn_create_tree` ("🎄 Create my tree"), `btn_share_tree` ("📤 Share this tree"), `btn_open_tree` ("🎄 Open tree"), `btn_my_tree` ("🎄 My tree"), `next_climb_tomorrow` ("Next climb tomorrow 🌙"), `retake_used` ("You've already climbed today — come back tomorrow 🌙"), `retake_not_allowed` ("This tree isn't available."), `passed_you` ("⚡ {climber} just climbed past you on {owner}'s tree! {climber}: {a} · You: {b}"), `recreate_warning` ("This takes down your tree and its {n} ornaments. Continue?"), `btn_yes` / `btn_cancel`, `share_tree_text` ("🎄 Climb my New Year tree! Who knows me best?").

The implementer writes the UZ/RU translations, in natural, informal language. **The owner reviews the copy before release.**

- [ ] **Step 1:** Failing test `test_all_tree_keys_in_all_languages` (same key set for uz/ru/en; every `{placeholder}` matches across languages).
- [ ] **Step 2–4:** Run FAIL → implement → PASS.
- [ ] **Step 5:** Commit `feat(tree): texts in uz/ru/en`

### Task 6: Friend result + owner alert (in season)

**Files:** Modify `main.py:calculate_test_score` (~745–885). Add helpers to `new_year_tree.py`. Test `tests/test_tree_handlers.py`.

**Interfaces — Produces** (in `new_year_tree.py`):
- `async send_friend_tree(bot, chat_id: int, test_id: str, owner_id: str, viewer_id: str, lang: str, caption: str) -> None`: renders the tree and calls `send_photo` with buttons `[Climb again (only if can_retake_today) → nyt_retake_<test_id>] [Create my tree → create_test] [Share this tree → url t.me/share with owner link https://t.me/{bot_username}?start=s_{test_id}]`. If no retake is left today, appends `next_climb_tomorrow` to the caption.
- `async send_owner_tree(bot, owner_id: int, test_id: str, highlight_id: str, caption: str, lang: str) -> None`

Change in `calculate_test_score`, after the existing `upsert` and streak code:
```
if is_season():
    old, new = record_attempt(supabase, test_id, str(user_id), level_from_correct(correct))
    try: await send_friend_tree(...caption=result_text...)   # replaces the text send
    except Exception: log; send today's text message
    if new > old: owner alert   # old == -1 on first attempt via send_owner_tree (fallback: text alert)
    if new > old: schedule notify_passed (Task 8)
else: unchanged path
```
The owner alert stays where it is but moves inside this branch. Outside the season, the code paths are byte-for-byte as today.

- [ ] **Step 1: Failing tests** (fake bot with `send_photo`/`send_message` mocks, FakeSupabase, `is_season` monkeypatched):
  - `test_in_season_friend_gets_photo_with_buttons`
  - `test_out_of_season_unchanged_text`
  - `test_result_falls_back_to_text` (render raises → `send_message` called with the old text)
  - `test_owner_alert_only_on_level_up` (retake with a lower score → no owner message)
  - `test_no_climb_again_button_when_retake_used`
  - `test_caption_truncated_to_1024` (captions over Telegram's 1024-char limit are cut, keeping the score line)
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5:** Commit `feat(tree): tree result and owner alert in season`

### Task 7: Retake, re-entry, My tree, Share

**Files:** Modify `start_handler.py` (both "already taken" spots: ~174–203 and in `start_taking_test` ~620–700), `main.py` (`my_tests` ~890; register handlers ~1272). Add handlers to `new_year_tree.py`. Test `tests/test_tree_handlers.py`.

**Interfaces — Produces:**
- `async handle_tree_retake(update, context)` for pattern `^nyt_retake_`. It validates the UUID, requires `is_season()`, requires the caller to have a `test_results` or climbs row for that test (object-level check), and requires `can_retake_today`. On success it sets `context.user_data['taking_test_id']=test_id`, `['taking_test_answers']={}`, `['taking_test_question']=0`, `['is_retake']=True`, then calls `main.show_taking_test_question(update, context, lang)`. Otherwise it answers the query with `retake_used` / `retake_not_allowed` (`show_alert=True`).
- `async handle_my_tree(update, context)` for pattern `^nyt_my_tree$`. It loads the caller's **own** test (`tests.user_id == caller`) and sends the owner tree (highlight=None).
- Re-entry: in both "already taken" spots, `if is_season(): await send_friend_tree(...); return`, wrapped in try/except so a failure falls back to the old text.
- `my_tests`: add the `btn_my_tree` row only in season.

The daily limit is checked again in `calculate_test_score`: if `is_retake` and `not can_retake_today` → don't record anything, and send `retake_used`.

- [ ] **Step 1: Failing tests:** `test_retake_rejects_non_uuid`, `test_retake_rejects_user_without_result`, `test_retake_rejects_second_today`, `test_retake_starts_quiz`, `test_reentry_in_season_sends_tree`, `test_my_tree_only_own_test`, `test_scoring_rechecks_daily_limit`.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5:** Commit `feat(tree): daily retake, re-entry and My tree`

### Task 8: "Someone passed you" notifications

**Files:** Modify `new_year_tree.py`, `main.py` (call site from Task 6). Test `tests/test_new_year_tree.py`, `tests/test_tree_handlers.py`.

**Interfaces — Produces:**
- `passed_climbers(climbers: list[Climber], climber_id: str, old: int, new: int) -> list[Climber]`: returns those with `old <= c.level < new`, excluding `climber_id`. (The owner is already excluded by `get_tree_climbers`.)
- `async notify_passed(bot, test_id: str, owner_id: str, climber_id: str, old: int, new: int) -> int`: returns the number of messages sent. For each passed climber: `claim_pass_notice` → render the tree (viewer = recipient) → `send_photo` with caption `passed_you` in the recipient's language, plus buttons `[Climb again if available][Open tree → nyt_open_<test_id>]`. Waits `asyncio.sleep(0.04)` between sends. Catches `telegram.error.Forbidden`/`BadRequest` per recipient and logs `user_id` only.
- `async handle_open_tree(update, context)` for `^nyt_open_`: same object-level check as retake, then `send_friend_tree`.
- Call site: `context.application.create_task(notify_passed(...))` after the climber's own result is sent.

- [ ] **Step 1: Failing tests:** `test_passed_climbers_boundaries` (old=8,new=12: levels 8,9,11 passed; 7 and 12 not), `test_notify_passed_once_per_day`, `test_notify_passed_skips_blocked_user` (Forbidden on one recipient, others still sent), `test_notify_not_sent_to_climber`.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5:** Commit `feat(tree): notify friends who were passed`

### Task 9: Recreate guard, broadcast text, docs

**Files:** Modify `main.py:recreate_test` (~409), register `^nyt_recreate_yes$`. Modify `friends_message.py` (add a **new** function `generate_new_year_message(name, language)`, and leave `generate_message` untouched). Create `docs/changes/2026-12-04-new-year-tree.md`, `docs/adr/0001-new-year-tree-images-not-mini-app.md`, and `CHANGELOG.md` (create it if it's missing).

- [ ] **Step 1: Failing tests:** `test_recreate_in_season_asks_confirmation` (it doesn't delete; it sends `recreate_warning` with the count of climbers), `test_recreate_confirmed_deletes`, `test_recreate_out_of_season_unchanged`.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5:** Write the docs. The change note covers what, why, how to test (manual checklist: set `NEW_YEAR_START` to today and run through a friend's first attempt, a retake, a second retake on the same day, a pass notification, My tree, and recreate) and rollback (unset the season env or set `NEW_YEAR_END` in the past, then run the rollback SQL). The ADR records the Mini App vs images decision. Add a CHANGELOG entry.
- [ ] **Step 6:** Full suite `pytest -q` → all pass. Then commit `feat(tree): recreate guard, New Year broadcast text, docs`

### Task 10: Manual end-to-end check (human + agent)

- [ ] On a test bot token (**owner supplies it via `.env`; never pasted in chat**), set `NEW_YEAR_START` to today. Use two or three Telegram accounts to check: the tree after the first attempt, the "Jamshid is 2 levels above you" nudge, that the "Climb again" button disappears after one retake, the pass notification arriving once per day, and the owner alert with the photo.
- [ ] The owner reviews the UZ/RU copy and the final picture on a phone.
