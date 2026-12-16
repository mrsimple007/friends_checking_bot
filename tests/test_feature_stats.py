"""/stats: numbers, missing tables, more than 1000 rows, admins only. And writing from a friend's tree."""
from datetime import datetime

import feature_stats
import letters
import new_year_tree as nyt
from tests.bot_harness import fake_db
from tests.fakes import FakeSupabase
from tests.test_first_release import main, run_bot  # noqa: F401  (fixture)
from tests.test_tree_handlers import FRIEND, OWNER, TEST_ID

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=nyt.TASHKENT)
TODAY, BEFORE = "2026-12-20T05:00:00+00:00", "2026-12-18T05:00:00+00:00"


def test_numbers():
    db = FakeSupabase({
        "new_year_letters": [{"sender_id": "1", "recipient_id": "2", "season": 2027, "created_at": TODAY},
                             {"sender_id": "1", "recipient_id": "3", "season": 2027, "created_at": BEFORE}],
        "new_year_gifts": [{"id": "g", "sender_id": "4", "recipient_id": "2", "price": 5, "created_at": BEFORE}],
        "friend_invites": [{"invitee_id": "8", "inviter_id": "1", "qualified_at": TODAY},
                           {"invitee_id": "9", "inviter_id": "5", "qualified_at": None}],
        "tests": [{"id": "a", "user_id": "6", "theme": "love", "created_at": TODAY},
                  {"id": "b", "user_id": "7", "theme": "friends", "created_at": TODAY}],
        "test_taker_answers": [{"test_id": "a", "user_id": "1", "updated_at": TODAY}],
    })
    text = feature_stats.collect(db, NOW)
    for part in ("at least one: <b>3</b> (today <b>2</b>)", "Letters: 2 (today 1)", "People who wrote: 1 (today 1)",
                 "letters waiting: 2", "Gifts: 1 (today 0)", "Points spent: 5", "came by link: 2",
                 "Counted (finished or made a test): 1 (today 1)", "Themed tests: 1 (today 1)", "Love: 1", "saved: 1"):
        assert part in text, part


def test_more_than_one_page():
    db = FakeSupabase({"new_year_letters": [{"sender_id": str(i), "recipient_id": "x", "season": 2027,
                                             "created_at": TODAY} for i in range(2300)]})
    assert "Letters: 2300 (today 2300)" in feature_stats.collect(db, NOW)


def test_one_missing_table_does_not_hide_the_rest():
    class Partial(FakeSupabase):
        def table(self, name):
            if name == "new_year_gifts":
                raise RuntimeError("relation does not exist")
            return super().table(name)
    text = feature_stats.collect(Partial(), NOW)
    assert text.count("not available") == 1 and "Letters: 0" in text


def test_only_admins_get_stats(main, monkeypatch):
    import config
    monkeypatch.setattr(config, "ADMIN_IDS", [OWNER])
    wire = run_bot(main, monkeypatch, [(OWNER, "/stats"), (FRIEND, "/stats")])
    assert "New features" in wire.said(OWNER)[0] and wire.said(FRIEND) == []


def test_write_a_letter_from_a_friends_tree(main, monkeypatch):
    monkeypatch.setattr(nyt, "is_season", lambda now=None: True)
    fake_db().tables["test_results"].append({"test_id": TEST_ID, "user_id": str(FRIEND), "score": 60,
                                             "created_at": BEFORE})
    wire = run_bot(main, monkeypatch, [(FRIEND, "cb:letter_box"), (FRIEND, "cb:trees_0"), (FRIEND, f"cb:nyt_open_{TEST_ID}"),
                                       (FRIEND, f"cb:letter_write_{OWNER}"), (FRIEND, "hi"), (FRIEND, "cb:letter_send")])
    assert f"letter_write_{OWNER}" in str([p.get("reply_markup") for n, p in wire.calls if n == "sendPhoto"])
    assert letters.letters_for(fake_db(), OWNER)[0]["body"] == "hi"
