"""Test themes. 'friends' is the original set in test_questions.py; the others live here.

Each question is one line per language: text | option | option | option | option.
Options must stay in the same order in every language: answers are stored by option number.
"""
from __future__ import annotations

DEFAULT = "friends"
LABELS = {
    "friends": {"uz": "👫 Do'stlar", "ru": "👫 Друзья", "en": "👫 Friends"},
    "love": {"uz": "💕 Sevgilim", "ru": "💕 Любовь", "en": "💕 Love"},
    "family": {"uz": "👨‍👩‍👧 Oila", "ru": "👨‍👩‍👧 Семья", "en": "👨‍👩‍👧 Family"},
    "work": {"uz": "💼 Hamkasb va kursdoshlar", "ru": "💼 Коллеги и однокурсники", "en": "💼 Work and study"},
}
PICK = {
    "uz": "🎯 <b>Test kim uchun?</b>\n\nMavzuni tanlang, savollar shunga mos bo'ladi.",
    "ru": "🎯 <b>Для кого тест?</b>\n\nВыберите тему, и вопросы будут подходящими.",
    "en": "🎯 <b>Who is the test for?</b>\n\nPick a theme and the questions will match it.",
}

_RAW = {
    "love": """
Menga mehrni eng ko'p nima his qildiradi? | 💬 Shirin so'zlar | 🤗 Quchoq | 🎁 Sovg'alar | 🛠 Amaliy yordam
Что больше всего даёт мне почувствовать любовь? | 💬 Тёплые слова | 🤗 Объятия | 🎁 Подарки | 🛠 Помощь делом
What makes me feel loved the most? | 💬 Kind words | 🤗 Hugs | 🎁 Gifts | 🛠 Practical help

Men uchun ideal uchrashuv qanday? | ☕ Kafe | 🎬 Kinoteatr | 🌙 Tungi sayr | 🏡 Uyda film
Какое свидание для меня идеальное? | ☕ Кафе | 🎬 Кинотеатр | 🌙 Ночная прогулка | 🏡 Фильм дома
What is my ideal date? | ☕ Café | 🎬 Cinema | 🌙 Night walk | 🏡 Movie at home

Odamda birinchi navbatda nimaga e'tibor beraman? | 👀 Ko'zlariga | 😊 Tabassumiga | 🎙 Ovoziga | 😂 Hazil tuyg'usiga
На что я сначала обращаю внимание в человеке? | 👀 Глаза | 😊 Улыбка | 🎙 Голос | 😂 Чувство юмора
What do I notice first in a person? | 👀 Eyes | 😊 Smile | 🎙 Voice | 😂 Sense of humour

Xafa bo'lsam, nima qilaman? | 🤐 Jim bo'lib qolaman | 🗣 Darrov aytaman | 😢 Yig'layman | 🙂 Bildirmayman
Что я делаю, когда обижаюсь? | 🤐 Молчу | 🗣 Говорю сразу | 😢 Плачу | 🙂 Не подаю виду
What do I do when I'm hurt? | 🤐 Go quiet | 🗣 Say it right away | 😢 Cry | 🙂 Hide it

Men uchun eng yaxshi syurpriz? | 💐 Gullar | ✈️ Sayohat | 💌 Qo'lda yozilgan xat | 🍽 Kechki ovqat
Лучший сюрприз для меня? | 💐 Цветы | ✈️ Поездка | 💌 Письмо от руки | 🍽 Ужин
What is the best surprise for me? | 💐 Flowers | ✈️ A trip | 💌 A handwritten letter | 🍽 A dinner

Urishib qolsak, birinchi bo'lib kim yarashadi? | 🙋 Men | 🫵 Sen | 🤝 Ikkalamiz | ⏳ O'z-o'zidan o'tib ketadi
Кто первым мирится после ссоры? | 🙋 Я | 🫵 Ты | 🤝 Мы оба | ⏳ Само проходит
Who makes up first after a quarrel? | 🙋 Me | 🫵 You | 🤝 Both of us | ⏳ It passes by itself

Qaysi xabar meni eng ko'p quvontiradi? | 🌅 «Xayrli tong» | 🥺 «Sog'indim» | 💭 «Kuning qanday o'tdi?» | 🚪 «Pastda kutyapman»
Какое сообщение радует меня больше всего? | 🌅 «Доброе утро» | 🥺 «Скучаю» | 💭 «Как прошёл день?» | 🚪 «Жду внизу»
Which message makes me happiest? | 🌅 “Good morning” | 🥺 “I miss you” | 💭 “How was your day?” | 🚪 “I'm outside”

Munosabatda men uchun eng muhimi nima? | 🔐 Ishonch | 🙏 Hurmat | 🔥 Ehtiros | 🫂 Do'stlik
Что для меня главное в отношениях? | 🔐 Доверие | 🙏 Уважение | 🔥 Страсть | 🫂 Дружба
What matters most to me in a relationship? | 🔐 Trust | 🙏 Respect | 🔥 Passion | 🫂 Friendship

Meni eng ko'p nima jahlimni chiqaradi? | 📵 Kech javob yozish | ⏰ Kechikish | 😒 Rashk | 📱 Telefonga berilib ketish
Что раздражает меня сильнее всего? | 📵 Поздние ответы | ⏰ Опоздания | 😒 Ревность | 📱 Вечно в телефоне
What annoys me the most? | 📵 Late replies | ⏰ Being late | 😒 Jealousy | 📱 Always on the phone

Birga qayerga borishni orzu qilaman? | 🏖 Dengizga | 🏔 Tog'larga | 🗼 Parijga | 🕌 Istanbulga
Куда я мечтаю поехать вместе? | 🏖 На море | 🏔 В горы | 🗼 В Париж | 🕌 В Стамбул
Where do I dream of going together? | 🏖 The sea | 🏔 The mountains | 🗼 Paris | 🕌 Istanbul

Men qanchalik rashkchiman? | 😇 Umuman | 🙂 Ozgina | 😤 Ancha | 🌋 Juda
Насколько я ревную? | 😇 Совсем нет | 🙂 Немного | 😤 Заметно | 🌋 Очень сильно
How jealous am I? | 😇 Not at all | 🙂 A little | 😤 Quite a bit | 🌋 Very

Birga o'tadigan eng zo'r oqshom? | 🍳 Birga ovqat pishirish | 📺 Serial ko'rish | 🚶 Sayr qilish | 💬 Tong otguncha suhbat
Лучший вечер вдвоём? | 🍳 Готовить вместе | 📺 Смотреть сериал | 🚶 Гулять | 💬 Говорить до утра
What is the best evening together? | 🍳 Cooking together | 📺 Watching a series | 🚶 Taking a walk | 💬 Talking till dawn

Men uchun eng shirin xotira? | 👋 Ilk tanishuv | 🌹 Birinchi uchrashuv | 🧳 Birinchi sayohat | 🎁 Birinchi sovg'a
Моё самое тёплое воспоминание? | 👋 Знакомство | 🌹 Первое свидание | 🧳 Первая поездка | 🎁 Первый подарок
What is my sweetest memory? | 👋 How we met | 🌹 The first date | 🧳 The first trip | 🎁 The first gift

Menga qanday murojaat qilishing yoqadi? | 🏷 Ismim bilan | 💗 «Azizim» | 🤪 Kulgili laqab bilan | ❤️ «Sevgilim»
Какое обращение мне нравится? | 🏷 По имени | 💗 «Солнышко» | 🤪 Смешное прозвище | ❤️ «Любовь моя»
What do I like to be called? | 🏷 My name | 💗 “Dear” | 🤪 A funny nickname | ❤️ “My love”

Yangi yilga nima istayman? | 🌸 Atir | ⌚ Taqinchoq yoki soat | 🎧 Gadjet | 🫶 Birga o'tkazilgan vaqt
Что я хочу на Новый год? | 🌸 Духи | ⌚ Украшение или часы | 🎧 Гаджет | 🫶 Время вместе
What do I want for New Year? | 🌸 Perfume | ⌚ Jewellery or a watch | 🎧 A gadget | 🫶 Time together
""",
    "family": """
Uydagi eng sevimli taomim? | 🍚 Osh | 🥟 Manti | 🥐 Somsa | 🍲 Sho'rva
Моё любимое домашнее блюдо? | 🍚 Плов | 🥟 Манты | 🥐 Самса | 🍲 Шурпа
What is my favourite home dish? | 🍚 Plov | 🥟 Manti | 🥐 Somsa | 🍲 Soup

Qaysi uy ishini yoqtirmayman? | 🍽 Idish yuvish | 🧹 Uy yig'ishtirish | 👕 Dazmol qilish | 🗑 Axlat chiqarish
Какое домашнее дело я не люблю? | 🍽 Мыть посуду | 🧹 Убираться | 👕 Гладить | 🗑 Выносить мусор
Which chore do I dislike? | 🍽 Washing dishes | 🧹 Cleaning | 👕 Ironing | 🗑 Taking out the trash

Sirimni birinchi kimga aytaman? | 👩 Onamga | 👨 Otamga | 🧑‍🤝‍🧑 Aka-uka yoki opa-singlimga | 🤫 Hech kimga
Кому я первым делом доверяю секреты? | 👩 Маме | 👨 Папе | 🧑‍🤝‍🧑 Брату или сестре | 🤫 Никому
Who do I tell my secrets to first? | 👩 Mum | 👨 Dad | 🧑‍🤝‍🧑 My brother or sister | 🤫 Nobody

Dam olish kuni soat nechada uyg'onaman? | 🌅 7 dan oldin | ☀️ 7–9 da | 🕙 9–11 da | 😴 11 dan keyin
Во сколько я просыпаюсь в выходной? | 🌅 До 7 | ☀️ В 7–9 | 🕙 В 9–11 | 😴 После 11
When do I wake up on a day off? | 🌅 Before 7 | ☀️ 7–9 | 🕙 9–11 | 😴 After 11

Bolaligimda qanday edim? | 😌 Yuvosh | 😈 Sho'x | 🧐 Qiziquvchan | 😭 Yig'loqi
Каким ребёнком меня помнят? | 😌 Тихим | 😈 Шаловливым | 🧐 Любопытным | 😭 Плаксивым
What was I like as a child? | 😌 Quiet | 😈 Naughty | 🧐 Curious | 😭 A crybaby

Eng sevimli oilaviy bayramim? | 🎄 Yangi yil | 🌷 Navro'z | 🌙 Hayit | 🎂 Tug'ilgan kun
Мой любимый семейный праздник? | 🎄 Новый год | 🌷 Навруз | 🌙 Хайит | 🎂 День рождения
What is my favourite family holiday? | 🎄 New Year | 🌷 Navruz | 🌙 Eid | 🎂 Birthdays

Telefonda eng ko'p nima qilaman? | 📱 Ijtimoiy tarmoqlar | 🎮 O'yinlar | ▶️ Video ko'rish | 💬 Yozishish
Что я чаще всего делаю в телефоне? | 📱 Соцсети | 🎮 Игры | ▶️ Видео | 💬 Переписка
What do I do most on my phone? | 📱 Social media | 🎮 Games | ▶️ Videos | 💬 Chatting

Oila yig'ilganda men kimman? | 😂 Hazilkash | 👩‍🍳 Oshxona yordamchisi | 👂 Tinglovchi | 📋 Tashkilotchi
Кто я на семейных встречах? | 😂 Главный юморист | 👩‍🍳 Помощь на кухне | 👂 Слушатель | 📋 Организатор
Who am I at family gatherings? | 😂 The joker | 👩‍🍳 The kitchen helper | 👂 The listener | 📋 The organiser

Bolaligimda kim bo'lmoqchi edim? | 🩺 Shifokor | 👩‍🏫 O'qituvchi | ✈️ Uchuvchi | 🏅 Sportchi
О какой профессии я мечтал(а) в детстве? | 🩺 Врач | 👩‍🏫 Учитель | ✈️ Пилот | 🏅 Спортсмен
What did I want to be as a child? | 🩺 A doctor | 👩‍🏫 A teacher | ✈️ A pilot | 🏅 An athlete

Meni nima tinchlantiradi? | 😴 Uyqu | 🍵 Choy | 🎵 Musiqa | 🚶 Sayr
Что меня успокаивает? | 😴 Сон | 🍵 Чай | 🎵 Музыка | 🚶 Прогулка
What calms me down? | 😴 Sleep | 🍵 Tea | 🎵 Music | 🚶 A walk

Katta pulim bo'lsa, birinchi nima olaman? | 🏠 Uy | 🚗 Mashina | 🌍 Sayohat | 🎁 Ota-onamga sovg'a
На что я первым делом потрачу большие деньги? | 🏠 Дом | 🚗 Машина | 🌍 Путешествие | 🎁 Подарок родителям
What would I buy first with a lot of money? | 🏠 A house | 🚗 A car | 🌍 A trip | 🎁 A gift for my parents

Nimadan qo'rqaman? | 🌑 Qorong'ulikdan | 🕷 Hasharotlardan | 🧗 Balandlikdan | 🚪 Yolg'izlikdan
Чего я боюсь? | 🌑 Темноты | 🕷 Насекомых | 🧗 Высоты | 🚪 Одиночества
What am I afraid of? | 🌑 The dark | 🕷 Insects | 🧗 Heights | 🚪 Being alone

Nimani doim yo'qotib qo'yaman? | 🔑 Kalitni | 📱 Telefonni | 🧦 Paypoqni | 💸 Pulni
Что я вечно теряю? | 🔑 Ключи | 📱 Телефон | 🧦 Носки | 💸 Деньги
What do I always lose? | 🔑 Keys | 📱 My phone | 🧦 Socks | 💸 Money

Oilamda eng ko'p nimani qadrlayman? | 🤲 Qo'llab-quvvatlashni | 🧠 Maslahatni | 😂 Hazilni | 🕊 Erkinlikni
Что я больше всего ценю в семье? | 🤲 Поддержку | 🧠 Советы | 😂 Шутки | 🕊 Свободу
What do I value most in my family? | 🤲 Support | 🧠 Advice | 😂 Jokes | 🕊 Freedom

Oila bilan eng yaxshi dam olish? | 🏞 Tabiatga chiqish | 🚪 Qarindoshlarnikiga borish | 🎬 Uyda kino | 🍽 Restoran
Лучший выходной с семьёй? | 🏞 На природе | 🚪 В гостях у родных | 🎬 Кино дома | 🍽 В ресторане
What is the best family weekend? | 🏞 Out in nature | 🚪 Visiting relatives | 🎬 A movie at home | 🍽 A restaurant
""",
    "work": """
Qachon eng samarali ishlayman? | 🌅 Erta tongda | ☀️ Tushgacha | 🌤 Tushdan keyin | 🌙 Kechasi
Когда у меня лучше всего идёт работа? | 🌅 Рано утром | ☀️ До обеда | 🌤 После обеда | 🌙 Поздно вечером
When do I work best? | 🌅 Early morning | ☀️ Before lunch | 🌤 After lunch | 🌙 Late at night

Kelgach, birinchi nima qilaman? | ☕ Choy yoki kofe ichaman | 📩 Xabarlarni ko'raman | 💬 Gaplashaman | 🚀 Darrov ishga kirishaman
Что я делаю первым делом, когда прихожу? | ☕ Пью чай или кофе | 📩 Смотрю сообщения | 💬 Болтаю | 🚀 Сразу за дело
What do I do first when I arrive? | ☕ Have tea or coffee | 📩 Check messages | 💬 Chat | 🚀 Start right away

Topshiriqni qachon tugataman? | 🏎 Muddatidan oldin | ✅ O'z vaqtida | 🔥 Oxirgi daqiqada | 🙈 Kechikib
Когда я сдаю задания? | 🏎 Раньше срока | ✅ Вовремя | 🔥 В последнюю минуту | 🙈 С опозданием
When do I finish my tasks? | 🏎 Ahead of time | ✅ On time | 🔥 At the last minute | 🙈 Late

Meni eng ko'p nima bezovta qiladi? | 🥱 Uzoq yig'ilishlar | 🔊 Shovqin | 🌀 Noaniq vazifalar | ⏰ Kechikuvchilar
Что мешает мне сильнее всего? | 🥱 Долгие собрания | 🔊 Шум | 🌀 Непонятные задачи | ⏰ Опоздания других
What bothers me the most? | 🥱 Long meetings | 🔊 Noise | 🌀 Unclear tasks | ⏰ People being late

Odatda qanday tushlik qilaman? | 🍱 Uydan olib kelaman | 🍛 Oshxonada | ☕ Kafeda | 🚫 Tushlik qilmayman
Как я обычно обедаю? | 🍱 Еда из дома | 🍛 В столовой | ☕ В кафе | 🚫 Не обедаю
What do I usually do for lunch? | 🍱 Food from home | 🍛 The canteen | ☕ A café | 🚫 Skip it

Jamoada men kimman? | 👑 Yetakchi | 💡 G'oya beruvchi | 🛠 Bajaruvchi | 🕊 Yarashtiruvchi
Кто я в команде? | 👑 Лидер | 💡 Генератор идей | 🛠 Исполнитель | 🕊 Миротворец
Who am I in the team? | 👑 The leader | 💡 The ideas person | 🛠 The doer | 🕊 The peacemaker

Menga nima ko'proq kuch beradi? | 💰 Pul | 👏 Maqtov | 🤩 Qiziqish | 📈 O'sish
Что меня больше мотивирует? | 💰 Деньги | 👏 Похвала | 🤩 Интерес | 📈 Рост
What motivates me more? | 💰 Money | 👏 Praise | 🤩 Interest | 📈 Growth

Stressda nima qilaman? | 😂 Hazillashaman | 🤐 Jim bo'laman | 🍵 Tanaffus qilaman | 💪 Ko'proq ishlayman
Что я делаю при стрессе? | 😂 Шучу | 🤐 Молчу | 🍵 Делаю перерыв | 💪 Работаю ещё больше
What do I do under stress? | 😂 Joke | 🤐 Go quiet | 🍵 Take a break | 💪 Work even more

Haftaning qaysi kunini yoqtiraman? | 1️⃣ Dushanba | 3️⃣ Chorshanba | 5️⃣ Juma | 7️⃣ Yakshanba
Мой любимый день недели? | 1️⃣ Понедельник | 3️⃣ Среда | 5️⃣ Пятница | 7️⃣ Воскресенье
What is my favourite day of the week? | 1️⃣ Monday | 3️⃣ Wednesday | 5️⃣ Friday | 7️⃣ Sunday

Nimani orzu qilaman? | 🏢 O'z biznesimni | 🪑 Rahbar bo'lishni | 🏝 Masofadan ishlashni | 🔄 Boshqa kasbni
О чём я мечтаю? | 🏢 Свой бизнес | 🪑 Стать начальником | 🏝 Работать удалённо | 🔄 Сменить профессию
What do I dream of? | 🏢 My own business | 🪑 Being the boss | 🏝 Working remotely | 🔄 A new profession

Qanday gaplashishni afzal ko'raman? | ⌨️ Yozishib | 📞 Qo'ng'iroq qilib | 🧑‍🤝‍🧑 Yuzma-yuz | 🎙 Ovozli xabar bilan
Как мне удобнее общаться? | ⌨️ Перепиской | 📞 По телефону | 🧑‍🤝‍🧑 Лично | 🎙 Голосовыми
How do I prefer to talk? | ⌨️ Texting | 📞 Calling | 🧑‍🤝‍🧑 In person | 🎙 Voice messages

Stolimda nima bor? | 📐 Mukammal tartib | 🎨 Ijodiy tartibsizlik | 🍪 Shirinliklar | 💻 Faqat eng keraklisi
Что у меня на столе? | 📐 Идеальный порядок | 🎨 Творческий беспорядок | 🍪 Вкусняшки | 💻 Только самое нужное
What is on my desk? | 📐 Perfect order | 🎨 Creative mess | 🍪 Snacks | 💻 Only the essentials

Tanqidni qanday qabul qilaman? | 😌 Xotirjam | 😔 Xafa bo'laman | ⚔️ Bahslashaman | 🔧 Darrov tuzataman
Как я принимаю критику? | 😌 Спокойно | 😔 Расстраиваюсь | ⚔️ Спорю | 🔧 Сразу исправляю
How do I take criticism? | 😌 Calmly | 😔 I get upset | ⚔️ I argue | 🔧 I fix it at once

Ish yoki darsdan keyin nima qilaman? | 🏠 Uyga ketaman | 🏋️ Sport bilan shug'ullanaman | 👫 Do'stlar bilan ko'rishaman | 📚 Yana o'qiyman
Что я делаю после работы или учёбы? | 🏠 Еду домой | 🏋️ Занимаюсь спортом | 👫 Встречаюсь с друзьями | 📚 Учусь дальше
What do I do after work or class? | 🏠 Go home | 🏋️ Do sport | 👫 Meet friends | 📚 Study more

Mendan ko'proq nima so'rashadi? | 🧠 Maslahat | 💻 Texnik yordam | 😂 Kayfiyatni ko'tarish | 📝 Topshiriqda yordam
За чем ко мне чаще обращаются? | 🧠 За советом | 💻 За помощью с техникой | 😂 За хорошим настроением | 📝 За помощью с заданием
What do people come to me for? | 🧠 Advice | 💻 Tech help | 😂 A good laugh | 📝 Help with a task
""",
}


def _parse(raw: str) -> dict:
    out = {"uz": [], "ru": [], "en": []}
    for block in raw.strip().split("\n\n"):
        for lang, line in zip(("uz", "ru", "en"), block.split("\n")):
            text, *options = [p.strip() for p in line.split(" | ")]
            out[lang].append({"text": text, "options": options})
    return out


QUESTIONS = {theme: _parse(raw) for theme, raw in _RAW.items()}


def theme_of(row) -> str:
    """Theme of a tests row. Old rows, and a database without the column, are 'friends'."""
    theme = (row or {}).get("theme")
    return theme if theme in LABELS else DEFAULT


def label(theme: str, lang: str) -> str:
    names = LABELS.get(theme) or LABELS[DEFAULT]
    return names.get(lang) or names["en"]


def questions_for(theme: str, lang: str) -> list:
    if theme in QUESTIONS:
        return QUESTIONS[theme].get(lang) or QUESTIONS[theme]["en"]
    from test_questions import get_questions
    return get_questions(lang)


def picker(lang: str, back_label: str):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    rows = [[InlineKeyboardButton(label(t, lang), callback_data=f"theme_{t}")] for t in LABELS]
    return InlineKeyboardMarkup(rows + [[InlineKeyboardButton(back_label, callback_data="back_to_menu")]])
