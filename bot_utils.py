"""Small helpers shared by invites.py, letters.py and friend_answers.py."""
from __future__ import annotations

import asyncio
import html
import logging
import urllib.parse

from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter
from telegram.ext import ConversationHandler

logger = logging.getLogger(__name__)

SEND_DELAY = 0.04  # seconds between bulk messages: stays under Telegram's ~30 msg/s


class TypingConversation(ConversationHandler):
    """Takes typed text only while its own button was the last one this person pressed.

    Without this, an abandoned letter would swallow the text meant for a gift note or a birthday.
    """
    _last = {}  # user id -> prefix of the conversation they are in

    def __init__(self, *args, prefix: str, **kwargs):
        super().__init__(*args, **kwargs)
        self._prefix = prefix

    def check_update(self, update):
        user = getattr(update, "effective_user", None)
        query = getattr(update, "callback_query", None)
        if user and query:
            if (query.data or "").startswith(self._prefix):
                self._last[user.id] = self._prefix
            elif self._last.get(user.id) == self._prefix:
                del self._last[user.id]
        elif user and getattr(update, "message", None):
            if not (update.message.text or "").startswith("/") and self._last.get(user.id) != self._prefix:
                return None
        return super().check_update(update)


def db():
    from config import supabase  # lazy: keeps modules importable without credentials
    return supabase


def user_lang(user_id) -> str:
    from start_handler import get_user_language
    lang = get_user_language(int(user_id))
    return lang if lang in ("uz", "ru", "en") else "en"


def plain_name(row) -> str:
    """First name, else @username. Not escaped."""
    row = row or {}
    name = " ".join((row.get("first_name") or "").split())
    if not name and row.get("username"):
        name = "@" + row["username"]
    return (name or "User")[:32]


def names_for(client, user_ids) -> dict:
    """{telegram_id: plain name}. Escape before putting into HTML."""
    ids = [str(u) for u in user_ids]
    if not ids:
        return {}
    rows = (client.table("friends_users").select("telegram_id, first_name, username")
            .in_("telegram_id", ids).execute().data or [])
    found = {str(r["telegram_id"]): plain_name(r) for r in rows}
    return {i: found.get(i, "User") for i in ids}


def esc(text) -> str:
    return html.escape(str(text), quote=False)


def start_link(bot_username: str, payload: str) -> str:
    return f"https://t.me/{bot_username}?start={payload}"


def share_url(link: str, text: str) -> str:
    return ("https://t.me/share/url?url=" + urllib.parse.quote(link, safe="")
            + "&text=" + urllib.parse.quote(text, safe=""))


async def show_screen(update, context, text: str, markup=None) -> None:
    """Edit the message behind a button, or send a new one (commands, buttons under photos)."""
    query = update.callback_query
    if query and not getattr(getattr(query, "message", None), "photo", None):
        try:
            await query.edit_message_text(text, reply_markup=markup, parse_mode=ParseMode.HTML)
        except BadRequest as e:
            if "not modified" not in str(e).lower():
                raise
        return
    await context.bot.send_message(chat_id=update.effective_chat.id, text=text,
                                   reply_markup=markup, parse_mode=ParseMode.HTML)


async def safe_send(bot, chat_id, text: str, markup=None) -> str:
    """'sent', 'gone' (blocked or no such chat: don't retry) or 'failed' (try again later)."""
    for attempt in range(2):
        try:
            await bot.send_message(chat_id=int(chat_id), text=text, reply_markup=markup,
                                   parse_mode=ParseMode.HTML)
            return "sent"
        except RetryAfter as e:
            if attempt:
                break
            wait = e.retry_after
            await asyncio.sleep(getattr(wait, "total_seconds", lambda: wait)() + 1)
        except (Forbidden, BadRequest) as e:
            logger.info(f"SEND_GONE: {chat_id}: {e}")
            return "gone"
        except Exception as e:
            logger.error(f"SEND_FAILED: {chat_id}: {e}")
            return "failed"
    return "failed"
