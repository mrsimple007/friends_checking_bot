"""Themed tests, gifts and friends' trees."""
import string
import uuid

import pytest

import friend_trees
import gifts
import invites
import new_year_tree as nyt
import themes
from tests.bot_harness import FakeBot, fake_db
from tests.test_first_release import main, run_bot  # noqa: F401  (fixture)
from tests.test_tree_handlers import FRIEND, OWNER, TEST_ID, make_update, run, seed

LOVE_ID = "33333333-3333-3333-3333-333333333333"


@pytest.fixture(autouse=True)
def in_season(monkeypatch):
    monkeypatch.setenv("NEW_YEAR_START", "2020-01-01")
    monkeypatch.setenv("NEW_YEAR_END", "2099-01-01")


def give_points(user, n):
    invites.award(fake_db(), [{"user_id": str(user), "reason": "marathon", "ref": "t", "amount": n}])


def climbed(user=FRIEND, test=TEST_ID):
    fake_db().tables["test_results"].append(
        {"test_id": test, "user_id": str(user), "score": 60, "created_at": "2026-12-05T10:00:00+00:00"})


def add_love_test(owner=OWNER, answers=None):
    fake_db().tables["tests"].append({"id": LOVE_ID, "user_id": str(owner), "theme": "love",
                                      "created_at": "2026-12-10T10:00:00+00:00",
                                      "answers": answers or {str(q): 0 for q in range(15)}})


def data_of(wire):
    return " ".join(str(p.get("reply_markup", "")) for _, p in wire.calls)


# ---------------------------------------------------------------- texts and questions

@pytest.mark.parametrize("module", [gifts, friend_trees])
def test_same_keys_and_placeholders(module):
    fields = lambda s: {f for _, f, _, _ in string.Formatter().parse(s) if f}
    for lang, table in module.TEXTS.items():
        assert table.keys() == module.TEXTS["en"].keys()
        for key, text in module.TEXTS["en"].items():
            assert fields(table[key]) == fields(text), (lang, key)


@pytest.mark.parametrize("theme", list(themes.LABELS))
def test_questions_match_across_languages(theme):
    sets = [themes.questions_for(theme, lang) for lang in ("uz", "ru", "en")]
    assert {len(s) for s in sets} == {15}
    for same_question in zip(*sets):
        assert len({len(q["options"]) for q in same_question}) == 1
        assert all(q["text"].strip() and all(q["options"]) for q in same_question)
    if theme != themes.DEFAULT:  # the emoji shows that the options are in the same order
        for same_question in zip(*sets):
            for option in zip(*(q["options"] for q in same_question)):
                assert len({o.split(" ")[0] for o in option}) == 1, option


def test_unknown_theme_falls_back():
    assert themes.theme_of({"theme": "hack"}) == themes.theme_of({}) == themes.theme_of(None) == "friends"


# ---------------------------------------------------------------- themed tests

def test_create_and_take_a_love_test(main, monkeypatch):
    fake_db().tables["tests"] = []
    wire = run_bot(main, monkeypatch, [(OWNER, "cb:create_test"), (OWNER, "cb:theme_love")]
                   + [(OWNER, "cb:test_answer_1")] * 15)
    test = fake_db().tables["tests"][0]
    assert test["theme"] == "love" and any("feel loved" in t for t in wire.said(OWNER))
    wire = run_bot(main, monkeypatch, [(FRIEND, f"/start s_{test['id']}")] + [(FRIEND, "cb:taking_answer_1")] * 15)
    assert any("feel loved" in t for t in wire.said(FRIEND))
    assert fake_db().tables["test_results"][0]["score"] == 100


def test_standard_test_does_not_need_the_new_column(main, monkeypatch):
    fake_db().tables["tests"] = []
    run_bot(main, monkeypatch, [(OWNER, "cb:create_test"), (OWNER, "cb:theme_friends")]
            + [(OWNER, "cb:test_answer_0")] * 15)
    assert "theme" not in fake_db().tables["tests"][0]


def test_my_tests_switches_between_own_tests_only(main, monkeypatch):
    add_love_test()
    wire = run_bot(main, monkeypatch, [(OWNER, "cb:my_tests"), (OWNER, f"cb:my_test_{uuid.UUID(TEST_ID).hex}"),
                                       (FRIEND, f"cb:my_test_{uuid.UUID(LOVE_ID).hex}")])
    newest, other = wire.said(OWNER)
    assert LOVE_ID in newest and TEST_ID in other
    assert not any(LOVE_ID in t for t in wire.said(FRIEND))


def test_answers_of_a_chosen_test_use_its_questions(main, monkeypatch):
    add_love_test()
    for test in (TEST_ID, LOVE_ID):
        main.friend_answers.save_answers(fake_db(), test, FRIEND, {q: 0 for q in range(15)})
    love, std = uuid.UUID(LOVE_ID).hex, uuid.UUID(TEST_ID).hex
    wire = run_bot(main, monkeypatch, [(OWNER, f"cb:ans_view_{FRIEND}_0_{love}"), (OWNER, f"cb:ans_view_{FRIEND}_0_{std}"),
                                       (8, f"cb:ans_view_{FRIEND}_0_{love}")])
    assert "feel loved" in wire.said(OWNER)[0] and "feel loved" not in wire.said(OWNER)[1]
    assert "15/15" not in wire.said(8)[0]


def test_callback_data_fits_telegram_limit():
    uid, hexid = "9" * 12, "f" * 32
    for data in (f"ans_view_{uid}_99_{hexid}", f"gift_buy_{max(gifts.CATALOG, key=len)}_{uid}", f"nyt_my_tree_{hexid}"):
        assert len(data.encode()) <= 64, data


# ---------------------------------------------------------------- gifts

def test_gift_end_to_end(main, monkeypatch):
    give_points(FRIEND, 10)
    wire = run_bot(main, monkeypatch, [
        (FRIEND, f"cb:gift_to_{OWNER}"), (FRIEND, f"cb:gift_buy_rose_{OWNER}"), (FRIEND, "With love <3"),
        (FRIEND, "cb:gift_send"), (FRIEND, "cb:gift_send"), (OWNER, "/gifts")])
    assert len(fake_db().tables["new_year_gifts"]) == 1
    assert invites.get_points(fake_db(), FRIEND) == 5
    assert any("Bekzod" in t and "With love &lt;3" in t for t in wire.said(OWNER))
    assert "🌹" in gifts.tree_line(fake_db(), OWNER, "en")
    assert "love" not in gifts.tree_line(fake_db(), OWNER, "en")


def test_not_enough_points(main, monkeypatch):
    give_points(FRIEND, 4)
    wire = run_bot(main, monkeypatch, [(FRIEND, f"cb:gift_buy_rose_{OWNER}"), (FRIEND, "cb:gift_nonote"),
                                       (FRIEND, "cb:gift_send")])
    assert any("Not enough points" in t for t in wire.said(FRIEND))
    assert not fake_db().tables.get("new_year_gifts") and invites.get_points(fake_db(), FRIEND) == 4


def test_same_gift_id_is_paid_once_and_balance_never_goes_negative(main):
    give_points(FRIEND, 8)
    one = str(uuid.uuid4())
    assert gifts.buy(fake_db(), one, FRIEND, OWNER, "rose", None) == ("ok", 3)
    assert gifts.buy(fake_db(), one, FRIEND, OWNER, "rose", None) == ("duplicate", 3)
    assert gifts.buy(fake_db(), str(uuid.uuid4()), FRIEND, OWNER, "rose", None) == ("poor", 3)


def test_no_gift_to_self_or_out_of_season(main, monkeypatch):
    give_points(FRIEND, 50)
    run_bot(main, monkeypatch, [(FRIEND, f"cb:gift_buy_rose_{FRIEND}"), (FRIEND, "cb:gift_nonote"), (FRIEND, "cb:gift_send")])
    monkeypatch.setenv("NEW_YEAR_END", "2021-01-01")
    run_bot(main, monkeypatch, [(FRIEND, f"cb:gift_buy_rose_{OWNER}"), (FRIEND, "cb:gift_nonote"), (FRIEND, "cb:gift_send")])
    assert not fake_db().tables.get("new_year_gifts")


def test_abandoned_letter_does_not_take_the_gift_note(main, monkeypatch):
    give_points(FRIEND, 10)
    run_bot(main, monkeypatch, [(FRIEND, "cb:letter_write_8"), (FRIEND, f"cb:gift_buy_rose_{OWNER}"),
                                (FRIEND, "for the gift"), (FRIEND, "cb:gift_send")])
    assert fake_db().tables["new_year_gifts"][0]["note"] == "for the gift"
    assert not fake_db().tables.get("new_year_letters")


def test_abandoned_letter_does_not_take_a_birthday(main, monkeypatch):
    wire = run_bot(main, monkeypatch, [(FRIEND, f"cb:letter_write_{OWNER}"), (FRIEND, "cb:add_birthday"),
                                       (FRIEND, "Ali 5 March")])
    assert not any("Send it?" in t for t in wire.said(FRIEND))


def test_gifts_are_in_the_tree_caption(main):
    give_points(8, 5)
    climbed()
    gifts.buy(fake_db(), str(uuid.uuid4()), 8, OWNER, "bear", "secret note")
    bot = FakeBot()
    run(nyt.send_friend_tree(bot, fake_db(), FRIEND, TEST_ID, str(FRIEND), "en", ""))
    assert "🧸 1" in bot.photos[0].caption and "secret" not in bot.photos[0].caption


def test_tree_still_opens_without_the_gift_table(main, monkeypatch):
    class Broken:
        def table(self, name):
            raise RuntimeError("relation does not exist")
    assert gifts.tree_line(Broken(), OWNER, "en") == ""


# ---------------------------------------------------------------- friends' trees

def test_friend_trees_list(main):
    add_love_test(owner=8)
    climbed(FRIEND)             # I climbed OWNER's tree
    climbed(8)                  # 8 climbed OWNER's tree and has a love test
    key = lambda who: [(t["id"], c) for t, c in friend_trees.find_trees(fake_db(), who)]
    assert key(FRIEND) == [(TEST_ID, True)]
    assert key(OWNER) == [(LOVE_ID, False)]
    assert key(9) == []


def test_friend_trees_screen(main, monkeypatch):
    climbed()
    wire = run_bot(main, monkeypatch, [(FRIEND, "/friends"), (FRIEND, "cb:trees_0"), (9, "/friends"),
                                       (FRIEND, f"cb:nyt_open_{TEST_ID}"), (FRIEND, "cb:invite"), (FRIEND, "cb:gifts_0")])
    assert f"nyt_open_{TEST_ID}" in data_of(wire) and f"gift_to_{OWNER}" in data_of(wire)
    assert any(n == "sendPhoto" for n, _ in wire.calls)
    assert "Пока нет ёлок" in wire.said(9)[0]
    assert not any("Something went wrong" in t for t in wire.said(FRIEND))
