"""
Invites, points and the daily marathon.

An invite is recorded when somebody who is NOT in the bot yet opens a ref_/s_/letter_/streak_ link.
It counts (+1 point, +1 in today's marathon) once that person finishes or creates a test.
Points are a ledger (point_events); its primary key makes every award happen at most once.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import new_year_tree as nyt
from bot_utils import (SEND_DELAY, db, esc, names_for, plain_name, safe_send, share_url, show_screen,
                       start_link, user_lang)

logger = logging.getLogger(__name__)

POINTS_PER_INVITE = 1
# (last place, points)
PRIZES = ((1, 50), (2, 30), (3, 20), (10, 10), (30, 5), (100, 2))
PRIZE_PLACES = PRIZES[-1][0]
PAYOUT_LOOKBACK_DAYS = 3  # days re-checked by each payout, in case the bot was down at midnight

TEXTS = {
    "uz": {
        "btn_invite": "🎁 Do'st taklif qilish", "btn_marathon": "🏃 Kunlik marafon",
        "btn_share": "📤 Havolani yuborish", "btn_refresh": "🔄 Yangilash", "btn_back": "🔙 Orqaga",
        "invite": ("🎁 <b>Do'stlaringizni taklif qiling</b>\n\n"
                   "Botga yangi kelgan do'stingiz test yechsa yoki o'z testini yaratsa, sizga "
                   "<b>+{per} ball</b> beriladi.\n\n"
                   "Ballarga do'stlaringizga archa sovg'alari olasiz.\n\n💎 Ballaringiz: <b>{points}</b>\n👥 Taklif qilgan do'stlaringiz: <b>{total}</b>\n\n"
                   "🔗 Havolangiz:\n<code>{link}</code>\n\n"
                   "<i>Test va maktub havolalaringiz orqali kelgan yangi do'stlar ham hisoblanadi.</i>"),
        "share": "🎄 Menga qo'shiling! Do'stlik testini yarating va sizni kim yaxshi bilishini aniqlang.",
        "earned": "🎉 <b>{name}</b> sizning havolangiz orqali qo'shildi: <b>+{per} ball</b>!\n💎 Ballaringiz: <b>{points}</b>",
        "title": ("🏃 <b>Kunlik marafon</b>\n\nHar kuni eng ko'p yangi do'st taklif qilgan 100 kishiga ball beriladi. "
                  "Hisob har kuni 00:00 da (Toshkent vaqti) noldan boshlanadi.\n\n"
                  "🏆 Sovrinlar (ball): 🥇 50 · 🥈 30 · 🥉 20 · 4–10: 10 · 11–30: 5 · 31–100: 2"),
        "today": "<b>Bugun:</b>", "empty": "Hali hech kim yo'q. Birinchi bo'ling!",
        "you": "📍 Siz: <b>{place}-o'rin</b>, {n} 👥", "you_outside": "📍 Siz bugun {n} 👥 taklif qildingiz.",
        "you_none": "Siz bugun hali do'st taklif qilmadingiz.",
        "left": "⏳ Kun tugashiga {h} soat {m} daqiqa qoldi",
        "prize": "🏆 Kechagi marafonda <b>{place}-o'rin</b>ni oldingiz: <b>+{amount} ball</b>!",
        "closed": "Marafon hozircha yopiq.", "error": "❌ Xatolik yuz berdi. Keyinroq urinib ko'ring.",
    },
    "ru": {
        "btn_invite": "🎁 Пригласить друзей", "btn_marathon": "🏃 Марафон дня",
        "btn_share": "📤 Отправить ссылку", "btn_refresh": "🔄 Обновить", "btn_back": "🔙 Назад",
        "invite": ("🎁 <b>Приглашайте друзей</b>\n\n"
                   "Когда новый для бота друг пройдёт тест или создаст свой, вы получите "
                   "баллы: <b>+{per}</b>.\n\n"
                   "За баллы можно дарить друзьям подарки под ёлку.\n\n💎 Ваши баллы: <b>{points}</b>\n👥 Приглашено друзей: <b>{total}</b>\n\n"
                   "🔗 Ваша ссылка:\n<code>{link}</code>\n\n"
                   "<i>Новые друзья по ссылкам на ваш тест и письма тоже считаются.</i>"),
        "share": "🎄 Присоединяйся! Создай тест на дружбу и узнай, кто знает тебя лучше всех.",
        "earned": "🎉 <b>{name}</b> теперь в боте по вашей ссылке. Баллы: <b>+{per}</b>!\n💎 Всего баллов: <b>{points}</b>",
        "title": ("🏃 <b>Марафон дня</b>\n\nКаждый день 100 человек, пригласивших больше всего новых друзей, получают баллы. "
                  "Счёт обнуляется в 00:00 по Ташкенту.\n\n"
                  "🏆 Призы (баллы): 🥇 50 · 🥈 30 · 🥉 20 · 4–10: 10 · 11–30: 5 · 31–100: 2"),
        "today": "<b>Сегодня:</b>", "empty": "Пока никого. Станьте первым!",
        "you": "📍 Ваше место: <b>{place}</b>, {n} 👥", "you_outside": "📍 Сегодня вы пригласили: {n} 👥",
        "you_none": "Сегодня вы ещё никого не пригласили.",
        "left": "⏳ До конца дня: {h} ч {m} мин",
        "prize": "🏆 Ваше место во вчерашнем марафоне: <b>{place}</b>. Баллы: <b>+{amount}</b>!",
        "closed": "Марафон сейчас закрыт.", "error": "❌ Произошла ошибка. Попробуйте позже.",
    },
    "en": {
        "btn_invite": "🎁 Invite friends", "btn_marathon": "🏃 Daily marathon",
        "btn_share": "📤 Send my link", "btn_refresh": "🔄 Refresh", "btn_back": "🔙 Back",
        "invite": ("🎁 <b>Invite your friends</b>\n\n"
                   "When a friend who is new to the bot takes a test or creates one, you get "
                   "<b>+{per} point</b>.\n\n"
                   "Spend points on gifts for your friends' trees.\n\n💎 Your points: <b>{points}</b>\n👥 Friends invited: <b>{total}</b>\n\n"
                   "🔗 Your link:\n<code>{link}</code>\n\n"
                   "<i>New friends who come through your test and letter links count too.</i>"),
        "share": "🎄 Join me! Create a friendship test and find out who knows you best.",
        "earned": "🎉 <b>{name}</b> joined through your link: <b>+{per} point</b>!\n💎 Your points: <b>{points}</b>",
        "title": ("🏃 <b>Daily marathon</b>\n\nEvery day the 100 people who invite the most new friends win points. "
                  "The count restarts at 00:00 Tashkent time.\n\n"
                  "🏆 Prizes (points): 🥇 50 · 🥈 30 · 🥉 20 · 4–10: 10 · 11–30: 5 · 31–100: 2"),
        "today": "<b>Today:</b>", "empty": "Nobody yet. Be the first!",
        "you": "📍 You: <b>#{place}</b>, {n} 👥", "you_outside": "📍 You invited {n} 👥 today.",
        "you_none": "You haven't invited anyone today yet.",
        "left": "⏳ {h} h {m} min left today",
        "prize": "🏆 You took place <b>#{place}</b> in yesterday's marathon: <b>+{amount} points</b>!",
        "closed": "The marathon is closed right now.", "error": "❌ Something went wrong. Please try again later.",
    },
}


def tx(lang: str, key: str, **kw) -> str:
    text = (TEXTS.get(lang) or TEXTS["en"])[key]
    return text.format(**kw) if kw else text


# ---------------------------------------------------------------- invites

def _inviter_from_payload(client, payload: str) -> tuple[Optional[str], str]:
    source, _, value = payload.partition("_")
    if source == "s":
        try:
            return nyt.get_test_owner_id(client, str(uuid.UUID(value))), source
        except ValueError:
            return None, source
    if source in ("ref", "letter", "streak") and value.isascii() and value.isdigit():
        return value, source
    return None, source


def capture_invite(client, user_id, payload: str) -> bool:
    """Remember who brought this person. Call BEFORE the new user is saved to friends_users."""
    user_id = str(user_id)
    if client.table("friends_users").select("telegram_id").eq("telegram_id", user_id).execute().data:
        return False  # already uses the bot
    inviter, source = _inviter_from_payload(client, payload)
    if not inviter or inviter == user_id:
        return False
    if not client.table("friends_users").select("telegram_id").eq("telegram_id", inviter).execute().data:
        return False
    res = client.table("friend_invites").upsert(
        {"invitee_id": user_id, "inviter_id": inviter, "source": source},
        on_conflict="invitee_id", ignore_duplicates=True).execute()
    return bool(res.data)


def qualify_invite(client, invitee_id, now: Optional[datetime] = None) -> Optional[str]:
    """The invited person finished/created a test. Returns the inviter's id the first time only."""
    invitee_id = str(invitee_id)
    rows = (client.table("friend_invites").select("inviter_id").eq("invitee_id", invitee_id)
            .is_("qualified_at", "null").execute().data)
    if not rows:
        return None
    inviter = str(rows[0]["inviter_id"])
    # Award first: if the next call fails, the invite stays open and the retry can't award twice.
    award(client, [{"user_id": inviter, "reason": "invite", "ref": invitee_id, "amount": POINTS_PER_INVITE}])
    now_local = nyt._now_tashkent(now)
    done = (client.table("friend_invites")
            .update({"qualified_at": now_local.astimezone(timezone.utc).isoformat(),
                     "qualified_on": now_local.date().isoformat()})
            .eq("invitee_id", invitee_id).is_("qualified_at", "null").execute())
    return inviter if done.data else None


async def on_test_activity(context, user) -> None:
    """Called after a test is finished or created. Never breaks the test flow."""
    try:
        inviter = qualify_invite(db(), user.id)
        if inviter:
            logger.info(f"INVITE_QUALIFIED: {inviter} invited {user.id}")
            context.application.create_task(_tell_inviter(context.bot, inviter, user))
    except Exception as e:
        logger.error(f"INVITE_QUALIFY_FAILED: user {user.id}: {e}")


async def _tell_inviter(bot, inviter: str, user) -> None:
    try:
        lang = user_lang(inviter)
        name = plain_name({"first_name": user.first_name, "username": user.username})
        await safe_send(bot, inviter, tx(lang, "earned", name=esc(name), per=POINTS_PER_INVITE,
                                         points=get_points(db(), inviter)))
    except Exception as e:
        logger.error(f"INVITE_NOTICE_FAILED: inviter {inviter}: {e}")


def invited_count(client, user_id) -> int:
    res = (client.table("friend_invites").select("invitee_id", count="exact")
           .eq("inviter_id", str(user_id)).not_.is_("qualified_at", "null").limit(1).execute())
    return res.count or 0


# ---------------------------------------------------------------- points

def award(client, events: list) -> list:
    """Add ledger rows, skipping ones already there. Returns the rows really added."""
    if not events:
        return []
    return client.table("point_events").upsert(
        events, on_conflict="user_id,reason,ref", ignore_duplicates=True).execute().data or []


def get_points(client, user_id) -> int:
    rows = client.table("point_balances").select("balance").eq("user_id", str(user_id)).execute().data
    return int(rows[0]["balance"]) if rows else 0


# ---------------------------------------------------------------- marathon

def marathon_open(day: Optional[date] = None) -> bool:
    start, end = nyt._season_bounds()
    return start <= (day or nyt.tashkent_today()) <= end


def prize_for(place: int) -> int:
    return next((points for last, points in PRIZES if place <= last), 0)


def ranking(client, day: date, limit: int = PRIZE_PLACES) -> list:
    """Most invites first; on a tie, whoever got there earlier."""
    return (client.table("daily_invite_counts").select("inviter_id, invites, last_at")
            .eq("day", day.isoformat()).order("invites", desc=True).order("last_at").order("inviter_id")
            .limit(limit).execute().data or [])


def pay_day(client, day: date) -> list:
    """Pay one finished day. Safe to repeat. Returns [(user_id, place, amount)] newly paid."""
    places = {str(r["inviter_id"]): i for i, r in enumerate(ranking(client, day), start=1)}
    added = award(client, [{"user_id": uid, "reason": "marathon", "ref": day.isoformat(),
                            "amount": prize_for(place)} for uid, place in places.items()])
    return [(str(r["user_id"]), places[str(r["user_id"])], r["amount"]) for r in added]


async def pay_marathon(bot, client, now: Optional[datetime] = None) -> int:
    today = nyt.tashkent_today(now)
    paid = 0
    for back in range(PAYOUT_LOOKBACK_DAYS, 0, -1):
        day = today - timedelta(days=back)
        if not marathon_open(day):
            continue
        for uid, place, amount in pay_day(client, day):
            paid += 1
            if back == 1:  # the text says "yesterday"
                await safe_send(bot, uid, tx(user_lang(uid), "prize", place=place, amount=amount))
                await asyncio.sleep(SEND_DELAY)
    logger.info(f"MARATHON_PAID: {paid} prizes")
    return paid


# ---------------------------------------------------------------- screens

async def show_invite(update, context):
    """'Invite friends' button and /invite."""
    if update.callback_query:
        await update.callback_query.answer()
    uid = update.effective_user.id
    lang = user_lang(uid)
    link = start_link(context.bot.username, f"ref_{uid}")
    rows = [[InlineKeyboardButton(tx(lang, "btn_share"), url=share_url(link, tx(lang, "share")))]]
    if marathon_open():
        rows.append([InlineKeyboardButton(tx(lang, "btn_marathon"), callback_data="marathon")])
    if nyt.is_season():
        import friend_trees  # lazy: friend_trees.py imports this module
        rows.append([InlineKeyboardButton(friend_trees.tx(lang, "btn"), callback_data="trees_0")])
    rows.append([InlineKeyboardButton(tx(lang, "btn_back"), callback_data="back_to_menu")])
    try:
        text = tx(lang, "invite", per=POINTS_PER_INVITE, points=get_points(db(), uid),
                  total=invited_count(db(), uid), link=link)
    except Exception as e:
        logger.error(f"INVITE_SCREEN_FAILED: user {uid}: {e}")
        text = tx(lang, "error")
    await show_screen(update, context, text, InlineKeyboardMarkup(rows))


def marathon_text(client, user_id, lang: str, now: Optional[datetime] = None) -> str:
    now = nyt._now_tashkent(now)
    rows = ranking(client, now.date())
    top = rows[:10]
    names = names_for(client, [r["inviter_id"] for r in top])
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = [f"{medals.get(i, f'{i}.')} {esc(names[str(r['inviter_id'])])} — {r['invites']} 👥"
             for i, r in enumerate(top, start=1)] or [tx(lang, "empty")]

    me = next(((i, r["invites"]) for i, r in enumerate(rows, start=1) if str(r["inviter_id"]) == str(user_id)), None)
    if me:
        mine = tx(lang, "you", place=me[0], n=me[1])
    else:
        own = (client.table("daily_invite_counts").select("invites").eq("day", now.date().isoformat())
               .eq("inviter_id", str(user_id)).execute().data)
        mine = tx(lang, "you_outside", n=own[0]["invites"]) if own else tx(lang, "you_none")

    minutes = 24 * 60 - (now.hour * 60 + now.minute)
    return "\n\n".join([tx(lang, "title"), tx(lang, "today") + "\n" + "\n".join(lines), mine,
                        tx(lang, "left", h=minutes // 60, m=minutes % 60)])


async def show_marathon(update, context):
    """'Daily marathon' button and /marathon."""
    if update.callback_query:
        await update.callback_query.answer()
    uid = update.effective_user.id
    lang = user_lang(uid)
    rows = [[InlineKeyboardButton(tx(lang, "btn_invite"), callback_data="invite")]]
    if not marathon_open():
        text = tx(lang, "closed")
    else:
        rows.insert(0, [InlineKeyboardButton(tx(lang, "btn_refresh"), callback_data="marathon")])
        try:
            text = marathon_text(db(), uid, lang)
        except Exception as e:
            logger.error(f"MARATHON_SCREEN_FAILED: user {uid}: {e}")
            text = tx(lang, "error")
    rows.append([InlineKeyboardButton(tx(lang, "btn_back"), callback_data="back_to_menu")])
    await show_screen(update, context, text, InlineKeyboardMarkup(rows))
