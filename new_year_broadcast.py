"""
New Year tree broadcast: same interactive menu as friends_message.py
(send to all / one user / admin test / exit), sent as a photo (promo tree picture in the
user's language) with the New Year text as its caption.

Nothing is sent unless the operator runs this script and picks an option:
    python3 new_year_broadcast.py
Try option 3 (test message to admin) first.
"""
import asyncio

_SPECIAL = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']


def _esc(text: str) -> str:
    """Escape MarkdownV2 special characters (same rules as friends_message.escape_markdown_v2)."""
    for ch in _SPECIAL:
        text = text.replace(ch, f"\\{ch}")
    return text


_TEXTS = {
    "en": ("Hey {name}! 👋", "🎄 New Year's tree is here!",
           "Your friendship test is now your own New Year tree. Every friend who takes it becomes an "
           "ornament — the more they know you, the higher they hang. A perfect score puts them on the star ⭐",
           "👉 Tap /start, share your tree and see who reaches the top!"),
    "ru": ("Привет, {name}! 👋", "🎄 Новогодняя ёлка уже здесь!",
           "Твой тест на дружбу теперь — твоя новогодняя ёлка. Каждый друг, который его пройдёт, станет "
           "игрушкой: чем лучше он тебя знает, тем выше висит. Идеальный результат — на звезде ⭐",
           "👉 Нажми /start, поделись ёлкой и узнай, кто доберётся до вершины!"),
    "uz": ("Salom, {name}! 👋", "🎄 Yangi yil archasi keldi!",
           "Do'stlik testingiz endi sizning Yangi yil archangiz. Testni yechgan har bir do'st archaga "
           "o'yinchoq bo'lib osiladi: sizni qanchalik yaxshi bilsa, shunchalik yuqorida. 15/15 — yulduzda ⭐",
           "👉 /start ni bosing, archangizni ulashing va kim cho'qqiga chiqishini ko'ring!"),
}


def generate_new_year_message(name: str, language: str) -> str:
    """MarkdownV2 message for one user."""
    hello, headline, body, cta = _TEXTS.get(language) or _TEXTS["en"]
    return "\n\n".join([
        _esc(hello.format(name=name)),
        f"*{_esc(headline)}*",
        _esc(body),
        _esc(cta),
    ])


# ---------------------------------------------------------------- promo picture

_PROMO = {
    "uz": {"title": "Yangi yil archasi", "subtitle": "Kim sizni eng yaxshi biladi?",
           "badge": "YANGI", "line": "Do'stlaringiz archangizga chiqsin!"},
    "ru": {"title": "Новогодняя ёлка", "subtitle": "Кто знает тебя лучше всех?",
           "badge": "НОВИНКА", "line": "Пусть друзья заберутся на твою ёлку!"},
    "en": {"title": "New Year tree", "subtitle": "Who knows you best?",
           "badge": "NEW", "line": "Let your friends climb your tree!"},
}
# Example climbers drawn on the promo (not real users)
_EXAMPLE = [("star", 15), ("d", 13), ("j", 11), ("you", 9), ("s", 7), ("m", 4), ("a", 2)]
_EXAMPLE_NAMES = {
    "ru": ["Али", "Дилноза", "Жамшид", "Ты", "Сардор", "Мадина", "Азиза"],
    "latin": ["Ali", "Dilnoza", "Jamshid", "You", "Sardor", "Madina", "Aziza"],
}


def render_promo(lang: str):
    """1080x1350 JPEG for the broadcast, in the user's language."""
    from datetime import datetime, timezone
    from new_year_tree import Climber, render_tree, BOT_HANDLE

    texts = _PROMO.get(lang) or _PROMO["en"]
    names = _EXAMPLE_NAMES["ru" if lang == "ru" else "latin"]
    climbers = [Climber(user_id=uid, name=names[i], level=lvl,
                        reached_at=datetime(2026, 12, 15, i, tzinfo=timezone.utc))
                for i, (uid, lvl) in enumerate(_EXAMPLE)]
    return render_tree("", climbers, lang, viewer_id="you", title=texts["title"],
                       subtitle=texts["subtitle"], card_badge=texts["badge"], card_line=texts["line"],
                       footer=f"/start · {BOT_HANDLE}")


# ---------------------------------------------------------------- sending as a photo

_GREETINGS = {"uz": "Salom", "ru": "Привет"}
_FILE_IDS: dict = {}          # language -> Telegram file_id after the first upload
_UPLOAD_LOCKS: dict = {}


def language_of(message: str) -> str:
    for lang, greeting in _GREETINGS.items():
        if message.startswith(greeting):
            return lang
    return "en"


async def send_photo_safe(session, bot_token, chat_id, message):
    """Drop-in for friends_message.send_message_safe: photo + MarkdownV2 caption.
    Uploads each language's picture once, then reuses its file_id."""
    import aiohttp

    url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
    lang = language_of(message)
    lock = _UPLOAD_LOCKS.setdefault(lang, asyncio.Lock())
    try:
        if lang not in _FILE_IDS:
            async with lock:
                if lang not in _FILE_IDS:
                    form = aiohttp.FormData()
                    form.add_field("chat_id", str(chat_id))
                    form.add_field("caption", message)
                    form.add_field("parse_mode", "MarkdownV2")
                    form.add_field("photo", render_promo(lang).getvalue(),
                                   filename=f"new_year_{lang}.jpg", content_type="image/jpeg")
                    async with session.post(url, data=form) as response:
                        body = await response.json()
                        if response.status == 200 and body.get("ok"):
                            _FILE_IDS[lang] = body["result"]["photo"][-1]["file_id"]
                            return {"success": True, "chat_id": chat_id}
                        return {"success": False, "chat_id": chat_id, "error": str(body)}
        payload = {"chat_id": chat_id, "photo": _FILE_IDS[lang], "caption": message,
                   "parse_mode": "MarkdownV2"}
        async with session.post(url, json=payload) as response:
            if response.status == 200:
                return {"success": True, "chat_id": chat_id}
            return {"success": False, "chat_id": chat_id, "error": await response.text()}
    except Exception as e:
        return {"success": False, "chat_id": chat_id, "error": str(e)}


async def send_test_photo(user_id, language="en"):
    """Drop-in for friends_message.send_test_message (menu options 2 and 3)."""
    import aiohttp
    import friends_message as fm

    user = next((u for u in fm.fetch_users() if u["id"] == user_id), None)
    name, language = (user["name"], user["language"]) if user else ("Friend", language)
    async with aiohttp.ClientSession() as session:
        result = await send_photo_safe(session, fm.TOKEN_SIMPLE_FRIENDS, user_id,
                                       generate_new_year_message(name, language))
    print(("✅ Test photo sent to " if result["success"] else "❌ Failed: ") + str(result.get("error", user_id)))


if __name__ == "__main__":
    import friends_message as fm

    # Reuse its menu, batching and rate limits; swap in the New Year text and photo sending.
    fm.generate_message = generate_new_year_message
    fm.send_message_safe = send_photo_safe
    fm.send_test_message = send_test_photo
    asyncio.run(fm.main())
