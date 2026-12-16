"""The announcement: text limits, pictures, paging, rate limits, and the ready check."""
import re

import pytest
from PIL import Image

import new_year_broadcast as nyb
import release_broadcast as rb
from tests.fakes import FakeSupabase
from tests.test_tree_handlers import run


@pytest.mark.parametrize("lang", ["uz", "ru", "en"])
def test_caption_and_picture(lang):
    message = rb.generate_release_message("A_b*(c)" * 20, lang)
    plain = re.sub(r"\\(.)", r"\1", message)
    assert len(plain.encode("utf-16-le")) // 2 <= 1024 and "/letters" in plain
    unescaped = re.sub(r"\\.", "", message).replace("*", "")
    assert not set(unescaped) & set("_[]()~`>#+-=|{}.!")
    assert nyb.language_of(message) == lang
    assert Image.open(rb.load_promo(lang)).size == (1080, 1350)


def test_every_user_is_fetched():
    rows = list(range(2500))

    class Q:
        def __getattr__(self, name):
            return lambda *a, **k: self

        def range(self, a, b):
            self.part = rows[a:b + 1]
            return self

        def execute(self):
            return type("R", (), {"data": [{"telegram_id": str(i), "first_name": None, "language": None}
                                           for i in self.part]})
    client = type("C", (), {"table": lambda self, n: Q()})()
    assert len({u["id"] for u in rb.fetch_all_users(client)}) == 2500


def test_waits_and_retries_when_too_fast(monkeypatch):
    waits, answers = [], [{"success": False, "error": '{"parameters":{"retry_after":7}}'}, {"success": True}]

    async def send(*a):
        return answers.pop(0)

    async def sleep(s):
        waits.append(s)
    monkeypatch.setattr(rb, "_send_photo", send)
    monkeypatch.setattr(rb.asyncio, "sleep", sleep)
    assert run(rb.send_release(None, "", 1, ""))["success"] and waits == [8]


def test_blocked_users_are_not_retried(monkeypatch):
    calls = []

    async def send(*a):
        calls.append(1)
        return {"success": False, "error": "Forbidden: bot was blocked by the user"}
    monkeypatch.setattr(rb, "_send_photo", send)
    assert not run(rb.send_release(None, "", 1, ""))["success"] and len(calls) == 1


def test_not_sent_before_the_migrations(monkeypatch):
    import letters
    monkeypatch.setattr(letters, "can_write", lambda now=None: True)
    assert rb.not_ready(FakeSupabase()) == ""

    class NoTables:
        def table(self, name):
            raise RuntimeError("relation does not exist")
    assert "migrations" in rb.not_ready(NoTables())
    monkeypatch.setattr(letters, "can_write", lambda now=None: False)
    assert "out of date" in rb.not_ready(FakeSupabase())
