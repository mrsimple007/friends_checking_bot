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


# ---------------------------------------------------------------- Task 2: storage
from datetime import timezone

from tests.fakes import FakeSupabase
from new_year_tree import (
    Climber, get_tree_climbers, record_attempt, can_retake_today, claim_pass_notice,
)

TEST_ID = "11111111-1111-1111-1111-111111111111"


def _db(climbs=None, results=None):
    return FakeSupabase({
        "tests": [{"id": TEST_ID, "user_id": "100"}],
        "friends_users": [
            {"telegram_id": "100", "first_name": "Sevinch", "username": "sev"},
            {"telegram_id": "1", "first_name": "Ali", "username": None},
            {"telegram_id": "2", "first_name": "Jamshid 🔥", "username": "jam"},
            {"telegram_id": "3", "first_name": "", "username": None},
        ],
        "test_results": results or [],
        "new_year_tree_climbs": climbs or [],
    })


def test_get_tree_climbers_merges_legacy_and_climbs():
    db = _db(
        results=[
            {"test_id": TEST_ID, "user_id": "1", "score": 60, "created_at": "2026-12-01T10:00:00+00:00"},
            {"test_id": TEST_ID, "user_id": "2", "score": 40, "created_at": "2026-12-02T10:00:00+00:00"},
            {"test_id": TEST_ID, "user_id": "100", "score": 100, "created_at": "2026-12-02T10:00:00+00:00"},
        ],
        climbs=[{"test_id": TEST_ID, "user_id": "2", "best_level": 11,
                 "best_reached_at": "2026-12-16T10:00:00+00:00", "attempts": 2}],
    )
    got = {c.user_id: c for c in get_tree_climbers(db, TEST_ID)}
    assert set(got) == {"1", "2"}  # owner excluded
    assert got["1"].level == 9 and got["1"].name == "Ali"
    assert got["1"].reached_at == datetime(2026, 12, 1, 10, tzinfo=timezone.utc)
    assert got["2"].level == 11 and got["2"].name == "Jamshid"
    assert got["2"].reached_at == datetime(2026, 12, 16, 10, tzinfo=timezone.utc)


def test_get_tree_climbers_empty():
    assert get_tree_climbers(_db(), TEST_ID) == []


NOW = datetime(2026, 12, 20, 12, 0, tzinfo=TASHKENT)


def test_record_attempt_first_ever_returns_minus_one():
    db = _db()
    assert record_attempt(db, TEST_ID, "1", 7, is_retake=False, now=NOW) == (-1, 7)
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_level"] == 7 and row["attempts"] == 1 and row["last_retake_on"] is None


def test_record_attempt_legacy_row_counts_as_old_best():
    db = _db(results=[{"test_id": TEST_ID, "user_id": "1", "score": 60,
                       "created_at": "2026-12-01T10:00:00+00:00"}])
    assert record_attempt(db, TEST_ID, "1", 5, is_retake=True, now=NOW) == (9, 9)
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_reached_at"] == "2026-12-01T10:00:00+00:00"
    assert row["last_retake_on"] == "2026-12-20"


def test_record_attempt_keeps_best_and_reached_at():
    db = _db()
    record_attempt(db, TEST_ID, "1", 12, is_retake=False, now=NOW)
    first_reached = db.tables["new_year_tree_climbs"][0]["best_reached_at"]
    assert record_attempt(db, TEST_ID, "1", 8, is_retake=True, now=NOW) == (12, 12)
    assert db.tables["new_year_tree_climbs"][0]["best_reached_at"] == first_reached
    later = datetime(2026, 12, 21, 12, 0, tzinfo=TASHKENT)
    assert record_attempt(db, TEST_ID, "1", 13, is_retake=True, now=later) == (12, 13)
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_reached_at"] != first_reached and row["attempts"] == 3


def test_can_retake_once_per_day():
    db = _db()
    assert can_retake_today(db, TEST_ID, "1", now=NOW)
    record_attempt(db, TEST_ID, "1", 5, is_retake=False, now=NOW)
    assert can_retake_today(db, TEST_ID, "1", now=NOW)  # first attempt is not a retake
    record_attempt(db, TEST_ID, "1", 6, is_retake=True, now=NOW)
    assert not can_retake_today(db, TEST_ID, "1", now=NOW)


def test_can_retake_uses_tashkent_day():
    db = _db(climbs=[{"test_id": TEST_ID, "user_id": "1", "best_level": 5,
                      "best_reached_at": "2026-12-20T05:00:00+00:00", "attempts": 2,
                      "last_retake_on": "2026-12-20"}])
    # 19:30 UTC on Dec 20 == 00:30 Dec 21 in Tashkent -> new day
    assert can_retake_today(db, TEST_ID, "1", now=datetime(2026, 12, 20, 19, 30, tzinfo=timezone.utc))
    assert not can_retake_today(db, TEST_ID, "1", now=datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc))


def test_claim_pass_notice_once_per_day():
    db = _db()
    c = Climber(user_id="1", name="Ali", level=9, reached_at=datetime(2026, 12, 1, tzinfo=timezone.utc))
    assert claim_pass_notice(db, TEST_ID, c, now=NOW) is True
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_level"] == 9 and row["last_passed_notice_on"] == "2026-12-20"
    assert claim_pass_notice(db, TEST_ID, c, now=NOW) is False
    assert claim_pass_notice(db, TEST_ID, c, now=datetime(2026, 12, 21, 9, tzinfo=TASHKENT)) is True
