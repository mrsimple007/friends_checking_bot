# Changelog

## [Unreleased]
### Added
- `/stats` for admins: people and totals for letters, gifts, invites, themed tests and friends' answers.
- "Write a letter" button on friends' trees and in the letter box.
- `release_broadcast.py`: announcement of the December features with a promo picture per language.
- Themed tests (love, family, work), gifts bought with points, friends' trees.
  See `docs/changes/2026-12-16-gifts-themes-trees.md`.
- Invite points, daily marathon, New Year letter box and friends' answers.
  See `docs/changes/2026-12-16-invites-letters-answers.md`.
- New Year tree season (Dec 4 – Jan 7, started early from Dec 15): shared tree picture per test, daily retake, "passed you"
  notifications, My tree button, recreate confirmation, New Year share and broadcast texts,
  New Year button names, broadcast sent as a localized promo picture.
  See `docs/changes/2026-12-04-new-year-tree.md`.
- pytest suite (`tests/`, `requirements-dev.txt`).

### Fixed
- Four standard questions were missing their last option in one language.
- Text typed after leaving an unfinished letter no longer ends up in the letter preview.
- "Recreate test" saves the new test, and deletes the old one only after that.
- The 1-year Premium plan now gives 12 months (it gave 1).
- Premium ends at `premium_until`, and people whose Premium ended can buy it again.
- Invite links now record who invited the new user.
- `python-dateutil` added to `requirements.txt` (approving Premium needs it).
- Owner "new result" alert escapes the friend's name, so names containing `<` or `&` no longer break the message.
- `Pillow` added to `requirements.txt` (already used by certificates).
