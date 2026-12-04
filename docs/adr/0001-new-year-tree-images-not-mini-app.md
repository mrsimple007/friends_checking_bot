# ADR 0001 — New Year tree as chat images, not a Telegram Mini App

Date: 2026-12-04 · Status: accepted

## Context
The owner wanted an "archa" experience like @archa_ai, which is a Telegram Mini App (web UI inside Telegram).
The bot runs with `run_polling()`, has no web server, and the season starts Dec 15.

## Options
1. **Mini App** — richest UX (animation, sound). Needs HTTPS hosting, an endpoint that verifies Telegram
   `initData`, a web frontend and tree art. ~2–3 weeks; no slack before New Year.
2. **Images in chat** (chosen) — keep the existing 15-question flow; render a polished tree picture
   (pre-rendered background + Pillow overlay) and send it as a photo. ~1 week, no new services.
3. Per-request SVG rendering (cairosvg) or headless browser — rejected: native deps / too heavy for no visual gain.

## Decision
Option 2, professional art (approved mockup), names on ornaments, shared tree visible to owner and friends,
one retake per day, "passed you" notifications.

## Consequences
- No animation; the picture is static. Polling bot unchanged; Pillow is the only runtime dependency.
- New table `new_year_tree_climbs`; `test_results` and the weekly leaderboard are untouched.
- A Mini App can be built later on top of the same table and logic.
