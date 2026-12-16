"""
Gifts under a friend's New Year tree, bought with points.

Everybody who sees the tree sees the gifts; the note is only shown to the recipient.
Balance check, payment and saving happen in one database function (send_gift).
"""
from __future__ import annotations

import logging
import uuid
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler, CommandHandler, ConversationHandler, MessageHandler, filters

import invites
import new_year_tree as nyt
from bot_utils import TypingConversation, db, esc, names_for, safe_send, show_screen, user_lang

logger = logging.getLogger(__name__)

NOTE_MAX = 200
PER_PAGE = 5
NOTING, CONFIRMING = range(110, 112)

# key: (emoji, price in points, names)
CATALOG = {
    "candy": ("🍬", 1, {"uz": "Konfet", "ru": "Конфета", "en": "Candy"}),
    "mandarin": ("🍊", 1, {"uz": "Mandarin", "ru": "Мандарин", "en": "Mandarin"}),
    "snowflake": ("❄️", 2, {"uz": "Qor uchquni", "ru": "Снежинка", "en": "Snowflake"}),
    "cocoa": ("☕", 2, {"uz": "Issiq kakao", "ru": "Горячее какао", "en": "Hot cocoa"}),
    "bear": ("🧸", 3, {"uz": "Ayiqcha", "ru": "Мишка", "en": "Teddy bear"}),
    "rose": ("🌹", 5, {"uz": "Atirgul", "ru": "Роза", "en": "Rose"}),
    "cake": ("🎂", 5, {"uz": "Tort", "ru": "Торт", "en": "Cake"}),
    "guitar": ("🎸", 8, {"uz": "Gitara", "ru": "Гитара", "en": "Guitar"}),
    "ring": ("💍", 15, {"uz": "Uzuk", "ru": "Кольцо", "en": "Ring"}),
    "crown": ("👑", 25, {"uz": "Toj", "ru": "Корона", "en": "Crown"}),
    "castle": ("🏰", 40, {"uz": "Saroy", "ru": "Дворец", "en": "Castle"}),
    "diamond": ("💎", 50, {"uz": "Olmos", "ru": "Бриллиант", "en": "Diamond"}),
}

TEXTS = {
    "uz": {
        "btn_gift": "🎁 Sovg'a yuborish", "btn_mine": "🎁 Mening sovg'alarim", "btn_back": "🔙 Orqaga",
        "btn_no_note": "➡️ Tilaksiz davom etish", "btn_send": "✅ Yuborish", "btn_cancel": "❌ Bekor qilish",
        "btn_return": "🎁 Javoban sovg'a yuborish",
        "pick": "🎁 <b>{name}</b> uchun sovg'a tanlang\n\nSovg'a archasi tagida hammaga ko'rinadi.\n💎 Ballaringiz: <b>{points}</b>",
        "poor": "Ballaringiz yetarli emas: sovg'a narxi {price}, sizda {points} ball bor. Do'st taklif qilib ball yig'ing 👇",
        "note": ("{gift} tanlandi. <b>{name}</b> uchun tilak yozing (ko'pi bilan {max} ta belgi). "
                 "Uni faqat <b>{name}</b> o'qiydi."),
        "long": "Tilak juda uzun: {n} ta belgi. Ko'pi bilan {max} ta bo'lishi kerak.",
        "text_only": "Iltimos, tilakni oddiy matn bilan yozing.",
        "confirm": "🎁 <b>{name}</b> uchun: {gift}\nNarxi: <b>{price} ball</b>", "confirm_note": "💌 Tilak: {note}",
        "confirm_end": "Yuboramizmi?",
        "sent": "✅ {gift} endi <b>{name}</b>ning archasi tagida!\n💎 Qolgan ballaringiz: <b>{points}</b>",
        "got": "🎁 <b>{name}</b> archangiz tagiga sovg'a qo'ydi: {gift}!",
        "mine": "🎁 <b>Sovg'alaringiz</b>: {n} ta", "none": "Archangiz tagida hali sovg'a yo'q. Archangizni do'stlaringizga ulashing!",
        "from": "{gift} · <b>{name}</b>dan",
        "line": "🎁 Archa tagida: {items}",
        "self": "O'zingizga sovg'a yubora olmaysiz 😄", "closed": "Sovg'alar hozircha yopiq.",
        "cancelled": "Sovg'a yuborilmadi.", "expired": "Bu tanlov eskirgan. Archani qayta oching.",
        "error": "❌ Xatolik yuz berdi. Keyinroq urinib ko'ring.",
    },
    "ru": {
        "btn_gift": "🎁 Подарить подарок", "btn_mine": "🎁 Мои подарки", "btn_back": "🔙 Назад",
        "btn_no_note": "➡️ Без пожелания", "btn_send": "✅ Отправить", "btn_cancel": "❌ Отмена",
        "btn_return": "🎁 Подарить в ответ",
        "pick": "🎁 Выберите подарок. Получатель: <b>{name}</b>\n\nПодарок под ёлкой увидят все.\n💎 Ваши баллы: <b>{points}</b>",
        "poor": "Не хватает баллов: подарок стоит {price}, у вас {points}. Приглашайте друзей, чтобы получить больше 👇",
        "note": "Ваш выбор: {gift}. Напишите пожелание (до {max} символов). Его прочитает только получатель: <b>{name}</b>.",
        "long": "Пожелание слишком длинное: {n} символов при максимуме {max}.",
        "text_only": "Пожалуйста, напишите пожелание обычным текстом.",
        "confirm": "🎁 Получатель: <b>{name}</b>\nПодарок: {gift}\nЦена в баллах: <b>{price}</b>", "confirm_note": "💌 Пожелание: {note}",
        "confirm_end": "Отправить?",
        "sent": "✅ Подарок под ёлкой: {gift}. Получатель: <b>{name}</b>\n💎 Осталось баллов: <b>{points}</b>",
        "got": "🎁 Под вашей ёлкой новый подарок: {gift}! От кого: <b>{name}</b>",
        "mine": "🎁 <b>Ваши подарки</b>: {n}", "none": "Под вашей ёлкой пока нет подарков. Поделитесь ёлкой с друзьями!",
        "from": "{gift} · от: <b>{name}</b>",
        "line": "🎁 Под ёлкой: {items}",
        "self": "Нельзя подарить подарок себе 😄", "closed": "Подарки сейчас закрыты.",
        "cancelled": "Подарок не отправлен.", "expired": "Этот выбор устарел. Откройте ёлку ещё раз.",
        "error": "❌ Произошла ошибка. Попробуйте позже.",
    },
    "en": {
        "btn_gift": "🎁 Send a gift", "btn_mine": "🎁 My gifts", "btn_back": "🔙 Back",
        "btn_no_note": "➡️ Continue without a note", "btn_send": "✅ Send", "btn_cancel": "❌ Cancel",
        "btn_return": "🎁 Send one back",
        "pick": "🎁 Pick a gift for <b>{name}</b>\n\nEveryone who opens the tree will see it.\n💎 Your points: <b>{points}</b>",
        "poor": "Not enough points: this gift costs {price} and you have {points}. Invite friends to earn more 👇",
        "note": "You picked {gift}. Write a note for <b>{name}</b> (up to {max} characters). Only <b>{name}</b> can read it.",
        "long": "The note is too long: {n} characters, the limit is {max}.",
        "text_only": "Please write the note as plain text.",
        "confirm": "🎁 For <b>{name}</b>: {gift}\nPrice in points: <b>{price}</b>", "confirm_note": "💌 Note: {note}",
        "confirm_end": "Send it?",
        "sent": "✅ {gift} is now under <b>{name}</b>'s tree!\n💎 Points left: <b>{points}</b>",
        "got": "🎁 <b>{name}</b> put a gift under your tree: {gift}!",
        "mine": "🎁 <b>Your gifts</b>: {n}", "none": "No gifts under your tree yet. Share your tree with friends!",
        "from": "{gift} · from <b>{name}</b>",
        "line": "🎁 Under the tree: {items}",
        "self": "You can't send a gift to yourself 😄", "closed": "Gifts are closed right now.",
        "cancelled": "The gift was not sent.", "expired": "This choice has expired. Open the tree again.",
        "error": "❌ Something went wrong. Please try again later.",
    },
}


def tx(lang: str, key: str, **kw) -> str:
    text = (TEXTS.get(lang) or TEXTS["en"])[key]
    return text.format(**kw) if kw else text


def gift_name(key: str, lang: str) -> str:
    emoji, _, names = CATALOG.get(key) or ("🎁", 0, {"en": ""})
    return f"{emoji} {names.get(lang) or names['en']}".strip()


def season() -> int:
    """All gifts of one winter share the year the season ends in."""
    return nyt._season_bounds()[1].year


# ---------------------------------------------------------------- storage

def buy(client, gift_id: str, sender, recipient, key: str, note: Optional[str]) -> tuple:
    """('ok' | 'duplicate' | 'poor', points left)"""
    row = client.rpc("send_gift", {
        "p_id": gift_id, "p_sender": str(sender), "p_recipient": str(recipient), "p_gift": key,
        "p_price": CATALOG[key][1], "p_note": note, "p_season": season()}).execute().data[0]
    return row["result"], row["points_left"]


def tree_line(client, owner_id, lang: str) -> str:
    """'🎁 Under the tree: 💎 1 · 🍬 3' for the caption, most valuable first. Never breaks the tree."""
    try:
        rows = (client.table("gift_counts").select("gift, n").eq("recipient_id", str(owner_id))
                .eq("season", season()).execute().data or [])
    except Exception as e:
        logger.error(f"GIFT_LINE_FAILED: {owner_id}: {e}")
        return ""
    rows = sorted((r for r in rows if r["gift"] in CATALOG), key=lambda r: -CATALOG[r["gift"]][1])
    if not rows:
        return ""
    return tx(lang, "line", items=" · ".join(f"{CATALOG[r['gift']][0]} {r['n']}" for r in rows))


# ---------------------------------------------------------------- sending

def _recipient_name(client, user_id: str) -> Optional[str]:
    found = client.table("friends_users").select("telegram_id").eq("telegram_id", user_id).execute().data
    return names_for(client, [user_id])[user_id] if found else None


async def pick(update, context):
    """gift_to_<user id>: the shop. Sent as a new message, because the button sits on the tree photo."""
    query = update.callback_query
    uid, lang = update.effective_user.id, user_lang(update.effective_user.id)
    recipient = query.data[len("gift_to_"):]
    if not nyt.is_season() or recipient == str(uid):
        await query.answer(tx(lang, "self" if recipient == str(uid) else "closed"), show_alert=True)
        return ConversationHandler.END
    await query.answer()
    try:
        name = _recipient_name(db(), recipient)
        points = invites.get_points(db(), uid)
    except Exception as e:
        logger.error(f"GIFT_SHOP_FAILED: user {uid}: {e}")
        name = None
    if name is None:
        await show_screen(update, context, tx(lang, "error"))
        return ConversationHandler.END
    buttons = [InlineKeyboardButton(f"{gift_name(k, lang)} · {v[1]}", callback_data=f"gift_buy_{k}_{recipient}")
               for k, v in CATALOG.items()]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton(invites.tx(lang, "btn_invite"), callback_data="invite")])
    await show_screen(update, context, tx(lang, "pick", name=esc(name), points=points), InlineKeyboardMarkup(rows))
    return ConversationHandler.END


async def choose(update, context):
    """gift_buy_<gift>_<user id>"""
    query = update.callback_query
    uid, lang = update.effective_user.id, user_lang(update.effective_user.id)
    key, recipient = query.data[len("gift_buy_"):].split("_")
    if key not in CATALOG or not nyt.is_season() or recipient == str(uid):
        await query.answer(tx(lang, "closed"), show_alert=True)
        return ConversationHandler.END
    await query.answer()
    points, price = invites.get_points(db(), uid), CATALOG[key][1]
    name = _recipient_name(db(), recipient)
    if name is None:
        await show_screen(update, context, tx(lang, "error"))
        return ConversationHandler.END
    if points < price:
        await show_screen(update, context, tx(lang, "poor", price=price, points=points), InlineKeyboardMarkup([
            [InlineKeyboardButton(invites.tx(lang, "btn_invite"), callback_data="invite")],
            [InlineKeyboardButton(tx(lang, "btn_back"), callback_data=f"gift_to_{recipient}")]]))
        return ConversationHandler.END
    # The id is fixed here, so tapping Send twice buys one gift.
    context.user_data["gift"] = {"id": str(uuid.uuid4()), "key": key, "to": recipient, "name": name, "note": None}
    await show_screen(update, context, tx(lang, "note", gift=gift_name(key, lang), name=esc(name), max=NOTE_MAX),
                      InlineKeyboardMarkup([[InlineKeyboardButton(tx(lang, "btn_no_note"), callback_data="gift_nonote")],
                                            [InlineKeyboardButton(tx(lang, "btn_cancel"), callback_data="gift_cancel")]]))
    return NOTING


async def _confirm(update, context, lang: str, draft: dict):
    parts = [tx(lang, "confirm", name=esc(draft["name"]), gift=gift_name(draft["key"], lang),
                price=CATALOG[draft["key"]][1])]
    if draft["note"]:
        parts.append(tx(lang, "confirm_note", note=esc(draft["note"])))
    parts.append(tx(lang, "confirm_end"))
    await show_screen(update, context, "\n\n".join(parts), InlineKeyboardMarkup([
        [InlineKeyboardButton(tx(lang, "btn_send"), callback_data="gift_send"),
         InlineKeyboardButton(tx(lang, "btn_cancel"), callback_data="gift_cancel")]]))
    return CONFIRMING


async def write_note(update, context):
    lang, draft = user_lang(update.effective_user.id), context.user_data.get("gift")
    if not draft:
        await show_screen(update, context, tx(lang, "expired"))
        return ConversationHandler.END
    note = update.message.text.strip()
    if len(note) > NOTE_MAX:
        await show_screen(update, context, tx(lang, "long", n=len(note), max=NOTE_MAX))
        return NOTING
    draft["note"] = note or None
    return await _confirm(update, context, lang, draft)


async def not_text(update, context):
    await show_screen(update, context, tx(user_lang(update.effective_user.id), "text_only"))


async def no_note(update, context):
    await update.callback_query.answer()
    lang, draft = user_lang(update.effective_user.id), context.user_data.get("gift")
    if not draft:
        return await expired(update, context)
    draft["note"] = None
    return await _confirm(update, context, lang, draft)


async def send(update, context):
    await update.callback_query.answer()
    uid, lang = update.effective_user.id, user_lang(update.effective_user.id)
    draft = context.user_data.get("gift")
    if not draft:
        return await expired(update, context)
    if not nyt.is_season():
        context.user_data.pop("gift", None)
        await show_screen(update, context, tx(lang, "closed"))
        return ConversationHandler.END
    try:
        result, points = buy(db(), draft["id"], uid, draft["to"], draft["key"], draft["note"])
    except Exception as e:
        logger.error(f"GIFT_SEND_FAILED: {uid} -> {draft['to']}: {e}")
        await context.bot.send_message(chat_id=update.effective_chat.id, text=tx(lang, "error"))
        return CONFIRMING  # the draft keeps its id: Send can be pressed again without paying twice
    context.user_data.pop("gift", None)
    if result == "poor":
        await show_screen(update, context, tx(lang, "poor", price=CATALOG[draft["key"]][1], points=points),
                          InlineKeyboardMarkup([[InlineKeyboardButton(invites.tx(lang, "btn_invite"),
                                                                      callback_data="invite")]]))
        return ConversationHandler.END
    await show_screen(update, context, tx(lang, "sent", gift=gift_name(draft["key"], lang),
                                          name=esc(draft["name"]), points=points))
    logger.info(f"GIFT_SENT: {uid} -> {draft['to']} {draft['key']} ({result})")
    to_lang = user_lang(draft["to"])
    text = tx(to_lang, "got", name=esc(names_for(db(), [uid])[str(uid)]), gift=gift_name(draft["key"], to_lang))
    if draft["note"]:
        text += f"\n\n💌 {esc(draft['note'])}"
    await safe_send(context.bot, draft["to"], text, InlineKeyboardMarkup([
        [InlineKeyboardButton(tx(to_lang, "btn_mine"), callback_data="gifts_0")],
        [InlineKeyboardButton(tx(to_lang, "btn_return"), callback_data=f"gift_to_{uid}")]]))
    return ConversationHandler.END


async def cancel(update, context):
    context.user_data.pop("gift", None)
    if update.callback_query:
        await update.callback_query.answer()
    await show_screen(update, context, tx(user_lang(update.effective_user.id), "cancelled"))
    return ConversationHandler.END


async def expired(update, context):
    await update.callback_query.answer()
    await show_screen(update, context, tx(user_lang(update.effective_user.id), "expired"))
    return ConversationHandler.END


# ---------------------------------------------------------------- my gifts

async def show_mine(update, context):
    """gifts_<page> and /gifts: the caller's own gifts with notes, newest first."""
    query = update.callback_query
    if query:
        await query.answer()
    uid, lang = update.effective_user.id, user_lang(update.effective_user.id)
    page = int(query.data.rsplit("_", 1)[1]) if query else 0
    nav = []
    try:
        client = db()
        rows = (client.table("new_year_gifts").select("sender_id, gift, note").eq("recipient_id", str(uid))
                .eq("season", season()).order("created_at", desc=True).order("id").execute().data or [])
        page = min(page, max(0, (len(rows) - 1) // PER_PAGE))
        shown = rows[page * PER_PAGE:(page + 1) * PER_PAGE]
        names = names_for(client, {str(r["sender_id"]) for r in shown})
        lines = []
        for r in shown:
            line = tx(lang, "from", gift=gift_name(r["gift"], lang), name=esc(names[str(r["sender_id"])]))
            lines.append(line + (f"\n💌 {esc(r['note'])}" if r.get("note") else ""))
        text = tx(lang, "mine", n=len(rows)) + "\n\n" + "\n\n".join(lines) if rows else tx(lang, "none")
        if page > 0:
            nav.append(InlineKeyboardButton("◀️", callback_data=f"gifts_{page - 1}"))
        if (page + 1) * PER_PAGE < len(rows):
            nav.append(InlineKeyboardButton("▶️", callback_data=f"gifts_{page + 1}"))
    except Exception as e:
        logger.error(f"MY_GIFTS_FAILED: user {uid}: {e}")
        text = tx(lang, "error")
    back = [InlineKeyboardButton(tx(lang, "btn_back"), callback_data="back_to_menu")]
    await show_screen(update, context, text, InlineKeyboardMarkup(([nav] if nav else []) + [back]))


def register(application) -> None:
    """Before the older conversations, like letters.register."""
    async def restart(update, context):
        from start_handler import start
        await start(update, context)
        return ConversationHandler.END

    new = filters.UpdateType.MESSAGE
    text = MessageHandler(new & filters.TEXT & ~filters.COMMAND, write_note)
    other = MessageHandler(new & ~filters.TEXT & ~filters.COMMAND, not_text)
    application.add_handler(TypingConversation(
        prefix="gift_",
        entry_points=[CallbackQueryHandler(choose, pattern=r"^gift_buy_[a-z]+_\d+$"),
                      CallbackQueryHandler(pick, pattern=r"^gift_to_\d+$")],
        states={NOTING: [CallbackQueryHandler(no_note, pattern="^gift_nonote$"), text, other],
                CONFIRMING: [CallbackQueryHandler(send, pattern="^gift_send$"), text, other]},
        fallbacks=[CallbackQueryHandler(cancel, pattern="^gift_cancel$"), CommandHandler("cancel", cancel),
                   CommandHandler("start", restart)],
        allow_reentry=True, per_message=False))
    application.add_handler(CallbackQueryHandler(expired, pattern="^gift_(send|nonote|cancel)$"))
    application.add_handler(CallbackQueryHandler(show_mine, pattern=r"^gifts_\d+$"))
    application.add_handler(CommandHandler("gifts", show_mine))
