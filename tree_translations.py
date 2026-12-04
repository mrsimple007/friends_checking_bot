"""
Texts for the New Year tree (uz / ru / en).

Keys drawn INTO the image (tree_title, tree_subtitle, level_badge, nudge_*, owner_card,
tree_empty, more_climbers, you) must not contain emoji: the font has none.
Caption/button texts may use emoji. tree_caption_title and passed_you are HTML captions:
callers must html.escape() the names they pass in.
"""

TREE_TEXTS = {
    "en": {
        "tree_title": "{name}'s New Year tree",
        "tree_subtitle": "Who knows me best? Can you reach the top?",
        "level_badge": "LEVEL {n} / 15",
        "nudge_above": "{name} is {k} levels above you!",
        "nudge_above_one": "{name} is just 1 level above you!",
        "nudge_star": "You reached the star!",
        "nudge_top": "You're the highest climber!",
        "owner_card": "{n} friends are climbing your tree",
        "tree_empty": "Be the first to climb!",
        "more_climbers": "+{m} more climbers",
        "you": "You",
        "btn_climb_again": "🔁 Climb again",
        "btn_create_tree": "🎄 Create my tree",
        "btn_share_tree": "📤 Share this tree",
        "btn_open_tree": "🎄 Open tree",
        "btn_my_tree": "🖼 Tree picture",
        "next_climb_tomorrow": "Next climb tomorrow 🌙",
        "retake_used": "You've already climbed today — come back tomorrow 🌙",
        "retake_not_allowed": "This tree isn't available.",
        "passed_you": "⚡ <b>{climber}</b> just climbed past you on {owner}'s tree!\n{climber}: {a} · You: {b}",
        "recreate_warning": "⚠️ This takes down your New Year tree and its {n} ornaments. Continue?",
        "btn_yes": "✅ Yes, remake",
        "btn_cancel": "❌ Cancel",
        "share_tree_text": "🎄 Climb this New Year tree! Who knows {name} best?",
        "tree_caption_title": "🎄 <b>{name}'s New Year tree</b>",
    },
    "uz": {
        "tree_title": "{name}ning Yangi yil archasi",
        "tree_subtitle": "Meni kim yaxshi biladi? Cho'qqiga chiqa olasizmi?",
        "level_badge": "POG'ONA {n} / 15",
        "nudge_above": "{name} sizdan {k} pog'ona yuqorida!",
        "nudge_above_one": "{name} sizdan atigi 1 pog'ona yuqorida!",
        "nudge_star": "Siz yulduzga yetdingiz!",
        "nudge_top": "Siz eng yuqoridasiz!",
        "owner_card": "Archangizga {n} ta do'st chiqmoqda",
        "tree_empty": "Birinchi bo'lib chiqing!",
        "more_climbers": "yana +{m} ishtirokchi",
        "you": "Siz",
        "btn_climb_again": "🔁 Yana chiqish",
        "btn_create_tree": "🎄 O'z archamni yaratish",
        "btn_share_tree": "📤 Archani ulashish",
        "btn_open_tree": "🎄 Archani ochish",
        "btn_my_tree": "🖼 Archa rasmi",
        "next_climb_tomorrow": "Keyingi urinish ertaga 🌙",
        "retake_used": "Bugun allaqachon chiqdingiz — ertaga qayting 🌙",
        "retake_not_allowed": "Bu archa mavjud emas.",
        "passed_you": "⚡ <b>{climber}</b> {owner}ning archasida sizdan o'zib ketdi!\n{climber}: {a} · Siz: {b}",
        "recreate_warning": "⚠️ Bu Yangi yil archangizni va undagi {n} ta o'yinchoqni o'chirib yuboradi. Davom etasizmi?",
        "btn_yes": "✅ Ha, qayta yaratish",
        "btn_cancel": "❌ Bekor qilish",
        "share_tree_text": "🎄 Bu Yangi yil archasiga chiqing! {name}ni kim yaxshi biladi?",
        "tree_caption_title": "🎄 <b>{name}ning Yangi yil archasi</b>",
    },
    "ru": {
        "tree_title": "Ёлка {name}",
        "tree_subtitle": "Кто знает меня лучше всех? Доберёшься до вершины?",
        "level_badge": "УРОВЕНЬ {n} / 15",
        "nudge_above": "До {name} осталось уровней: {k}",
        "nudge_above_one": "{name} всего на 1 уровень выше тебя!",
        "nudge_star": "Ты добрался до звезды!",
        "nudge_top": "Ты выше всех!",
        "owner_card": "На твою ёлку забираются друзей: {n}",
        "tree_empty": "Стань первым на ёлке!",
        "more_climbers": "и ещё +{m}",
        "you": "Ты",
        "btn_climb_again": "🔁 Забраться снова",
        "btn_create_tree": "🎄 Создать свою ёлку",
        "btn_share_tree": "📤 Поделиться ёлкой",
        "btn_open_tree": "🎄 Открыть ёлку",
        "btn_my_tree": "🖼 Картинка ёлки",
        "next_climb_tomorrow": "Следующая попытка завтра 🌙",
        "retake_used": "Сегодня ты уже забирался — возвращайся завтра 🌙",
        "retake_not_allowed": "Эта ёлка недоступна.",
        "passed_you": "⚡ <b>{climber}</b> обогнал(а) тебя на ёлке {owner}!\n{climber}: {a} · Ты: {b}",
        "recreate_warning": "⚠️ Это уберёт твою новогоднюю ёлку и все её игрушки ({n}). Продолжить?",
        "btn_yes": "✅ Да, пересоздать",
        "btn_cancel": "❌ Отмена",
        "share_tree_text": "🎄 Забирайся на эту новогоднюю ёлку! Кто знает {name} лучше всех?",
        "tree_caption_title": "🎄 <b>Ёлка {name}</b>",
    },
}


def t(lang: str, key: str, **kw) -> str:
    """Tree text in the user's language (falls back to English)."""
    table = TREE_TEXTS.get(lang) or TREE_TEXTS["en"]
    text = table.get(key) or TREE_TEXTS["en"][key]
    return text.format(**kw) if kw else text


# New Year versions of the owner's "share my test" text (share.py SHARE_TRANSLATIONS keys
# share_test_intro / share_test_text), used only during the season.
NY_SHARE = {
    "en": {
        "intro": "🎄 My New Year tree:",
        "text": "Climb my New Year tree! 🎄\n\nWho knows me best? Every right answer takes you one level higher — can you reach the star? ⭐",
    },
    "uz": {
        "intro": "🎄 Mening Yangi yil archam:",
        "text": "Mening Yangi yil archamga chiqing! 🎄\n\nMeni kim yaxshi biladi? Har bir to'g'ri javob sizni bir pog'ona yuqoriga olib chiqadi — yulduzga yeta olasizmi? ⭐",
    },
    "ru": {
        "intro": "🎄 Моя новогодняя ёлка:",
        "text": "Забирайся на мою новогоднюю ёлку! 🎄\n\nКто знает меня лучше всех? Каждый верный ответ — на уровень выше. Доберёшься до звезды? ⭐",
    },
}


def is_season() -> bool:
    from new_year_tree import is_season as _is_season
    return _is_season()


def test_share_texts(lang: str, base: dict) -> tuple:
    """(intro, text) for sharing the owner's test; New Year wording during the season."""
    if is_season():
        ny = NY_SHARE.get(lang) or NY_SHARE["en"]
        return ny["intro"], ny["text"]
    return base["share_test_intro"], base["share_test_text"]


# Existing bot buttons renamed during the season (translations.py keys -> New Year label)
NY_BUTTONS = {
    "uz": {"create_test": "🎄 Archangizni yarating", "my_tests": "🎄 Mening archam",
           "create_your_test": "🎄 O'z archamni yaratish", "share_test": "📤 Archani ulashish"},
    "ru": {"create_test": "🎄 Создать ёлку", "my_tests": "🎄 Моя ёлка",
           "create_your_test": "🎄 Создать свою ёлку", "share_test": "📤 Поделиться ёлкой"},
    "en": {"create_test": "🎄 Create your tree", "my_tests": "🎄 My tree",
           "create_your_test": "🎄 Create my tree", "share_test": "📤 Share my tree"},
}


def seasonal_button(lang: str, key: str):
    """New Year label for an existing button key, or None (out of season / not a renamed key)."""
    table = NY_BUTTONS.get(lang) or NY_BUTTONS["en"]
    if key not in table or not is_season():
        return None
    return table[key]
