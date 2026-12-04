from datetime import datetime

import new_year_tree as nyt
from new_year_tree import (
    TASHKENT, is_season, level_from_correct, level_from_score, display_name,
)


def test_is_season_bounds(monkeypatch):
    monkeypatch.delenv("NEW_YEAR_START", raising=False)
    monkeypatch.delenv("NEW_YEAR_END", raising=False)
    assert is_season(datetime(2026, 12, 15, 0, 1, tzinfo=TASHKENT))
    assert is_season(datetime(2027, 1, 7, 23, 59, tzinfo=TASHKENT))
    assert not is_season(datetime(2026, 12, 14, 23, 59, tzinfo=TASHKENT))
    assert not is_season(datetime(2027, 1, 8, 0, 0, tzinfo=TASHKENT))


def test_is_season_env_override(monkeypatch):
    monkeypatch.setenv("NEW_YEAR_START", "2026-12-04")
    monkeypatch.setenv("NEW_YEAR_END", "2026-12-05")
    assert is_season(datetime(2026, 12, 4, 12, 0, tzinfo=TASHKENT))
    assert not is_season(datetime(2026, 12, 15, 12, 0, tzinfo=TASHKENT))


def test_is_season_uses_tashkent_time(monkeypatch):
    monkeypatch.delenv("NEW_YEAR_START", raising=False)
    monkeypatch.delenv("NEW_YEAR_END", raising=False)
    from datetime import timezone
    # 2026-12-14 19:30 UTC == 2026-12-15 00:30 Tashkent
    assert is_season(datetime(2026, 12, 14, 19, 30, tzinfo=timezone.utc))


def test_level_from_score():
    assert [level_from_score(s) for s in (0, 6, 46, 93, 100)] == [0, 1, 7, 14, 15]


def test_level_from_correct_clamps():
    assert level_from_correct(-1) == 0
    assert level_from_correct(20) == 15
    assert level_from_correct(9) == 9


def test_display_name_strips_emoji_and_truncates():
    assert display_name("🎄🎄", None) == "Friend"
    assert display_name("", "ali_k") == "@ali_k"
    assert display_name(None, None) == "Friend"
    assert display_name("Александрина-Мария", None) == "Александрина…"
    assert display_name("Ali 🔥", None) == "Ali"
    assert display_name("👨‍👩‍👧 Sevinch", None) == "Sevinch"
