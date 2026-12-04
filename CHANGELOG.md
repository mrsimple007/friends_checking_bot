# Changelog

## [Unreleased]
### Added
- New Year tree season (Dec 4 – Jan 7, started early from Dec 15): shared tree picture per test, daily retake, "passed you"
  notifications, My tree button, recreate confirmation, New Year share and broadcast texts,
  New Year button names, broadcast sent as a localized promo picture.
  See `docs/changes/2026-12-04-new-year-tree.md`.
- pytest suite (`tests/`, `requirements-dev.txt`).

### Fixed
- Owner "new result" alert escapes the friend's name, so names containing `<` or `&` no longer break the message.
- `Pillow` added to `requirements.txt` (already used by certificates).
