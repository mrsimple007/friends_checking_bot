"""
New Year letter box: friends write letters through t.me/<bot>?start=letter_<user id>.
Until New Year the owner only sees hints; on LETTERS_OPEN (Tashkent) the box opens.
One letter per sender, recipient and season; sending again before New Year replaces it.
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import date, datetime, timezone
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (CallbackQueryHandler, CommandHandler, ConversationHandler, MessageHandler, filters)

import new_year_tree as nyt
from bot_utils import (SEND_DELAY, db, esc, names_for, safe_send, share_url, show_screen, start_link,
                       TypingConversation, user_lang)

logger = logging.getLogger(__name__)

TABLE = "new_year_letters"
MAX_LEN = 1000
DEFAULT_OPEN = "2027-01-01"
HINTS_SHOWN = 15
NAME_HINT_DAYS, WORD_HINT_DAYS = 1, 3  # days after arrival when the next hints appear
PAGE = 1000
WRITING, CONFIRMING = range(100, 102)

TEXTS = {
    "uz": {
        "btn_box": "💌 Maktublar qutisi", "btn_share": "📤 Havolani yuborish", "btn_back": "🔙 Orqaga",
        "btn_write": "✍️ Maktub yozish", "btn_to_friend": "✍️ Do'stimga maktub yozish", "btn_send": "✅ Yuborish", "btn_rewrite": "✏️ Qayta yozish",
        "btn_cancel": "❌ Bekor qilish", "btn_create": "🎄 O'z archamni yaratish",
        "btn_read": "💌 Maktublarni o'qish",
        "box": ("💌 <b>Yangi yil maktublari</b>\n\nDo'stlaringiz sizga maktub yozadi, siz esa ularni "
                "<b>{day}</b> kuni ochasiz. Ungacha faqat ishoralar 👀\n\n📬 Qutingizda: <b>{n}</b>"),
        "link": "🔗 Havolangiz:\n<code>{link}</code>",
        "share": "💌 Menga Yangi yil maktubini yozing! Uni faqat 1-yanvarda ochaman.",
        "hint": "✉️ {w} ta so'z", "hint_name": "ismi «{c}» bilan boshlanadi", "hint_word": "birinchi so'zi: «{word}»",
        "more": "…va yana {n} ta",
        "more_hints": "<i>Har bir maktubga 1 va 3 kundan keyin yangi ishora qo'shiladi.</i>",
        "empty": "Bu yil qutingizga maktub kelmadi.",
        "ask": ("💌 <b>{name}</b> sizdan Yangi yil maktubini kutmoqda!\n\nMaktub <b>{day}</b> kuni ochiladi va "
                "ismingiz o'shanda ko'rinadi. Ungacha faqat ishoralar ko'rinadi: so'zlar soni, ismingizning "
                "birinchi harfi va maktubning birinchi so'zi."),
        "write": "✍️ <b>{name}</b> uchun maktubni bitta xabarda yozing (ko'pi bilan {max} ta belgi).\n\nBekor qilish: /cancel",
        "too_long": "Maktub juda uzun: {n} ta belgi. Ko'pi bilan {max} ta bo'lishi kerak. Qisqartirib qayta yuboring.",
        "text_only": "Iltimos, maktubni oddiy matn bilan yozing.",
        "preview": "💌 <b>{name}</b> uchun maktubingiz:\n\n{body}\n\nYuboramizmi?",
        "sent": "✅ Maktubingiz <b>{name}</b>ning qutisiga tushdi. U {day} kuni ochiladi!\n\nSizga ham maktub yozishsin: qutingizni oching 👇",
        "replaced": "✅ <b>{name}</b> uchun maktubingiz yangilandi.",
        "cancelled": "Maktub yuborilmadi.", "expired": "Bu qoralama eskirgan. Do'stingizning havolasini qayta oching.",
        "self": "😄 Bu sizning qutingiz! Havolani do'stlaringizga yuboring.",
        "closed": "Maktub yozish vaqti tugagan.", "not_found": "Bunday quti topilmadi.",
        "arrived": "💌 Sizga yangi Yangi yil maktubi keldi! Uni {day} kuni ochasiz.",
        "opened": "🎆 <b>Yangi yilingiz bilan!</b>\n\nMaktublar qutingiz ochildi. Do'stlaringiz nima yozganini o'qing 👇",
        "letter": "💌 <b>{i}/{n}</b> · <b>{name}</b> yozadi:\n\n{body}",
        "error": "❌ Xatolik yuz berdi. Keyinroq urinib ko'ring.",
    },
    "ru": {
        "btn_box": "💌 Ящик писем", "btn_share": "📤 Отправить ссылку", "btn_back": "🔙 Назад",
        "btn_write": "✍️ Написать письмо", "btn_to_friend": "✍️ Написать другу", "btn_send": "✅ Отправить", "btn_rewrite": "✏️ Переписать",
        "btn_cancel": "❌ Отмена", "btn_create": "🎄 Создать свою ёлку", "btn_read": "💌 Читать письма",
        "box": ("💌 <b>Новогодние письма</b>\n\nДрузья пишут вам письма, а откроете вы их <b>{day}</b>. "
                "До этого видны только подсказки 👀\n\n📬 Писем в ящике: <b>{n}</b>"),
        "link": "🔗 Ваша ссылка:\n<code>{link}</code>",
        "share": "💌 Напиши мне новогоднее письмо! Я открою его только 1 января.",
        "hint": "✉️ слов: {w}", "hint_name": "имя начинается на «{c}»", "hint_word": "первое слово: «{word}»",
        "more": "…и ещё {n}",
        "more_hints": "<i>Новые подсказки к письму появляются через 1 и 3 дня.</i>",
        "empty": "В этом году писем не было.",
        "ask": ("💌 <b>{name}</b> ждёт от вас новогоднее письмо!\n\nПисьмо откроется <b>{day}</b>, тогда же "
                "станет видно ваше имя. До этого видны только подсказки: число слов, первая буква "
                "вашего имени и первое слово письма."),
        "write": "✍️ Напишите письмо одним сообщением (до {max} символов). Получатель: <b>{name}</b>\n\nОтмена: /cancel",
        "too_long": "Письмо слишком длинное: {n} символов при максимуме {max}. Сократите и отправьте снова.",
        "text_only": "Пожалуйста, напишите письмо обычным текстом.",
        "preview": "💌 Ваше письмо. Получатель: <b>{name}</b>\n\n{body}\n\nОтправить?",
        "sent": "✅ Письмо в ящике. Получатель: <b>{name}</b>. Откроется {day}!\n\nПусть напишут и вам: откройте свой ящик 👇",
        "replaced": "✅ Письмо обновлено. Получатель: <b>{name}</b>.",
        "cancelled": "Письмо не отправлено.", "expired": "Черновик устарел. Откройте ссылку друга ещё раз.",
        "self": "😄 Это ваш ящик! Отправьте ссылку друзьям.",
        "closed": "Время для писем закончилось.", "not_found": "Такой ящик не найден.",
        "arrived": "💌 Вам пришло новогоднее письмо! Вы откроете его {day}.",
        "opened": "🎆 <b>С Новым годом!</b>\n\nВаш ящик писем открыт. Посмотрите, что написали друзья 👇",
        "letter": "💌 <b>{i}/{n}</b> · Пишет <b>{name}</b>:\n\n{body}",
        "error": "❌ Произошла ошибка. Попробуйте позже.",
    },
    "en": {
        "btn_box": "💌 Letter box", "btn_share": "📤 Send my link", "btn_back": "🔙 Back",
        "btn_write": "✍️ Write a letter", "btn_to_friend": "✍️ Write to a friend", "btn_send": "✅ Send", "btn_rewrite": "✏️ Rewrite",
        "btn_cancel": "❌ Cancel", "btn_create": "🎄 Create my tree", "btn_read": "💌 Read my letters",
        "box": ("💌 <b>New Year letters</b>\n\nYour friends write you letters and you open them on <b>{day}</b>. "
                "Until then you only get hints 👀\n\n📬 Letters in your box: <b>{n}</b>"),
        "link": "🔗 Your link:\n<code>{link}</code>",
        "share": "💌 Write me a New Year letter! I can only open it on January 1.",
        "hint": "✉️ words: {w}", "hint_name": "name starts with “{c}”", "hint_word": "first word: “{word}”",
        "more": "…and {n} more",
        "more_hints": "<i>Each letter gets a new hint after 1 day and after 3 days.</i>",
        "empty": "No letters arrived this year.",
        "ask": ("💌 <b>{name}</b> is waiting for your New Year letter!\n\nIt opens on <b>{day}</b>, and your name is "
                "shown then. Until that day they only see hints: the word count, the first letter of your name "
                "and the first word of the letter."),
        "write": "✍️ Write your letter to <b>{name}</b> in one message (up to {max} characters).\n\nCancel: /cancel",
        "too_long": "The letter is too long: {n} characters, the limit is {max}. Shorten it and send it again.",
        "text_only": "Please write the letter as plain text.",
        "preview": "💌 Your letter to <b>{name}</b>:\n\n{body}\n\nSend it?",
        "sent": "✅ Your letter is in <b>{name}</b>'s box. It opens on {day}!\n\nGet letters too: open your own box 👇",
        "replaced": "✅ Your letter to <b>{name}</b> was updated.",
        "cancelled": "The letter was not sent.", "expired": "This draft has expired. Open your friend's link again.",
        "self": "😄 This is your own box! Send the link to your friends.",
        "closed": "The time for writing letters is over.", "not_found": "This letter box was not found.",
        "arrived": "💌 You got a New Year letter! You can open it on {day}.",
        "opened": "🎆 <b>Happy New Year!</b>\n\nYour letter box is open. See what your friends wrote 👇",
        "letter": "💌 <b>{i}/{n}</b> · <b>{name}</b> writes:\n\n{body}",
        "error": "❌ Something went wrong. Please try again later.",
    },
}
JANUARY = {"uz": "{d}-yanvar", "ru": "{d} января", "en": "January {d}"}


def tx(lang: str, key: str, **kw) -> str:
    text = (TEXTS.get(lang) or TEXTS["en"])[key]
    return text.format(**kw) if kw else text


# ---------------------------------------------------------------- dates

def open_date() -> date:
    raw = (os.environ.get("LETTERS_OPEN") or DEFAULT_OPEN).strip()
    try:
        return date.fromisoformat(raw)
    except ValueError:
        logger.error("Invalid LETTERS_OPEN, using the default")
        return date.fromisoformat(DEFAULT_OPEN)


def day_text(lang: str) -> str:
    day = open_date()
    return JANUARY.get(lang, JANUARY["en"]).format(d=day.day) if day.month == 1 else day.strftime("%d.%m.%Y")


def box_open(now: Optional[datetime] = None) -> bool:
    return nyt.tashkent_today(now) >= open_date()


def can_write(now: Optional[datetime] = None) -> bool:
    return nyt.is_season(now) and not box_open(now)


# ---------------------------------------------------------------- storage

def save_letter(client, recipient_id, sender_id, body: str) -> bool:
    """Returns True for a new letter, False when an earlier one was replaced."""
    key = {"recipient_id": str(recipient_id), "sender_id": str(sender_id), "season": open_date().year}
    updated = (client.table(TABLE).update({"body": body}).eq("recipient_id", key["recipient_id"])
               .eq("sender_id", key["sender_id"]).eq("season", key["season"]).execute())
    if updated.data:
        return False  # created_at stays, so hints already shown don't disappear
    client.table(TABLE).upsert({**key, "body": body, "created_at": datetime.now(timezone.utc).isoformat()},
                               on_conflict="recipient_id,sender_id,season").execute()
    return True


def letters_for(client, recipient_id) -> list:
    return (client.table(TABLE).select("sender_id, body, created_at").eq("recipient_id", str(recipient_id))
            .eq("season", open_date().year).order("created_at").order("sender_id").execute().data or [])


def hint_line(letter: dict, name: str, lang: str, now: Optional[datetime] = None) -> str:
    """What the owner may see before New Year. Must never include the body or the full name."""
    words = letter["body"].split()
    age = (nyt.tashkent_today(now) - nyt.tashkent_today(nyt._parse_ts(letter["created_at"]))).days
    parts = [tx(lang, "hint", w=len(words))]
    if age >= NAME_HINT_DAYS:
        parts.append(tx(lang, "hint_name", c=esc(name.lstrip("@")[:1].upper())))
    # A one-word letter would be given away completely.
    if age >= WORD_HINT_DAYS and len(words) > 1:
        parts.append(tx(lang, "hint_word", word=esc(words[0][:20])))
    return " · ".join(parts)


# ---------------------------------------------------------------- the owner's box

async def show_box(update, context):
    """'Letter box' button and /letters."""
    if update.callback_query:
        await update.callback_query.answer()
    uid = update.effective_user.id
    lang = user_lang(uid)
    try:
        if box_open():
            await _show_letter(update, context, uid, lang, 0)
            return
        client = db()
        letters = letters_for(client, uid)
        shown = letters[-HINTS_SHOWN:][::-1]
        names = names_for(client, [x["sender_id"] for x in shown])
        text = tx(lang, "box", day=day_text(lang), n=len(letters))
        if shown:
            text += "\n\n" + "\n".join(hint_line(x, names[str(x["sender_id"])], lang) for x in shown)
            if len(letters) > len(shown):
                text += "\n" + tx(lang, "more", n=len(letters) - len(shown))
            text += "\n\n" + tx(lang, "more_hints")
        rows = []
        if can_write():
            link = start_link(context.bot.username, f"letter_{uid}")
            text += "\n\n" + tx(lang, "link", link=link)
            rows.append([InlineKeyboardButton(tx(lang, "btn_share"), url=share_url(link, tx(lang, "share")))])
            rows.append([InlineKeyboardButton(tx(lang, "btn_to_friend"), callback_data="trees_0")])
    except Exception as e:
        logger.error(f"LETTER_BOX_FAILED: user {uid}: {e}")
        text, rows = tx(lang, "error"), []
    rows.append([InlineKeyboardButton(tx(lang, "btn_back"), callback_data="back_to_menu")])
    await show_screen(update, context, text, InlineKeyboardMarkup(rows))


async def read_letter(update, context):
    """letter_read_<n>: the caller's own letters only, and only after New Year."""
    await update.callback_query.answer()
    uid = update.effective_user.id
    if not box_open():
        await show_box(update, context)
        return
    await _show_letter(update, context, uid, user_lang(uid), int(update.callback_query.data.rsplit("_", 1)[1]))


async def _show_letter(update, context, uid, lang: str, index: int):
    client = db()
    letters = letters_for(client, uid)
    back = [InlineKeyboardButton(tx(lang, "btn_back"), callback_data="back_to_menu")]
    if not letters:
        await show_screen(update, context, tx(lang, "empty"), InlineKeyboardMarkup([back]))
        return
    index = min(index, len(letters) - 1)
    letter = letters[index]
    name = names_for(client, [letter["sender_id"]])[str(letter["sender_id"])]
    nav = []
    if index > 0:
        nav.append(InlineKeyboardButton("◀️", callback_data=f"letter_read_{index - 1}"))
    if index < len(letters) - 1:
        nav.append(InlineKeyboardButton("▶️", callback_data=f"letter_read_{index + 1}"))
    await show_screen(update, context,
                      tx(lang, "letter", i=index + 1, n=len(letters), name=esc(name), body=esc(letter["body"])),
                      InlineKeyboardMarkup(([nav] if nav else []) + [back]))


# ---------------------------------------------------------------- writing a letter

def _recipient_name(client, raw_id) -> Optional[str]:
    rows = (client.table("friends_users").select("telegram_id").eq("telegram_id", str(raw_id)).execute().data)
    return names_for(client, [raw_id])[str(raw_id)] if rows else None


async def send_letter_prompt(bot, chat_id: int, user_id, recipient_id: str, lang: str) -> None:
    """What a friend sees after opening a letter_ link."""
    button = None
    name = _recipient_name(db(), recipient_id) if recipient_id.isascii() and recipient_id.isdigit() else None
    if name is None:
        text = tx(lang, "not_found")
    elif str(user_id) == recipient_id:
        text, button = tx(lang, "self"), InlineKeyboardButton(tx(lang, "btn_box"), callback_data="letter_box")
    elif not can_write():
        text = tx(lang, "closed")
    else:
        text = tx(lang, "ask", name=esc(name), day=day_text(lang))
        button = InlineKeyboardButton(tx(lang, "btn_write"), callback_data=f"letter_write_{recipient_id}")
    await bot.send_message(chat_id=chat_id, text=text, parse_mode="HTML",
                           reply_markup=InlineKeyboardMarkup([[button]]) if button else None)


async def write_start(update, context):
    query = update.callback_query
    await query.answer()
    uid = update.effective_user.id
    lang = user_lang(uid)
    recipient = query.data[len("letter_write_"):]
    name = _recipient_name(db(), recipient)
    if not can_write() or name is None or recipient == str(uid):
        await show_screen(update, context, tx(lang, "closed" if name else "not_found"))
        return ConversationHandler.END
    context.user_data["letter"] = {"to": recipient, "name": name}
    await show_screen(update, context, tx(lang, "write", name=esc(name), max=MAX_LEN))
    return WRITING


async def write_text(update, context):
    lang = user_lang(update.effective_user.id)
    draft = context.user_data.get("letter")
    if not draft:
        await update.message.reply_text(tx(lang, "expired"))
        return ConversationHandler.END
    body = update.message.text.strip()
    if not body:
        await update.message.reply_text(tx(lang, "text_only"))
        return WRITING
    if len(body) > MAX_LEN:
        await update.message.reply_text(tx(lang, "too_long", n=len(body), max=MAX_LEN))
        return WRITING
    draft["body"] = body
    # Always confirm: nothing typed for another screen may end up in somebody's letter box.
    await update.message.reply_text(
        tx(lang, "preview", name=esc(draft["name"]), body=esc(body)), parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(tx(lang, "btn_send"), callback_data="letter_send")],
            [InlineKeyboardButton(tx(lang, "btn_rewrite"), callback_data="letter_rewrite"),
             InlineKeyboardButton(tx(lang, "btn_cancel"), callback_data="letter_cancel")]]))
    return CONFIRMING


async def write_not_text(update, context):
    await update.message.reply_text(tx(user_lang(update.effective_user.id), "text_only"))


async def write_again(update, context):
    await update.callback_query.answer()
    lang = user_lang(update.effective_user.id)
    draft = context.user_data.get("letter")
    if not draft:
        await show_screen(update, context, tx(lang, "expired"))
        return ConversationHandler.END
    draft.pop("body", None)
    await show_screen(update, context, tx(lang, "write", name=esc(draft["name"]), max=MAX_LEN))
    return WRITING


async def write_send(update, context):
    await update.callback_query.answer()
    uid = update.effective_user.id
    lang = user_lang(uid)
    draft = context.user_data.get("letter")
    if not draft or not draft.get("body"):
        await show_screen(update, context, tx(lang, "expired"))
        return ConversationHandler.END
    if not can_write():
        context.user_data.pop("letter", None)
        await show_screen(update, context, tx(lang, "closed"))
        return ConversationHandler.END
    try:
        is_new = save_letter(db(), draft["to"], uid, draft["body"])
    except Exception as e:
        logger.error(f"LETTER_SAVE_FAILED: {uid} -> {draft['to']}: {e}")
        await context.bot.send_message(chat_id=update.effective_chat.id, text=tx(lang, "error"))
        return CONFIRMING  # draft and buttons are still there: they can press Send again
    context.user_data.pop("letter", None)
    logger.info(f"LETTER_SAVED: {uid} -> {draft['to']} new={is_new}")
    await show_screen(
        update, context, tx(lang, "sent" if is_new else "replaced", name=esc(draft["name"]), day=day_text(lang)),
        InlineKeyboardMarkup([[InlineKeyboardButton(tx(lang, "btn_box"), callback_data="letter_box")],
                              [InlineKeyboardButton(tx(lang, "btn_create"), callback_data="create_test")]]))
    if is_new:
        to_lang = user_lang(draft["to"])
        await safe_send(context.bot, draft["to"], tx(to_lang, "arrived", day=day_text(to_lang)),
                        InlineKeyboardMarkup([[InlineKeyboardButton(tx(to_lang, "btn_box"),
                                                                    callback_data="letter_box")]]))
    return ConversationHandler.END


async def write_cancel(update, context):
    context.user_data.pop("letter", None)
    if update.callback_query:
        await update.callback_query.answer()
    await show_screen(update, context, tx(user_lang(update.effective_user.id), "cancelled"))
    return ConversationHandler.END


async def draft_expired(update, context):
    """Send/Rewrite/Cancel pressed after the bot restarted and forgot the draft."""
    await update.callback_query.answer()
    await show_screen(update, context, tx(user_lang(update.effective_user.id), "expired"))


async def _restart(update, context):
    from start_handler import start
    await start(update, context)
    return ConversationHandler.END


def register(application) -> None:
    """Must be registered before the other conversations, so their leftovers don't take the letter text."""
    new = filters.UpdateType.MESSAGE  # not edits of old messages
    text = MessageHandler(new & filters.TEXT & ~filters.COMMAND, write_text)
    other = MessageHandler(new & ~filters.TEXT & ~filters.COMMAND, write_not_text)
    application.add_handler(TypingConversation(
        prefix="letter_",
        entry_points=[CallbackQueryHandler(write_start, pattern=r"^letter_write_\d+$")],
        states={
            WRITING: [text, other],
            CONFIRMING: [CallbackQueryHandler(write_send, pattern="^letter_send$"),
                         CallbackQueryHandler(write_again, pattern="^letter_rewrite$"), text, other],
        },
        fallbacks=[CallbackQueryHandler(write_cancel, pattern="^letter_cancel$"),
                   CommandHandler("cancel", write_cancel), CommandHandler("start", _restart)],
        allow_reentry=True,
        per_message=False,
    ))
    application.add_handler(CallbackQueryHandler(draft_expired, pattern="^letter_(send|rewrite|cancel)$"))
    application.add_handler(CallbackQueryHandler(show_box, pattern="^letter_box$"))
    application.add_handler(CallbackQueryHandler(read_letter, pattern=r"^letter_read_\d+$"))
    application.add_handler(CommandHandler("letters", show_box))


# ---------------------------------------------------------------- New Year delivery

async def announce_open_boxes(bot, client, now: Optional[datetime] = None) -> int:
    """After New Year: tell every owner with unannounced letters that the box is open. Safe to repeat."""
    if not box_open(now):
        return 0
    season, tried, sent = open_date().year, set(), 0
    while True:
        rows = (client.table(TABLE).select("recipient_id").eq("season", season).is_("notified_at", "null")
                .order("recipient_id").limit(PAGE).execute().data or [])
        todo = [r for r in dict.fromkeys(str(r["recipient_id"]) for r in rows) if r not in tried]
        if not todo:
            break
        for recipient in todo:
            tried.add(recipient)
            lang = user_lang(recipient)
            result = await safe_send(bot, recipient, tx(lang, "opened"), InlineKeyboardMarkup(
                [[InlineKeyboardButton(tx(lang, "btn_read"), callback_data="letter_box")]]))
            if result == "failed":
                continue  # the next run tries again
            sent += result == "sent"
            (client.table(TABLE).update({"notified_at": datetime.now(timezone.utc).isoformat()})
             .eq("recipient_id", recipient).eq("season", season).is_("notified_at", "null").execute())
            await asyncio.sleep(SEND_DELAY)
    logger.info(f"LETTERS_ANNOUNCED: {sent}")
    return sent
