"""
Announcement of the December 2026 features: letters, gifts, themed tests, marathon, friends' answers.
Photo (assets/release_promo/<lang>.jpg) with the text as its caption, in each user's language.

Nothing is sent unless the operator runs this script and picks an option:
    python3 release_broadcast.py
Try option 3 (test message to admin) first, once per language.
Pictures are built by tools/build_release_promo.py.
"""
import asyncio
import io
import os

import new_year_broadcast as nyb
from new_year_broadcast import _esc

PROMO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "release_promo")
PAGE = 1000  # Supabase returns at most 1000 rows per request

# greeting, headline, main text, "also new" title, list, call to action
_TEXTS = {
    "uz": ("Salom, {name}! 👋",
           "🎉 Botimizda katta yangiliklar! Yangi yil shukuhi davom etadi! 🎄✨",
           "💌 Do'stlaringizga maktub yozing va ularni 1-yanvarda xursand qiling! Maktubingiz roppa-rosa Yangi yil "
           "kirganda, soat 00:00 da ochiladi. Ungacha do'stingiz kim yozganini faqat ishoralardan taxmin qiladi 👀",
           "Bu hali hammasi emas:",
           ["💕 Sevgilingiz, oilangiz va hamkasblaringiz uchun yangi testlar",
            "🎁 Do'stingizning archasi tagiga sovg'a qo'ying: konfetdan olmosgacha!",
            "🏃 Kunlik marafon: do'stlaringizni taklif qiling, kuniga 50 ballgacha yuting va ularni sovg'alarga almashtiring",
            "🔎 Do'stlaringiz testingizga qanday javob berganini ko'ring (yangi yechilgan testlarda)"],
           "✍️ /friends: do'stingizning archasini oching va unga maktub yozing\n"
           "📬 /letters: havolangizni ulashing, sizga ham maktub yozishsin\n\n"
           "⏳ Maktublar 31-dekabrgacha qabul qilinadi. Birinchi maktubingiz kimga bo'ladi?"),
    "ru": ("Привет, {name}! 👋",
           "🎉 В нашем боте большие новости! Новогоднее настроение продолжается! 🎄✨",
           "💌 Напиши друзьям письма и порадуй их 1 января! Письмо откроется ровно в новогоднюю полночь, в 00:00 "
           "по Ташкенту. А до этого друг будет гадать по подсказкам, кто же его написал 👀",
           "И это ещё не всё:",
           ["💕 Новые тесты для любимого человека, семьи и коллег",
            "🎁 Положи подарок под ёлку друга: от конфеты до бриллианта!",
            "🏃 Марафон дня: приглашай друзей, выигрывай до 50 баллов в день и меняй их на подарки",
            "🔎 Смотри, как друзья ответили на твой тест (в новых прохождениях)"],
           "✍️ /friends: открой ёлку друга и напиши ему письмо\n"
           "📬 /letters: поделись ссылкой, чтобы написали и тебе\n\n"
           "⏳ Письма принимаются до 31 декабря. Кому будет твоё первое?"),
    "en": ("Hey {name}! 👋",
           "🎉 Big news in our bot! The New Year magic goes on! 🎄✨",
           "💌 Write letters to your friends and make them smile on January 1! Your letter opens right at New Year, "
           "at 00:00 Tashkent time. Until then your friend has only hints to guess who wrote it 👀",
           "And there's more:",
           ["💕 New tests for your partner, your family and your colleagues",
            "🎁 Put a gift under a friend's tree: from a candy to a diamond!",
            "🏃 Daily marathon: invite friends, win up to 50 points a day and swap them for gifts",
            "🔎 See how friends answered your test (for tests taken from now on)"],
           "✍️ /friends: open a friend's tree and write them a letter\n"
           "📬 /letters: share your link so friends write to you too\n\n"
           "⏳ Letters are accepted until December 31. Who gets your first one?"),
}


def generate_release_message(name: str, language: str) -> str:
    """MarkdownV2 caption for one user."""
    hello, headline, body, also, items, cta = _TEXTS.get(language) or _TEXTS["en"]
    return "\n\n".join([_esc(hello.format(name=name[:40])), f"*{_esc(headline)}*", _esc(body),
                        f"*{_esc(also)}*\n" + "\n".join(_esc(i) for i in items), _esc(cta)])


def load_promo(lang: str) -> io.BytesIO:
    with open(os.path.join(PROMO_DIR, f"{lang}.jpg"), "rb") as f:
        return io.BytesIO(f.read())


def retry_after(error) -> int:
    """Seconds Telegram asks us to wait (0 if this is another kind of error)."""
    import re
    found = re.search(r"retry_after\D+(\d+)|retry after (\d+)", str(error))
    return int(found.group(1) or found.group(2)) if found else 0


_send_photo = nyb.send_photo_safe


async def send_release(session, bot_token, chat_id, message):
    """Send, and wait and try again when Telegram says we are too fast."""
    result = {}
    for _ in range(3):
        result = await _send_photo(session, bot_token, chat_id, message)
        wait = 0 if result["success"] else retry_after(result.get("error"))
        if not wait:
            break
        await asyncio.sleep(wait + 1)
    return result


def fetch_all_users(client) -> list:
    """Every user. friends_message.fetch_users stops at the first 1000."""
    users, start = [], 0
    while True:
        rows = (client.table("friends_users").select("telegram_id,first_name,language")
                .order("telegram_id").range(start, start + PAGE - 1).execute().data or [])
        users += [{"id": r["telegram_id"], "name": r["first_name"] or "Friend", "language": r["language"] or "en"}
                  for r in rows]
        if len(rows) < PAGE:
            return users
        start += PAGE


def not_ready(client) -> str:
    """Why the announcement must not go out yet ('' if everything is ready)."""
    import letters
    if not letters.can_write():
        return "Letters can't be written any more, so this announcement is out of date."
    for table in ("friend_invites", "point_events", "new_year_letters", "test_taker_answers", "new_year_gifts"):
        try:
            client.table(table).select("*").limit(1).execute()
        except Exception as e:
            return f"Table {table} is missing: run the migrations first. ({e})"
    try:
        client.table("tests").select("theme").limit(1).execute()
    except Exception as e:
        return f"tests.theme is missing: run the gifts_themes migration first. ({e})"
    return ""


if __name__ == "__main__":
    import friends_message as fm

    problem = not_ready(fm.supabase)
    if problem:
        raise SystemExit("❌ Not sending. " + problem)

    nyb.render_promo = load_promo
    nyb.generate_new_year_message = generate_release_message  # used by send_test_photo
    fm.fetch_users = lambda: fetch_all_users(fm.supabase)
    fm.generate_message = generate_release_message
    fm.send_message_safe = send_release
    fm.send_test_message = nyb.send_test_photo
    fm.BATCH_SIZE, fm.DELAY = 25, 1.0  # Telegram allows about 30 messages a second
    asyncio.run(fm.main())
