"""
New Year tree broadcast: same interactive menu as friends_message.py
(send to all / one user / admin test / exit), with the New Year text.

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


if __name__ == "__main__":
    import friends_message as fm

    fm.generate_message = generate_new_year_message  # reuse its menu, batching and rate limits
    asyncio.run(fm.main())
