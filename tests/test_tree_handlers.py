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
        "tests": [{"id": TEST_ID, "user_id": str(OWNER), "created_at": "2026-12-01T10:00:00+00:00",
                   "answers": {str(q): 0 for q in range(15)}}],
        "friends_users": [
            {"telegram_id": str(OWNER), "first_name": "Sevinch", "username": "sev", "language": "en"},
            {"telegram_id": str(FRIEND), "first_name": "Bekzod", "username": "bek", "language": "en"},
            {"telegram_id": "8", "first_name": "Ali", "username": None, "language": "uz"},
            {"telegram_id": "9", "first_name": "Dilnoza", "username": None, "language": "ru"},
        ],
        "test_results": [dict(r) for r in results],
        "new_year_tree_climbs": [dict(c) for c in climbs],
    })


def make_update(user_id=FRIEND, first_name="Bekzod", data=None, bot=None):
    async def reply_text(text, reply_markup=None, **k):
        if bot is not None:
            bot.messages.append(SimpleNamespace(chat_id=user_id, text=text, reply_markup=reply_markup))

    async def answer(*a, **k):
        update.answered = (a, k)

    async def edit_message_text(*a, **k):
        update.edited = (a, k)

    update = SimpleNamespace(
        effective_user=SimpleNamespace(id=user_id, first_name=first_name, username=None, last_name=None),
        effective_chat=SimpleNamespace(id=user_id),
        callback_query=SimpleNamespace(data=data, answer=answer, edit_message_text=edit_message_text,
                                       from_user=SimpleNamespace(id=user_id)),
        message=SimpleNamespace(reply_text=reply_text),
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


def run_tasks(ctx):
    """Run what the handler scheduled with application.create_task, in order."""
    while ctx.tasks:
        run(ctx.tasks.pop(0))


def btn_texts(markup):
    return [b.text for b in buttons(markup)]


# ---------------------------------------------------------------- Task 6

def test_in_season_friend_gets_photo_with_buttons(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    db = fake_db()
    seed(db)
    bot = FakeBot()
    ctx = make_context(bot, correct=9)
    import letters
    monkeypatch.setattr(letters, "can_write", lambda now=None: True)
    run(main.calculate_test_score(make_update(), ctx, "en"))
    assert [p.chat_id for p in bot.photos] == [FRIEND]  # friend's result first, owner later
    run_tasks(ctx)
    friend = [p for p in bot.photos if p.chat_id == FRIEND]
    assert len(friend) == 1
    assert friend[0].photo[:3] == b"\xff\xd8\xff"  # JPEG
    assert "60%" in friend[0].caption
    texts = btn_texts(friend[0].reply_markup)
    assert texts == ["🔁 Climb again", "🎁 Send a gift", "✍️ Write a letter", "🎄 Create my tree", "📤 Share this tree"]
    share = buttons(friend[0].reply_markup)[4]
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
    ctx = make_context(bot, correct=9)
    run(main.calculate_test_score(make_update(), ctx, "en"))
    run_tasks(ctx)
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


# ---------------------------------------------------------------- Task 7

def _ctx(bot):
    return make_context(bot)


def test_retake_rejects_non_uuid(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db())
    bot = FakeBot()
    upd = make_update(data="nyt_retake_' OR 1=1 --")
    run(nyt.handle_tree_retake(upd, _ctx(bot)))
    assert upd.answered[1].get("show_alert") and "isn't available" in upd.answered[0][0]
    assert bot.messages == [] and bot.photos == []


def test_retake_rejects_user_without_result(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db())
    bot = FakeBot()
    upd = make_update(data=f"nyt_retake_{TEST_ID}")
    run(nyt.handle_tree_retake(upd, _ctx(bot)))
    assert "isn't available" in upd.answered[0][0]
    assert bot.messages == []


def test_retake_rejects_second_today(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), climbs=[{"test_id": TEST_ID, "user_id": str(FRIEND), "best_level": 4,
                             "best_reached_at": "2026-12-16T10:00:00+00:00", "attempts": 2,
                             "last_retake_on": TODAY, "last_passed_notice_on": None}])
    bot = FakeBot()
    upd = make_update(data=f"nyt_retake_{TEST_ID}")
    run(nyt.handle_tree_retake(upd, _ctx(bot)))
    assert "come back tomorrow" in upd.answered[0][0]
    assert bot.messages == []


def test_retake_starts_quiz(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 40,
                              "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()
    ctx = _ctx(bot)
    ctx.user_data.update({"taking_test_id": None, "taking_test_answers": {1: 1}, "taking_test_question": 9})
    upd = make_update(data=f"nyt_retake_{TEST_ID}")
    run(nyt.handle_tree_retake(upd, ctx))
    assert ctx.user_data["taking_test_id"] == TEST_ID
    assert ctx.user_data["taking_test_answers"] == {} and ctx.user_data["taking_test_question"] == 0
    assert len(bot.messages) + len(bot.photos) == 1  # first question sent as a new message
    assert upd.edited is None  # never edits the tree photo


def test_retake_out_of_season_rejected(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: False)
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 40,
                              "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()
    upd = make_update(data=f"nyt_retake_{TEST_ID}")
    run(nyt.handle_tree_retake(upd, _ctx(bot)))
    assert "isn't available" in upd.answered[0][0] and bot.messages == []


def test_reentry_in_season_sends_tree(main, monkeypatch):
    import start_handler
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 40,
                              "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()

    async def no_sleep(*a, **k):
        return None
    monkeypatch.setattr(start_handler.asyncio, "sleep", no_sleep)
    bot.send_chat_action = no_sleep
    run(start_handler.start_taking_test(make_update(bot=bot), _ctx(bot), TEST_ID))
    assert len(bot.photos) == 1 and bot.photos[0].chat_id == FRIEND
    assert not any("already taken" in m.text for m in bot.messages)


def test_reentry_out_of_season_unchanged(main, monkeypatch):
    import start_handler
    monkeypatch.setattr(nyt, "is_season", lambda now=None: False)
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 40,
                              "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()

    async def no_sleep(*a, **k):
        return None
    monkeypatch.setattr(start_handler.asyncio, "sleep", no_sleep)
    bot.send_chat_action = no_sleep
    run(start_handler.start_taking_test(make_update(bot=bot), _ctx(bot), TEST_ID))
    assert bot.photos == [] and any("already taken" in m.text for m in bot.messages)


def test_my_tree_only_own_test(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 40,
                              "created_at": "2026-12-16T10:00:00+00:00"}])
    bot = FakeBot()
    stranger = make_update(user_id=FRIEND, data="nyt_my_tree")  # FRIEND owns no test
    run(nyt.handle_my_tree(stranger, _ctx(bot)))
    assert bot.photos == []
    owner = make_update(user_id=OWNER, first_name="Sevinch", data="nyt_my_tree")
    run(nyt.handle_my_tree(owner, _ctx(bot)))
    assert len(bot.photos) == 1 and bot.photos[0].chat_id == OWNER


def test_my_tests_shows_my_tree_button_in_season(main, monkeypatch):
    seed(fake_db())
    for season, expected in ((True, True), (False, False)):
        monkeypatch.setattr(nyt, "is_season", lambda now=None, s=season: s)
        bot = FakeBot()
        upd = make_update(user_id=OWNER, data="my_tests")
        run(main.my_tests(upd, _ctx(bot)))
        markup = upd.edited[1]["reply_markup"]
        assert (any((b.callback_data or "").startswith("nyt_my_tree") for b in buttons(markup))) is expected


# ---------------------------------------------------------------- Task 8

def _climb(uid, level, notice=None):
    return {"test_id": TEST_ID, "user_id": str(uid), "best_level": level,
            "best_reached_at": "2026-12-16T10:00:00+00:00", "attempts": 1,
            "last_retake_on": None, "last_passed_notice_on": notice}


def test_notify_passed_once_per_day(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    monkeypatch.setattr(nyt, "PASS_NOTICE_DELAY", 0)
    seed(fake_db(), climbs=[_climb(8, 9), _climb(9, 10), _climb(FRIEND, 12)])
    bot = FakeBot()
    sent = run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), 8, 12))
    assert sent == 2 and sorted(p.chat_id for p in bot.photos) == [8, 9]
    ali = [p for p in bot.photos if p.chat_id == 8][0]
    assert "Bekzod" in ali.caption and "Sevinch" in ali.caption  # uz text for Ali
    assert any(b.callback_data == f"nyt_open_{TEST_ID}" for b in buttons(ali.reply_markup))
    again = run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), 8, 12))
    assert again == 0 and len(bot.photos) == 2


def test_notify_passed_skips_blocked_user(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    monkeypatch.setattr(nyt, "PASS_NOTICE_DELAY", 0)
    seed(fake_db(), climbs=[_climb(8, 9), _climb(9, 10), _climb(FRIEND, 12)])
    bot = FakeBot(forbidden_for=[8])
    sent = run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), 8, 12))
    assert sent == 1 and [p.chat_id for p in bot.photos] == [9]


def test_notify_not_sent_to_climber_or_owner(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    monkeypatch.setattr(nyt, "PASS_NOTICE_DELAY", 0)
    seed(fake_db(), climbs=[_climb(FRIEND, 12)],
         results=[{"test_id": TEST_ID, "user_id": str(OWNER), "score": 60, "created_at": "2026-12-01T10:00:00+00:00"}])
    bot = FakeBot()
    assert run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), 8, 12)) == 0
    assert bot.photos == []


def test_level_up_schedules_pass_notifications(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), climbs=[_climb(8, 3)])
    bot = FakeBot()
    ctx = make_context(bot, correct=9)
    run(main.calculate_test_score(make_update(), ctx, "en"))
    assert len(ctx.tasks) == 2  # owner alert + pass notifications
    for coro in ctx.tasks:
        coro.close()


# ---------------------------------------------------------------- Task 9

def _no_sleep(monkeypatch, main):
    async def no_sleep(*a, **k):
        return None
    monkeypatch.setattr(main.asyncio, "sleep", no_sleep)


def test_recreate_in_season_asks_confirmation(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    _no_sleep(monkeypatch, main)
    seed(fake_db(), climbs=[_climb(8, 9), _climb(9, 3)])
    upd = make_update(user_id=OWNER, data="recreate_test")
    run(main.recreate_test(upd, make_context(FakeBot())))
    assert fake_db().tables["tests"], "test must not be deleted before confirmation"
    text, kw = upd.edited[0][0], upd.edited[1]
    assert "2 ornaments" in text
    assert [b.callback_data for b in buttons(kw["reply_markup"])] == ["nyt_recreate_yes", "my_tests"]


def test_recreate_confirmed_starts_without_deleting(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    _no_sleep(monkeypatch, main)
    seed(fake_db(), climbs=[_climb(8, 9)],
         results=[{"test_id": TEST_ID, "user_id": "8", "score": 60, "created_at": "2026-12-01T10:00:00+00:00"}])
    upd = make_update(user_id=OWNER, data="nyt_recreate_yes")
    ctx = make_context(FakeBot())
    assert run(main.recreate_test_confirmed(upd, ctx)) == main.CHOOSING_THEME
    assert ctx.user_data["replacing_test_id"] == TEST_ID
    assert len(fake_db().tables["tests"]) == 1 and len(fake_db().tables["test_results"]) == 1


def test_recreate_out_of_season_needs_no_confirmation(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: False)
    _no_sleep(monkeypatch, main)
    seed(fake_db(), climbs=[_climb(8, 9)])
    upd = make_update(user_id=OWNER, data="recreate_test")
    assert run(main.recreate_test(upd, make_context(FakeBot()))) == main.CHOOSING_THEME


def test_recreate_in_season_without_climbers_needs_no_confirmation(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    _no_sleep(monkeypatch, main)
    seed(fake_db())
    upd = make_update(user_id=OWNER, data="recreate_test")
    assert run(main.recreate_test(upd, make_context(FakeBot()))) == main.CHOOSING_THEME


# ---------------------------------------------------------------- final review fixes

def _photo_update(bot, user_id=FRIEND, data="create_test"):
    """Callback from a button that sits on a photo: editing its text fails like Telegram does."""
    from telegram.error import BadRequest
    upd = make_update(user_id=user_id, data=data, bot=bot)

    async def edit_fails(*a, **k):
        raise BadRequest("There is no text in the message to edit")
    upd.callback_query.edit_message_text = edit_fails
    upd.callback_query.message = SimpleNamespace(photo=[object()], text=None, caption="tree",
                                                 chat_id=user_id, reply_text=upd.message.reply_text)
    return upd


def test_create_my_tree_button_works_on_photo(main, monkeypatch):
    _no_sleep(monkeypatch, main)
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db())
    bot = FakeBot()
    upd = _photo_update(bot)
    ctx = make_context(bot)
    state = run(main.create_test_start(upd, ctx))
    assert state == main.CHOOSING_THEME
    upd.callback_query.data = "theme_friends"
    assert run(main.theme_chosen(upd, ctx)) == main.CREATING_TEST
    assert ctx.user_data["current_question"] == 0
    assert len(bot.messages) >= 2  # intro + first question sent as new messages


def test_streak_quiz_retake_respects_daily_tree_limit(main, monkeypatch):
    import streak_actions
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    seed(fake_db(), climbs=[_climb(FRIEND, 4)])
    fake_db().tables["new_year_tree_climbs"][0]["last_retake_on"] = TODAY
    bot = FakeBot()
    ctx = make_context(bot)
    ctx.user_data["taking_test_id"] = None
    upd = make_update(data=f"streak_friend_quiz_{OWNER}", bot=bot)
    run(streak_actions.handle_quiz_retake(upd, ctx))
    assert ctx.user_data["taking_test_id"] is None  # quiz not started
    assert "come back tomorrow" in (upd.edited[0][0] if upd.edited else upd.answered[0][0])


def test_notify_passed_batches_queries(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    monkeypatch.setattr(nyt, "PASS_NOTICE_DELAY", 0)
    many = [{"telegram_id": str(1000 + i), "first_name": f"F{i}", "username": None, "language": "en"}
            for i in range(20)]
    seed(fake_db(), climbs=[_climb(1000 + i, 3) for i in range(20)] + [_climb(FRIEND, 12)])
    fake_db().tables["friends_users"] += many
    fake_db().calls.clear()
    bot = FakeBot()
    assert run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), 2, 12)) == 20
    assert len(fake_db().calls) <= 10 + 20  # a few batched reads + one write per recipient


def test_notify_passed_retries_once_on_retry_after(main, monkeypatch):
    from telegram.error import RetryAfter
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    monkeypatch.setattr(nyt, "PASS_NOTICE_DELAY", 0)
    slept = []

    async def fake_sleep(s):
        slept.append(s)
    monkeypatch.setattr(nyt.asyncio, "sleep", fake_sleep)
    seed(fake_db(), climbs=[_climb(8, 9), _climb(FRIEND, 12)])
    bot = FakeBot()
    calls = {"n": 0}
    real = bot.send_photo

    async def flaky(**kw):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RetryAfter(3)
        await real(**kw)
    bot.send_photo = flaky
    assert run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), 8, 12)) == 1
    assert 3 in slept


def test_notify_passed_failed_send_does_not_use_up_the_day(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    monkeypatch.setattr(nyt, "PASS_NOTICE_DELAY", 0)
    seed(fake_db(), climbs=[_climb(8, 9), _climb(FRIEND, 12)])
    assert run(nyt.notify_passed(FakeBot(fail_photo=True), fake_db(), TEST_ID, str(FRIEND), 8, 12)) == 0
    bot = FakeBot()
    assert run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), 8, 12)) == 1


def test_notify_passed_caps_fan_out(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    monkeypatch.setattr(nyt, "PASS_NOTICE_DELAY", 0)
    monkeypatch.setattr(nyt, "MAX_PASS_NOTICES", 5)
    seed(fake_db(), climbs=[_climb(1000 + i, i % 10) for i in range(30)] + [_climb(FRIEND, 12)])
    bot = FakeBot()
    assert run(nyt.notify_passed(bot, fake_db(), TEST_ID, str(FRIEND), -1, 12)) == 5


# ---------------------------------------------------------------- seasonal button names

def test_menu_buttons_get_new_year_names_in_season(main, monkeypatch):
    import start_handler
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    assert start_handler.get_text("uz", "create_test") == "🎄 Archangizni yarating"
    assert start_handler.get_text("ru", "my_tests") == "🎄 Моя ёлка"
    assert start_handler.get_text("en", "create_your_test") == "🎄 Create my tree"
    assert start_handler.get_text("uz", "share_test") == "📤 Archani ulashish"
    from translations import TRANSLATIONS
    assert start_handler.get_text("en", "settings") == TRANSLATIONS["en"]["settings"]


def test_menu_buttons_unchanged_out_of_season(main, monkeypatch):
    import start_handler
    monkeypatch.setattr(nyt, "is_season", lambda now=None: False)
    assert start_handler.get_text("uz", "create_test") == "✨ Do'stlik testi"
    assert start_handler.get_text("en", "my_tests") == "📊 My Tests"


def test_tree_picture_button_label_differs_from_menu():
    import tree_translations as tt
    for lang in ("uz", "ru", "en"):
        assert tt.t(lang, "btn_my_tree") != tt.NY_BUTTONS[lang]["my_tests"]
