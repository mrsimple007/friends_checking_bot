"""/stats for admins: how many people use letters, gifts, invites, themed tests and friends' answers."""
from __future__ import annotations

import asyncio
import logging

from telegram.constants import ParseMode

import new_year_tree as nyt
import themes
from bot_utils import db

logger = logging.getLogger(__name__)

PAGE = 1000  # Supabase returns at most 1000 rows per request


def _all(client, table: str, columns: str, order: tuple, theme_only: bool = False) -> list:
    rows, start = [], 0
    while True:
        query = client.table(table).select(columns)
        if theme_only:
            query = query.neq("theme", themes.DEFAULT)
        for column in order:
            query = query.order(column)
        part = query.range(start, start + PAGE - 1).execute().data or []
        rows += part
        if len(part) < PAGE:
            return rows
        start += PAGE


def _today(rows: list, column: str, day) -> list:
    return [r for r in rows if r.get(column) and nyt.tashkent_today(nyt._parse_ts(r[column])) == day]


def _people(rows: list, column: str) -> set:
    return {str(r[column]) for r in rows}


def collect(client, now=None) -> str:
    day = nyt.tashkent_today(now)
    everyone, active_today, sections = set(), set(), []

    def section(title, build):
        try:
            sections.append(f"<b>{title}</b>\n" + "\n".join(f"  • {line}" for line in build()))
        except Exception as e:
            logger.error(f"STATS_FAILED: {title}: {e}")
            sections.append(f"<b>{title}</b>\n  ⚠️ not available (has the migration been run?)")

    def used(rows, person, when):
        """Adds to the overall counts; returns (people, rows today, people today)."""
        today = _today(rows, when, day)
        everyone.update(_people(rows, person))
        active_today.update(_people(today, person))
        return len(_people(rows, person)), len(today), len(_people(today, person))

    def letters():
        rows = _all(client, "new_year_letters", "sender_id, recipient_id, created_at",
                    ("recipient_id", "sender_id", "season"))
        people, today, today_people = used(rows, "sender_id", "created_at")
        return [f"Letters: {len(rows)} (today {today})", f"People who wrote: {people} (today {today_people})",
                f"People with letters waiting: {len(_people(rows, 'recipient_id'))}"]

    def gift_lines():
        rows = _all(client, "new_year_gifts", "sender_id, recipient_id, price, created_at", ("id",))
        people, today, today_people = used(rows, "sender_id", "created_at")
        return [f"Gifts: {len(rows)} (today {today})", f"People who sent: {people} (today {today_people})",
                f"People who received: {len(_people(rows, 'recipient_id'))}",
                f"Points spent: {sum(r['price'] for r in rows)}"]

    def invite_lines():
        rows = _all(client, "friend_invites", "invitee_id, inviter_id, qualified_at", ("invitee_id",))
        counted = [r for r in rows if r.get("qualified_at")]
        people, today, today_people = used(counted, "inviter_id", "qualified_at")
        return [f"New users who came by link: {len(rows)}",
                f"Counted (finished or made a test): {len(counted)} (today {today})",
                f"People who invited: {people} (in today's marathon: {today_people})"]

    def theme_lines():
        rows = _all(client, "tests", "id, user_id, theme, created_at", ("id",), theme_only=True)
        people, today, today_people = used(rows, "user_id", "created_at")
        by_theme = [f"{themes.label(t, 'en')}: {sum(r['theme'] == t for r in rows)}"
                    for t in themes.LABELS if t != themes.DEFAULT]
        return [f"Themed tests: {len(rows)} (today {today})",
                f"People who made one: {people} (today {today_people})"] + by_theme

    def answer_lines():
        rows = _all(client, "test_taker_answers", "test_id, user_id, updated_at", ("test_id", "user_id"))
        today = _today(rows, "updated_at", day)
        return [f"Tests taken with answers saved: {len(rows)} (today {len(today)})"]

    section("💌 Letters", letters)
    section("🎁 Gifts", gift_lines)
    section("🏃 Invites and marathon", invite_lines)
    section("💕 Themed tests", theme_lines)
    section("🔎 Friends' answers", answer_lines)
    head = (f"📊 <b>New features</b> · {day.strftime('%d.%m.%Y')}, Tashkent time\n\n"
            f"👤 People who used at least one: <b>{len(everyone)}</b> (today <b>{len(active_today)}</b>)\n"
            "<i>Wrote a letter, sent a gift, brought a friend or made a themed test.</i>")
    return "\n\n".join([head] + sections)


async def stats_command(update, context):
    """Admins only; anybody else gets no answer."""
    from config import ADMIN_IDS
    if update.effective_user.id not in ADMIN_IDS:
        return
    text = await asyncio.to_thread(collect, db())
    await context.bot.send_message(chat_id=update.effective_chat.id, text=text, parse_mode=ParseMode.HTML)
