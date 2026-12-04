"""Handler-level tests: real main.py / new_year_tree handlers, FakeSupabase, FakeBot."""
import asyncio
from datetime import datetime
from types import SimpleNamespace

import pytest

import new_year_tree as nyt
from tests.bot_harness import FakeBot, buttons, fake_db, load_main

TEST_ID = "22222222-2222-2222-2222-222222222222"
OWNER, FRIEND = 100, 7
TODAY = nyt.tashkent_today().isoformat()


@pytest.fixture
def main():
    return load_main()


def seed(db, climbs=(), results=()):
    db.tables.update({
        "tests": [{"id": TEST_ID, "user_id": str(OWNER), "answers": {str(q): 0 for q in range(15)}}],
        "friends_users": [
            {"telegram_id": str(OWNER), "first_name": "Sevinch", "username": "sev", "language": "en"},
            {"telegram_id": str(FRIEND), "first_name": "Bekzod", "username": "bek", "language": "en"},
            {"telegram_id": "8", "first_name": "Ali", "username": None, "language": "uz"},
            {"telegram_id": "9", "first_name": "Dilnoza", "username": None, "language": "ru"},
        ],
        "test_results": [dict(r) for r in results],
        "new_year_tree_climbs": [dict(c) for c in climbs],
    })


def make_update(user_id=FRIEND, first_name="Bekzod", data=None):
    async def answer(*a, **k):
        update.answered = (a, k)

    async def edit_message_text(*a, **k):
        update.edited = (a, k)

    update = SimpleNamespace(
        effective_user=SimpleNamespace(id=user_id, first_name=first_name, username=None, last_name=None),
        effective_chat=SimpleNamespace(id=user_id),
        callback_query=SimpleNamespace(data=data, answer=answer, edit_message_text=edit_message_text,
                                       from_user=SimpleNamespace(id=user_id)),
        message=None,
        answered=None, edited=None,
    )
    return update


def make_context(bot, correct=9, is_retake=False):
    tasks = []
    answers = {q: (0 if q < correct else 1) for q in range(15)}
    ctx = SimpleNamespace(
        bot=bot,
        user_data={"taking_test_id": TEST_ID, "taking_test_answers": answers,
                   "taking_test_question": 15, "is_retake": is_retake, "language": "en"},
        application=SimpleNamespace(create_task=lambda coro: tasks.append(coro)),
        args=[],
    )
    ctx.tasks = tasks
    return ctx


def run(coro):
    return asyncio.run(coro)


def btn_texts(markup):
    return [b.text for b in buttons(markup)]


# ---------------------------------------------------------------- Task 6

def test_in_season_friend_gets_photo_with_buttons(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    db = fake_db()
    seed(db)
    bot = FakeBot()
    run(main.calculate_test_score(make_update(), make_context(bot, correct=9), "en"))
    friend = [p for p in bot.photos if p.chat_id == FRIEND]
    assert len(friend) == 1
    assert friend[0].photo[:3] == b"\xff\xd8\xff"  # JPEG
    assert "60%" in friend[0].caption
    texts = btn_texts(friend[0].reply_markup)
    assert texts == ["🔁 Climb again", "🎄 Create my tree", "📤 Share this tree"]
    share = buttons(friend[0].reply_markup)[2]
    assert f"start%3Ds_{TEST_ID}" in share.url or f"start=s_{TEST_ID}" in share.url
    owner = [p for p in bot.photos if p.chat_id == OWNER]
    assert len(owner) == 1 and "Bekzod" in owner[0].caption
    assert db.tables["new_year_tree_climbs"][0]["best_level"] == 9


def test_out_of_season_unchanged_text(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: False)
    db = fake_db()
    seed(db)
    bot = FakeBot()
    run(main.calculate_test_score(make_update(), make_context(bot, correct=9), "en"))
    assert bot.photos == []
    assert any(m.chat_id == FRIEND and "60%" in m.text for m in bot.messages)
    assert any(m.chat_id == OWNER for m in bot.messages)
    assert db.tables["new_year_tree_climbs"] == []


def test_result_falls_back_to_text(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db())
    bot = FakeBot(fail_photo=True)
    run(main.calculate_test_score(make_update(), make_context(bot, correct=9), "en"))
    assert any(m.chat_id == FRIEND and "60%" in m.text for m in bot.messages)
    assert any(m.chat_id == OWNER for m in bot.messages)


def test_owner_alert_only_on_level_up(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), climbs=[{"test_id": TEST_ID, "user_id": str(FRIEND), "best_level": 12,
                             "best_reached_at": "2026-12-16T10:00:00+00:00", "attempts": 1,
                             "last_retake_on": None, "last_passed_notice_on": None}],
         results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 80,
                   "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()
    run(main.calculate_test_score(make_update(), make_context(bot, correct=5, is_retake=True), "en"))
    assert not [p for p in bot.photos if p.chat_id == OWNER]
    assert not [m for m in bot.messages if m.chat_id == OWNER]
    assert fake_db().tables["new_year_tree_climbs"][0]["best_level"] == 12


def test_no_climb_again_button_when_retake_used(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 40,
                              "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()
    run(main.calculate_test_score(make_update(), make_context(bot, correct=10, is_retake=True), "en"))
    friend = [p for p in bot.photos if p.chat_id == FRIEND][0]
    assert "🔁 Climb again" not in btn_texts(friend.reply_markup)
    assert "Next climb tomorrow" in friend.caption


def test_scoring_rechecks_daily_limit(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), climbs=[{"test_id": TEST_ID, "user_id": str(FRIEND), "best_level": 4,
                             "best_reached_at": "2026-12-16T10:00:00+00:00", "attempts": 2,
                             "last_retake_on": TODAY, "last_passed_notice_on": None}],
         results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 27,
                   "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()
    run(main.calculate_test_score(make_update(), make_context(bot, correct=14, is_retake=True), "en"))
    assert bot.photos == []
    assert any("come back tomorrow" in m.text for m in bot.messages)
    db = fake_db()
    assert db.tables["new_year_tree_climbs"][0]["best_level"] == 4
    assert db.tables["test_results"][0]["score"] == 27


def test_caption_truncated_to_1024():
    long = "📊 Score: 60%\n" + "x" * 3000
    out = nyt.fit_caption(long)
    assert len(out) <= 1024 and out.startswith("📊 Score: 60%") and out.endswith("…")
