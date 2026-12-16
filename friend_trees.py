"""Friends' trees: every tree the user can open or climb, in one list."""
from __future__ import annotations

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import gifts
import invites
import new_year_tree as nyt
import themes
from bot_utils import db, names_for, show_screen, start_link, user_lang

logger = logging.getLogger(__name__)

PER_PAGE = 8
CHUNK = 100  # ids per request, keeps the URL short

TEXTS = {
    "uz": {"btn": "🌲 Do'stlarim archalari", "back": "🔙 Orqaga",
           "title": "🌲 <b>Do'stlaringiz archalari</b>\n\n🎄 chiqqan archalaringiz, ochib sovg'a yoki maktub yuborishingiz mumkin\n"
                    "🧗 hali chiqmagan archalaringiz",
           "none": "Hali do'stlaringiz archalari yo'q. Do'stingizning testini yeching yoki o'z archangizni ulashing.",
           "closed": "Archalar mavsumi tugagan.", "error": "❌ Xatolik yuz berdi. Keyinroq urinib ko'ring."},
    "ru": {"btn": "🌲 Ёлки друзей", "back": "🔙 Назад",
           "title": "🌲 <b>Ёлки друзей</b>\n\n🎄 вы уже на ёлке: откройте её, чтобы отправить подарок или письмо\n"
                    "🧗 сюда вы ещё не забирались",
           "none": "Пока нет ёлок друзей. Пройдите тест друга или поделитесь своей ёлкой.",
           "closed": "Сезон ёлок закончился.", "error": "❌ Произошла ошибка. Попробуйте позже."},
    "en": {"btn": "🌲 Friends' trees", "back": "🔙 Back",
           "title": "🌲 <b>Your friends' trees</b>\n\n🎄 trees you've climbed: open one to send a gift or a letter\n"
                    "🧗 trees you haven't climbed yet",
           "none": "No friends' trees yet. Take a friend's test or share your own tree.",
           "closed": "The tree season is over.", "error": "❌ Something went wrong. Please try again later."},
}


def tx(lang: str, key: str) -> str:
    return (TEXTS.get(lang) or TEXTS["en"])[key]


def _tests_by(client, column: str, values) -> list:
    values, out = list(values), []
    for i in range(0, len(values), CHUNK):
        out += (client.table("tests").select("*").in_(column, values[i:i + CHUNK])
                .order("created_at", desc=True).execute().data or [])
    return out


def find_trees(client, user_id) -> list:
    """[(test row, climbed)]: trees I climbed first, then trees of people who climbed mine."""
    me = str(user_id)
    taken = (client.table("test_results").select("test_id").eq("user_id", me)
             .order("created_at", desc=True).execute().data or [])
    climbed_ids = list(dict.fromkeys(str(r["test_id"]) for r in taken))
    by_id = {str(t["id"]): t for t in _tests_by(client, "id", climbed_ids)}
    climbed = [by_id[i] for i in climbed_ids if i in by_id and str(by_id[i]["user_id"]) != me]

    mine = [str(t["id"]) for t in _tests_by(client, "user_id", [me])]
    visitors = set()
    if mine:
        visitors = {str(r["user_id"]) for r in (client.table("test_results").select("user_id")
                                                .in_("test_id", mine).execute().data or [])} - {me}
    seen = {str(t["id"]) for t in climbed}
    fresh = [t for t in _tests_by(client, "user_id", sorted(visitors)) if str(t["id"]) not in seen]
    return [(t, True) for t in climbed] + [(t, False) for t in fresh]


async def show(update, context):
    """trees_<page> and /friends"""
    query = update.callback_query
    if query:
        await query.answer()
    uid, lang = update.effective_user.id, user_lang(update.effective_user.id)
    page = int(query.data.rsplit("_", 1)[1]) if query else 0
    rows = []
    if not nyt.is_season():
        text = tx(lang, "closed")
    else:
        try:
            client = db()
            trees = find_trees(client, uid)
            page = min(page, max(0, (len(trees) - 1) // PER_PAGE))
            shown = trees[page * PER_PAGE:(page + 1) * PER_PAGE]
            names = names_for(client, {str(t["user_id"]) for t, _ in shown})
            for test, climbed in shown:
                label = names[str(test["user_id"])]
                if themes.theme_of(test) != themes.DEFAULT:
                    label += " · " + themes.label(themes.theme_of(test), lang)
                if climbed:
                    rows.append([InlineKeyboardButton(f"🎄 {label}", callback_data=f"nyt_open_{test['id']}")])
                else:
                    rows.append([InlineKeyboardButton(
                        f"🧗 {label}", url=start_link(context.bot.username, f"s_{test['id']}"))])
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton("◀️", callback_data=f"trees_{page - 1}"))
            if (page + 1) * PER_PAGE < len(trees):
                nav.append(InlineKeyboardButton("▶️", callback_data=f"trees_{page + 1}"))
            if nav:
                rows.append(nav)
            text = tx(lang, "title" if trees else "none")
        except Exception as e:
            logger.error(f"FRIEND_TREES_FAILED: user {uid}: {e}")
            text, rows = tx(lang, "error"), []
        rows.append([InlineKeyboardButton(gifts.tx(lang, "btn_mine"), callback_data="gifts_0"),
                     InlineKeyboardButton(invites.tx(lang, "btn_invite"), callback_data="invite")])
    rows.append([InlineKeyboardButton(tx(lang, "back"), callback_data="back_to_menu")])
    await show_screen(update, context, text, InlineKeyboardMarkup(rows))
