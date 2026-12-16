"""Invites, points, marathon, letters, friends' answers and the Premium fixes."""
import asyncio
import json
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from telegram import Update
from telegram.request import BaseRequest

import bot_utils
import friend_answers
import invites
import letters
import new_year_tree as nyt
from tests.bot_harness import FakeBot, fake_db, load_main
from tests.test_tree_handlers import FRIEND, OWNER, TEST_ID, make_context, make_update, run, run_tasks, seed

NEW = 555
DEC20 = datetime(2026, 12, 20, 12, 0, tzinfo=nyt.TASHKENT)


@pytest.fixture
def main(monkeypatch):
    module = load_main()
    seed(fake_db())
    monkeypatch.setattr(bot_utils, "SEND_DELAY", 0)
    monkeypatch.setattr(invites, "SEND_DELAY", 0)
    monkeypatch.setattr(letters, "SEND_DELAY", 0)
    monkeypatch.setattr(letters, "can_write", lambda now=None: True)
    monkeypatch.setattr(letters, "box_open", lambda now=None: False)
    monkeypatch.setattr(invites, "marathon_open", lambda day=None: True)
    return module


def texts(table):
    for lang in ("uz", "ru", "en"):
        yield lang, table[lang]


@pytest.mark.parametrize("module", [invites, letters, friend_answers])
def test_same_keys_and_placeholders_in_all_languages(module):
    import string
    fields = lambda s: {f for _, f, _, _ in string.Formatter().parse(s) if f}
    en = module.TEXTS["en"]
    for lang, table in texts(module.TEXTS):
        assert table.keys() == en.keys(), lang
        for key in en:
            assert fields(table[key]) == fields(en[key]), (lang, key)


# ---------------------------------------------------------------- invites

@pytest.mark.parametrize("payload", [f"ref_{OWNER}", f"s_{TEST_ID}", f"letter_{OWNER}", f"streak_{OWNER}"])
def test_every_link_type_records_the_inviter(main, payload):
    assert invites.capture_invite(fake_db(), NEW, payload)
    assert fake_db().tables["friend_invites"][0]["inviter_id"] == str(OWNER)


@pytest.mark.parametrize("user,payload", [
    (FRIEND, f"ref_{OWNER}"),   # already in the bot
    (NEW, f"ref_{NEW}"),        # self
    (NEW, "ref_999999"),        # unknown inviter
    (NEW, "ref_abc"), (NEW, "s_not-a-uuid"), (NEW, "ref_"), (NEW, "hello"),
])
def test_invites_that_must_not_be_recorded(main, user, payload):
    assert not invites.capture_invite(fake_db(), user, payload)
    assert not fake_db().tables.get("friend_invites")


def test_first_inviter_wins(main):
    invites.capture_invite(fake_db(), NEW, f"ref_{OWNER}")
    assert not invites.capture_invite(fake_db(), NEW, "ref_8")
    assert fake_db().tables["friend_invites"][0]["inviter_id"] == str(OWNER)


def test_invite_counts_once(main):
    db = fake_db()
    invites.capture_invite(db, NEW, f"ref_{OWNER}")
    assert invites.get_points(db, OWNER) == 0 and invites.invited_count(db, OWNER) == 0
    assert invites.qualify_invite(db, NEW, DEC20) == str(OWNER)
    assert invites.qualify_invite(db, NEW, DEC20) is None
    assert invites.get_points(db, OWNER) == 1 and invites.invited_count(db, OWNER) == 1


def test_retry_after_half_finished_award_does_not_pay_twice(main):
    db = fake_db()
    invites.capture_invite(db, NEW, f"ref_{OWNER}")
    invites.award(db, [{"user_id": str(OWNER), "reason": "invite", "ref": str(NEW), "amount": 1}])
    assert invites.qualify_invite(db, NEW, DEC20) == str(OWNER)
    assert invites.get_points(db, OWNER) == 1


def test_qualified_day_is_tashkent(main):
    db = fake_db()
    invites.capture_invite(db, NEW, f"ref_{OWNER}")
    invites.qualify_invite(db, NEW, datetime(2026, 12, 20, 19, 30, tzinfo=timezone.utc))
    assert db.tables["friend_invites"][0]["qualified_on"] == "2026-12-21"


def test_finishing_a_test_pays_the_inviter_and_saves_answers(main):
    db, bot = fake_db(), FakeBot()
    db.tables["friend_invites"] = [{"invitee_id": str(FRIEND), "inviter_id": "8", "source": "ref"}]
    ctx = make_context(bot, correct=9)
    run(main.calculate_test_score(make_update(), ctx, "en"))
    run_tasks(ctx)
    assert invites.get_points(db, 8) == 1
    assert any(m.chat_id == 8 and "Bekzod" in m.text for m in bot.messages)
    assert db.tables["test_taker_answers"][0]["answers"]["14"] == 1


def test_missing_tables_do_not_break_the_test(main, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("relation does not exist")
    monkeypatch.setattr(invites, "qualify_invite", boom)
    monkeypatch.setattr(friend_answers, "save_answers", boom)
    bot = FakeBot()
    run(main.calculate_test_score(make_update(), make_context(bot), "en"))
    assert bot.photos or bot.messages
    assert fake_db().tables["test_results"]


# ---------------------------------------------------------------- marathon

def _day(db, day, counts):
    """counts: {inviter: n}"""
    rows = db.tables.setdefault("friend_invites", [])
    for inviter, n in counts.items():
        for i in range(n):
            rows.append({"invitee_id": f"{day}-{inviter}-{i}", "inviter_id": str(inviter), "source": "ref",
                         "qualified_on": day, "qualified_at": f"{day}T10:00:{i:02d}+00:00"})


def test_prizes():
    assert [invites.prize_for(p) for p in (1, 2, 3, 4, 10, 11, 30, 31, 100, 101)] == \
        [50, 30, 20, 10, 10, 5, 5, 2, 2, 0]


def test_tie_goes_to_whoever_got_there_first(main):
    db = fake_db()
    _day(db, "2026-12-19", {"8": 2, "9": 2})
    for r in db.tables["friend_invites"]:
        if r["inviter_id"] == "8":
            r["qualified_at"] = "2026-12-19T15:00:00+00:00"
    assert [r["inviter_id"] for r in invites.ranking(db, date(2026, 12, 19))] == ["9", "8"]


def test_payout_once_with_message_only_for_yesterday(main):
    db, bot = fake_db(), FakeBot()
    _day(db, "2026-12-19", {"8": 3, "9": 1})
    _day(db, "2026-12-18", {"9": 1})          # missed while the bot was down
    _day(db, "2026-12-20", {"8": 5})          # today: not finished yet
    assert run(invites.pay_marathon(bot, db, DEC20)) == 3
    assert run(invites.pay_marathon(bot, db, DEC20)) == 0
    assert (invites.get_points(db, 8), invites.get_points(db, 9)) == (50, 80)
    assert sorted(m.chat_id for m in bot.messages) == [8, 9]


def test_marathon_screen(main):
    db = fake_db()
    _day(db, "2026-12-20", {"8": 2, "9": 1})
    db.tables["friends_users"][2]["first_name"] = "A<b>li"
    text = invites.marathon_text(db, 9, "en", DEC20)
    assert "🥇 A&lt;b&gt;li — 2" in text and "#2" in text and "12 h 0 min" in text
    assert "haven't invited" in invites.marathon_text(db, OWNER, "en", DEC20)


# ---------------------------------------------------------------- letters

def test_letter_dates(monkeypatch):
    before = datetime(2026, 12, 31, 23, 59, tzinfo=nyt.TASHKENT)
    after = datetime(2027, 1, 1, 0, 1, tzinfo=nyt.TASHKENT)
    assert letters.can_write(before) and not letters.box_open(before)
    assert letters.box_open(after) and not letters.can_write(after)


def test_hints_grow_and_never_show_the_letter():
    letter = {"body": "Aziz do'stim seni sog'indim", "created_at": "2026-12-16T10:00:00+00:00"}
    at = lambda d: letters.hint_line(letter, "Bekzod", "en", datetime(2026, 12, d, 18, tzinfo=nyt.TASHKENT))
    assert at(16) == "✉️ words: 4"
    assert "“B”" in at(17) and "Aziz" not in at(17)
    assert "Aziz" in at(19)
    for d in (16, 17, 19, 31):
        assert "Bekzod" not in at(d) and "sog'indim" not in at(d)
    one = {"body": "Sevaman", "created_at": letter["created_at"]}
    assert "Sevaman" not in letters.hint_line(one, "B", "en", datetime(2026, 12, 25, tzinfo=nyt.TASHKENT))


def test_second_letter_replaces_the_first(main):
    db = fake_db()
    assert letters.save_letter(db, OWNER, FRIEND, "one")
    assert not letters.save_letter(db, OWNER, FRIEND, "two")
    assert [x["body"] for x in letters.letters_for(db, OWNER)] == ["two"]


def test_letters_cannot_be_read_early(main):
    letters.save_letter(fake_db(), OWNER, FRIEND, "top secret text")
    update = make_update(OWNER, data="letter_read_0")
    run(letters.read_letter(update, SimpleNamespace(bot=FakeBot())))
    assert "secret" not in update.edited[0][0]


def test_open_box_shows_only_own_letters(main, monkeypatch):
    monkeypatch.setattr(letters, "box_open", lambda now=None: True)
    letters.save_letter(fake_db(), OWNER, FRIEND, "hi <3")
    mine, other = make_update(OWNER, data="letter_read_5"), make_update(8, data="letter_read_0")
    for u in (mine, other):
        run(letters.read_letter(u, SimpleNamespace(bot=FakeBot())))
    assert "Bekzod" in mine.edited[0][0] and "hi &lt;3" in mine.edited[0][0]
    assert "hi" not in other.edited[0][0]


def test_new_year_announcement_once_and_survives_blocked_users(main, monkeypatch):
    from telegram.error import Forbidden

    class BlockedBy8(FakeBot):
        async def send_message(self, chat_id, text, **kw):
            if chat_id == 8:
                raise Forbidden("bot was blocked by the user")
            await super().send_message(chat_id, text, **kw)

    db, bot = fake_db(), BlockedBy8()
    for to in (OWNER, 8, 9):
        letters.save_letter(db, to, FRIEND, "x")
    assert run(letters.announce_open_boxes(bot, db)) == 0
    monkeypatch.setattr(letters, "box_open", lambda now=None: True)
    assert run(letters.announce_open_boxes(bot, db)) == 2
    assert run(letters.announce_open_boxes(bot, db)) == 0


def test_failed_announcement_is_retried_next_time(main, monkeypatch):
    db = fake_db()
    letters.save_letter(db, OWNER, FRIEND, "x")
    monkeypatch.setattr(letters, "box_open", lambda now=None: True)
    class Down(FakeBot):
        async def send_message(self, *a, **k):
            raise RuntimeError("network")
    assert run(letters.announce_open_boxes(Down(), db)) == 0
    assert run(letters.announce_open_boxes(FakeBot(), db)) == 1


# ---------------------------------------------------------------- friends' answers

def test_owner_sees_answers_and_others_do_not(main):
    friend_answers.save_answers(fake_db(), TEST_ID, FRIEND, {q: (0 if q < 9 else 1) for q in range(15)})
    owner, stranger = (make_update(u, data=f"ans_view_{FRIEND}_0") for u in (OWNER, 8))
    for u in (owner, stranger):
        run(friend_answers.show_answers(u, SimpleNamespace(bot=FakeBot())))
    assert "9/15" in owner.edited[0][0] and owner.edited[0][0].count("✅") == 9
    assert "/15" not in stranger.edited[0][0]


def test_longest_answers_fit_one_message():
    from test_questions import get_questions
    for lang in ("uz", "ru", "en"):
        text = friend_answers.answers_text({str(q): 0 for q in range(15)}, {str(q): 1 for q in range(15)}, "N" * 32, lang)
        assert len(text) < 4096


def test_answers_list_pages(main):
    for i in range(12):
        friend_answers.save_answers(fake_db(), TEST_ID, 1000 + i, {0: 0})
    update = make_update(OWNER, data="ans_list_1")
    run(friend_answers.show_list(update, SimpleNamespace(bot=FakeBot())))
    datas = [b.callback_data for row in update.edited[1]["reply_markup"].inline_keyboard for b in row]
    assert sum(d.startswith("ans_view_") for d in datas) == 2 and "ans_list_0" in datas


# ---------------------------------------------------------------- Premium

def test_premium_expires(main):
    now = datetime.now(timezone.utc)
    for row, expected in [
        ({"is_premium": True, "premium_until": (now + timedelta(days=1)).isoformat()}, True),
        ({"is_premium": True, "premium_until": (now - timedelta(days=1)).isoformat()}, False),
        ({"is_premium": True, "premium_until": None}, True), ({"is_premium": False}, False)]:
        fake_db().tables["friends_users"][1].update({"premium_until": None, **row})
        assert bool(main.is_user_premium(FRIEND)) is expected


# ---------------------------------------------------------------- the whole bot: real Updates through main()

class Wire(BaseRequest):
    """Replaces the network: records every Bot API call."""
    read_timeout = 5

    def __init__(self):
        self.calls = []

    async def initialize(self):
        pass

    async def shutdown(self):
        pass

    async def do_request(self, url, method, request_data=None, **kw):
        name = url.rsplit("/", 1)[1]
        params = request_data.parameters if request_data else {}
        if name == "getMe":
            result = {"id": 1, "is_bot": True, "first_name": "Bot", "username": "friend_checking_bot"}
        else:
            self.calls.append((name, params))
            chat = {"id": params.get("chat_id", 1), "type": "private"}
            result = True if name in ("answerCallbackQuery", "sendChatAction") else \
                {"message_id": 1, "date": 0, "chat": chat, "text": "x"}
        return 200, json.dumps({"ok": True, "result": result}).encode()

    def said(self, chat_id):
        return [p.get("text", "") for n, p in self.calls
                if n in ("sendMessage", "editMessageText") and int(p["chat_id"]) == chat_id]


def run_bot(main, monkeypatch, steps):
    """steps: (user id, 'text' or 'cb:data'). Returns the Wire."""
    from telegram.ext import Application
    grabbed = {}
    monkeypatch.setattr(Application, "run_polling", lambda self, *a, **k: grabbed.update(app=self))
    real_sleep = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda s, *a: real_sleep(0))

    async def go():
        main.main()
        app, wire = grabbed["app"], Wire()
        app.bot._request = (wire, wire)
        await app.initialize()
        for n, (uid, what) in enumerate(steps, start=1):
            user = {"id": uid, "is_bot": False, "first_name": f"User{uid}"}
            msg = {"message_id": n, "date": 1_700_000_000, "chat": {"id": uid, "type": "private"}}
            if what.startswith("cb:"):
                raw = {"callback_query": {"id": str(n), "from": user, "chat_instance": "1", "data": what[3:],
                                          "message": {**msg, "text": "x"}}}
            else:
                m = {**msg, "from": user, "text": what}
                if what.startswith("/"):
                    m["entities"] = [{"type": "bot_command", "offset": 0, "length": len(what.split()[0])}]
                raw = {"message": m}
            await app.process_update(Update.de_json({"update_id": n, **raw}, app.bot))
        for _ in range(50):
            await real_sleep(0)
        return wire
    return asyncio.run(go())


def test_new_user_writes_a_letter_end_to_end(main, monkeypatch):
    wire = run_bot(main, monkeypatch, [
        (NEW, f"/start letter_{OWNER}"), (NEW, "cb:lang_en"), (NEW, f"cb:letter_write_{OWNER}"),
        (NEW, "Happy New Year <3"), (NEW, "cb:letter_send")])
    saved = fake_db().tables["new_year_letters"]
    assert [(x["recipient_id"], x["sender_id"], x["body"]) for x in saved] == [(str(OWNER), str(NEW), "Happy New Year <3")]
    assert fake_db().tables["friend_invites"][0]["inviter_id"] == str(OWNER)
    assert any("New Year letter" in t for t in wire.said(OWNER))
    assert not any("Happy New Year" in t for t in wire.said(OWNER))


def test_text_is_never_sent_without_confirmation(main, monkeypatch):
    run_bot(main, monkeypatch, [(FRIEND, f"cb:letter_write_{OWNER}"), (FRIEND, "private note"),
                                (FRIEND, "cb:letter_cancel"), (FRIEND, "cb:letter_send")])
    assert not fake_db().tables.get("new_year_letters")


def test_start_leaves_the_letter(main, monkeypatch):
    wire = run_bot(main, monkeypatch, [(FRIEND, f"cb:letter_write_{OWNER}"), (FRIEND, "/start"), (FRIEND, "hello")])
    assert not any("Send it?" in t for t in wire.said(FRIEND))


def test_invited_user_creates_a_test_end_to_end(main, monkeypatch):
    wire = run_bot(main, monkeypatch, [(NEW, f"/start ref_{OWNER}"), (NEW, "cb:lang_en"), (NEW, "cb:create_test"), (NEW, "cb:theme_friends")]
                   + [(NEW, "cb:test_answer_0")] * 15)
    assert invites.get_points(fake_db(), OWNER) == 1
    assert any("joined through your link" in t for t in wire.said(OWNER))


def test_invited_user_takes_a_test_end_to_end(main, monkeypatch):
    run_bot(main, monkeypatch, [(NEW, f"/start s_{TEST_ID}"), (NEW, "cb:lang_en")] + [(NEW, "cb:taking_answer_0")] * 15)
    assert invites.get_points(fake_db(), OWNER) == 1
    assert fake_db().tables["test_taker_answers"][0]["user_id"] == str(NEW)


def test_all_new_screens_open(main, monkeypatch):
    wire = run_bot(main, monkeypatch, [(OWNER, x) for x in (
        "/invite", "/marathon", "/letters", "cb:invite", "cb:marathon", "cb:letter_box", "cb:ans_list_0", "cb:my_tests",
        "cb:back_to_menu")])
    assert len(wire.said(OWNER)) == 9
    assert not any("Something went wrong" in t for t in wire.said(OWNER))


def test_yearly_premium_is_twelve_months(main, monkeypatch):
    pytest.importorskip("dateutil")
    wire = run_bot(main, monkeypatch, [(FRIEND, "cb:subscribe_1_year"), (OWNER, f"cb:approve_premium_{FRIEND}_12")])
    asked = [p for n, p in wire.calls if f"approve_premium_{FRIEND}_12" in str(p.get("reply_markup", ""))]
    assert asked
    until = nyt._parse_ts(fake_db().tables["friends_users"][1]["premium_until"])
    assert 364 <= (until - datetime.now(timezone.utc)).days <= 366
    assert any("1 year" in t for t in wire.said(FRIEND))


@pytest.mark.parametrize("season_end,taps", [
    ("2020-01-01", ["cb:recreate_test"]),
    ("2099-01-01", ["cb:recreate_test", "cb:nyt_recreate_yes"]),  # in season: confirm first
])
def test_recreate_replaces_the_old_test(main, monkeypatch, season_end, taps):
    monkeypatch.setenv("NEW_YEAR_END", season_end)
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 60,
                              "created_at": "2026-12-05T10:00:00+00:00"}])
    run_bot(main, monkeypatch, [(OWNER, t) for t in taps + ["cb:theme_friends"]] + [(OWNER, "cb:test_answer_0")] * 15)
    tests = fake_db().tables["tests"]
    assert len(tests) == 1 and tests[0]["id"] != TEST_ID
    assert len(tests[0]["answers"]) == 15
    assert not fake_db().tables["test_results"]


def _remake(main, monkeypatch, after):
    monkeypatch.setenv("NEW_YEAR_END", "2020-01-01")
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 60,
                              "created_at": "2026-12-05T10:00:00+00:00"}])
    run_bot(main, monkeypatch, [(OWNER, "cb:recreate_test"), (OWNER, "cb:theme_friends")] + [(OWNER, s) for s in after])
    return [t["id"] for t in fake_db().tables["tests"]], len(fake_db().tables["test_results"])


@pytest.mark.parametrize("leave", [[], ["/cancel"], ["/start"]])
def test_stopping_halfway_keeps_the_old_test(main, monkeypatch, leave):
    assert _remake(main, monkeypatch, ["cb:test_answer_0"] * 14 + leave) == ([TEST_ID], 1)


def test_failed_save_keeps_the_old_test(main, monkeypatch):
    from tests.fakes import _Query
    def boom(self, *a, **k):
        raise RuntimeError("db down")
    monkeypatch.setattr(_Query, "insert", boom)
    assert _remake(main, monkeypatch, ["cb:test_answer_0"] * 15) == ([TEST_ID], 1)


def test_new_test_after_an_abandoned_remake_deletes_nothing(main, monkeypatch):
    ids, results = _remake(main, monkeypatch, ["cb:test_answer_0"] * 3 + ["cb:create_test", "cb:theme_friends"]
                           + ["cb:test_answer_0"] * 15)
    assert len(ids) == 2 and TEST_ID in ids and results == 1


def test_recreate_in_season_keeps_the_test_until_confirmed(main, monkeypatch):
    monkeypatch.setenv("NEW_YEAR_END", "2099-01-01")
    seed(fake_db(), results=[{"test_id": TEST_ID, "user_id": str(FRIEND), "score": 60,
                              "created_at": "2026-12-05T10:00:00+00:00"}])
    run_bot(main, monkeypatch, [(OWNER, "cb:recreate_test"), (OWNER, "cb:my_tests")])
    assert [t["id"] for t in fake_db().tables["tests"]] == [TEST_ID]
