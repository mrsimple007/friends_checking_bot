"""Import the real bot modules against a FakeSupabase, with .env loading disabled.

Never loads real credentials: dotenv is stubbed and dummy env values are used.
"""
from __future__ import annotations

import importlib
import os
import sys
from types import SimpleNamespace
from unittest import mock

from tests.fakes import FakeSupabase

DUMMY_ENV = {
    "ACTIVITY_SUPABASE_URL": "http://localhost:54321",
    "ACTIVITY_SUPABASE_KEY": "test-key",
    "BOT_TOKEN": "123:test",
    "TELEGRAM_BOT_TOKEN_SIMPLELEARNINGUZ": "123:test",
    "GOOGLE_API_KEY": "test",
}

_FAKE = FakeSupabase()


def load_main():
    """Return the imported `main` module wired to a shared FakeSupabase (reset per call)."""
    _FAKE.tables.clear()
    _FAKE.calls.clear()
    if "main" in sys.modules:
        return sys.modules["main"]
    with mock.patch.dict(os.environ, DUMMY_ENV), \
            mock.patch("dotenv.load_dotenv", lambda *a, **k: None), \
            mock.patch("supabase.create_client", lambda *a, **k: _FAKE):
        return importlib.import_module("main")


def fake_db() -> FakeSupabase:
    return _FAKE


class FakeBot:
    username = "friend_checking_bot"

    def __init__(self, fail_photo: bool = False, forbidden_for=()):
        self.photos, self.messages = [], []
        self.fail_photo = fail_photo
        self.forbidden_for = {str(x) for x in forbidden_for}

    async def send_photo(self, chat_id, photo, caption=None, reply_markup=None, parse_mode=None, **kw):
        if str(chat_id) in self.forbidden_for:
            from telegram.error import Forbidden
            raise Forbidden("bot was blocked by the user")
        if self.fail_photo:
            raise RuntimeError("telegram down")
        data = photo.read() if hasattr(photo, "read") else photo
        self.photos.append(SimpleNamespace(chat_id=chat_id, photo=data, caption=caption, reply_markup=reply_markup))

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None, **kw):
        self.messages.append(SimpleNamespace(chat_id=chat_id, text=text, reply_markup=reply_markup))


def buttons(markup):
    if markup is None:
        return []
    return [b for row in markup.inline_keyboard for b in row]
