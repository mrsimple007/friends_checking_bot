"""Friends' answers: the test owner can see what each friend answered (tests taken from now on)."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import themes
from bot_utils import db, esc, names_for, show_screen, user_lang

logger = logging.getLogger(__name__)

TABLE = "test_taker_answers"
PER_PAGE = 10
TOTAL = 15

TEXTS = {
    "uz": {
        "btn": "👀 Do'stlarim javoblari", "back": "🔙 Orqaga",
        "title": "👀 <b>Do'stlaringiz javoblari</b>\n\nKimning javoblarini ko'rmoqchisiz?",
        "none": "Hali ko'rsatiladigan javoblar yo'q. Do'stlaringiz testni yechgach, javoblari shu yerda chiqadi.\n\n"
                "<i>Bu imkoniyat qo'shilishidan oldin yechilgan testlarning javoblari saqlanmagan.</i>",
        "header": "👀 <b>{name}</b> javoblari: <b>{ok}/15</b>", "right": "to'g'risi",
        "error": "❌ Xatolik yuz berdi. Keyinroq urinib ko'ring.",
    },
    "ru": {
        "btn": "👀 Ответы друзей", "back": "🔙 Назад",
        "title": "👀 <b>Ответы друзей</b>\n\nЧьи ответы показать?",
        "none": "Пока нет ответов. Они появятся здесь, когда друзья пройдут ваш тест.\n\n"
                "<i>Ответы из тестов, пройденных до появления этой функции, не сохранились.</i>",
        "header": "👀 Ответы <b>{name}</b>: <b>{ok}/15</b>", "right": "верно",
        "error": "❌ Произошла ошибка. Попробуйте позже.",
    },
    "en": {
        "btn": "👀 Friends' answers", "back": "🔙 Back",
        "title": "👀 <b>Your friends' answers</b>\n\nWhose answers do you want to see?",
        "none": "No answers yet. They appear here once friends take your test.\n\n"
                "<i>Answers from tests taken before this feature was added were not saved.</i>",
        "header": "👀 <b>{name}</b>'s answers: <b>{ok}/15</b>", "right": "correct",
        "error": "❌ Something went wrong. Please try again later.",
    },
}


def tx(lang: str, key: str, **kw) -> str:
    text = (TEXTS.get(lang) or TEXTS["en"])[key]
    return text.format(**kw) if kw else text


def save_answers(client, test_id: str, user_id, answers: dict) -> None:
    """Keep the friend's latest attempt."""
    client.table(TABLE).upsert({
        "test_id": test_id, "user_id": str(user_id),
        "answers": {str(q): a for q, a in answers.items()},
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }, on_conflict="test_id,user_id").execute()


def _own_test(client, owner_id, test_hex=None):
    """One of the caller's own tests (the newest by default). Never anybody else's."""
    query = client.table("tests").select("*").eq("user_id", str(owner_id))
    if test_hex:
        query = query.eq("id", str(uuid.UUID(test_hex)))
    rows = query.order("created_at", desc=True).limit(1).execute().data
    return rows[0] if rows else None


def answers_text(owner_answers: dict, friend_answers: dict, name: str, lang: str,
                 theme: str = themes.DEFAULT) -> str:
    def option(question, index):
        options = question["options"]
        return esc(options[index]) if isinstance(index, int) and 0 <= index < len(options) else "—"

    lines, ok = [], 0
    for i, question in enumerate(themes.questions_for(theme, lang)[:TOTAL]):
        theirs, mine = friend_answers.get(str(i)), owner_answers.get(str(i))
        right = theirs is not None and theirs == mine
        ok += right
        line = f"{i + 1}. {esc(question['text'])}\n{'✅' if right else '❌'} {option(question, theirs)}"
        if not right:
            line += f" ({tx(lang, 'right')}: {option(question, mine)})"
        lines.append(line)
    return tx(lang, "header", name=esc(name), ok=ok) + "\n\n" + "\n\n".join(lines)


async def show_list(update, context):
    """ans_list_<page>[_<test>]: friends whose answers are saved, newest first."""
    query = update.callback_query
    await query.answer()
    uid = update.effective_user.id
    lang = user_lang(uid)
    page, *rest = query.data[len("ans_list_"):].split("_")
    page, suffix = int(page), "".join("_" + r for r in rest)
    rows = []
    try:
        client = db()
        test = _own_test(client, uid, rest[0] if rest else None)
        takers = (client.table(TABLE).select("user_id").eq("test_id", test["id"])
                  .order("updated_at", desc=True).order("user_id").execute().data or []) if test else []
        page = min(page, max(0, (len(takers) - 1) // PER_PAGE))
        shown = [str(r["user_id"]) for r in takers[page * PER_PAGE:(page + 1) * PER_PAGE]]
        names = names_for(client, shown)
        rows = [[InlineKeyboardButton(names[u], callback_data=f"ans_view_{u}_{page}{suffix}")] for u in shown]
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("◀️", callback_data=f"ans_list_{page - 1}{suffix}"))
        if (page + 1) * PER_PAGE < len(takers):
            nav.append(InlineKeyboardButton("▶️", callback_data=f"ans_list_{page + 1}{suffix}"))
        if nav:
            rows.append(nav)
        text = tx(lang, "title" if takers else "none")
    except Exception as e:
        logger.error(f"ANSWERS_LIST_FAILED: user {uid}: {e}")
        text = tx(lang, "error")
    rows.append([InlineKeyboardButton(tx(lang, "back"), callback_data=f"my_test{suffix}" if suffix else "my_tests")])
    await show_screen(update, context, text, InlineKeyboardMarkup(rows))


async def show_answers(update, context):
    """ans_view_<friend>_<page>[_<test>]"""
    query = update.callback_query
    await query.answer()
    uid = update.effective_user.id
    lang = user_lang(uid)
    friend, page, *rest = query.data[len("ans_view_"):].split("_")
    suffix = "".join("_" + r for r in rest)
    try:
        client = db()
        test = _own_test(client, uid, rest[0] if rest else None)
        found = (client.table(TABLE).select("answers").eq("test_id", test["id"]).eq("user_id", friend)
                 .execute().data) if test else None
        if found:
            text = answers_text(test.get("answers") or {}, found[0]["answers"],
                                names_for(client, [friend])[friend], lang, themes.theme_of(test))
        else:
            text = tx(lang, "none")
    except Exception as e:
        logger.error(f"ANSWERS_VIEW_FAILED: user {uid}: {e}")
        text = tx(lang, "error")
    await show_screen(update, context, text, InlineKeyboardMarkup(
        [[InlineKeyboardButton(tx(lang, "back"), callback_data=f"ans_list_{page}{suffix}")]]))
