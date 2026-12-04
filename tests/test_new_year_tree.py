from datetime import datetime

import new_year_tree as nyt
from new_year_tree import (
    TASHKENT, is_season, level_from_correct, level_from_score, display_name,
)


def test_is_season_bounds(monkeypatch):
    monkeypatch.delenv("NEW_YEAR_START", raising=False)
    monkeypatch.delenv("NEW_YEAR_END", raising=False)
    assert is_season(datetime(2026, 12, 15, 0, 1, tzinfo=TASHKENT))
    assert is_season(datetime(2027, 1, 7, 23, 59, tzinfo=TASHKENT))
    assert not is_season(datetime(2026, 12, 14, 23, 59, tzinfo=TASHKENT))
    assert not is_season(datetime(2027, 1, 8, 0, 0, tzinfo=TASHKENT))


def test_is_season_env_override(monkeypatch):
    monkeypatch.setenv("NEW_YEAR_START", "2026-12-04")
    monkeypatch.setenv("NEW_YEAR_END", "2026-12-05")
    assert is_season(datetime(2026, 12, 4, 12, 0, tzinfo=TASHKENT))
    assert not is_season(datetime(2026, 12, 15, 12, 0, tzinfo=TASHKENT))


def test_is_season_uses_tashkent_time(monkeypatch):
    monkeypatch.delenv("NEW_YEAR_START", raising=False)
    monkeypatch.delenv("NEW_YEAR_END", raising=False)
    from datetime import timezone
    # 2026-12-14 19:30 UTC == 2026-12-15 00:30 Tashkent
    assert is_season(datetime(2026, 12, 14, 19, 30, tzinfo=timezone.utc))


def test_level_from_score():
    assert [level_from_score(s) for s in (0, 6, 46, 93, 100)] == [0, 1, 7, 14, 15]


def test_level_from_correct_clamps():
    assert level_from_correct(-1) == 0
    assert level_from_correct(20) == 15
    assert level_from_correct(9) == 9


def test_display_name_strips_emoji_and_truncates():
    assert display_name("🎄🎄", None) == "Friend"
    assert display_name("", "ali_k") == "@ali_k"
    assert display_name(None, None) == "Friend"
    assert display_name("Александрина-Мария", None) == "Александрина…"
    assert display_name("Ali 🔥", None) == "Ali"
    assert display_name("👨‍👩‍👧 Sevinch", None) == "Sevinch"


# ---------------------------------------------------------------- Task 2: storage
from datetime import timezone

from tests.fakes import FakeSupabase
from new_year_tree import (
    Climber, get_tree_climbers, record_attempt, can_retake_today, claim_pass_notice,
)

TEST_ID = "11111111-1111-1111-1111-111111111111"


def _db(climbs=None, results=None):
    return FakeSupabase({
        "tests": [{"id": TEST_ID, "user_id": "100"}],
        "friends_users": [
            {"telegram_id": "100", "first_name": "Sevinch", "username": "sev"},
            {"telegram_id": "1", "first_name": "Ali", "username": None},
            {"telegram_id": "2", "first_name": "Jamshid 🔥", "username": "jam"},
            {"telegram_id": "3", "first_name": "", "username": None},
        ],
        "test_results": results or [],
        "new_year_tree_climbs": climbs or [],
    })


def test_get_tree_climbers_merges_legacy_and_climbs():
    db = _db(
        results=[
            {"test_id": TEST_ID, "user_id": "1", "score": 60, "created_at": "2026-12-01T10:00:00+00:00"},
            {"test_id": TEST_ID, "user_id": "2", "score": 40, "created_at": "2026-12-02T10:00:00+00:00"},
            {"test_id": TEST_ID, "user_id": "100", "score": 100, "created_at": "2026-12-02T10:00:00+00:00"},
        ],
        climbs=[{"test_id": TEST_ID, "user_id": "2", "best_level": 11,
                 "best_reached_at": "2026-12-16T10:00:00+00:00", "attempts": 2}],
    )
    got = {c.user_id: c for c in get_tree_climbers(db, TEST_ID)}
    assert set(got) == {"1", "2"}  # owner excluded
    assert got["1"].level == 9 and got["1"].name == "Ali"
    assert got["1"].reached_at == datetime(2026, 12, 1, 10, tzinfo=timezone.utc)
    assert got["2"].level == 11 and got["2"].name == "Jamshid"
    assert got["2"].reached_at == datetime(2026, 12, 16, 10, tzinfo=timezone.utc)


def test_get_tree_climbers_empty():
    assert get_tree_climbers(_db(), TEST_ID) == []


NOW = datetime(2026, 12, 20, 12, 0, tzinfo=TASHKENT)


def test_record_attempt_first_ever_returns_minus_one():
    db = _db()
    assert record_attempt(db, TEST_ID, "1", 7, is_retake=False, now=NOW) == (-1, 7)
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_level"] == 7 and row["attempts"] == 1 and row["last_retake_on"] is None


def test_record_attempt_legacy_row_counts_as_old_best():
    db = _db(results=[{"test_id": TEST_ID, "user_id": "1", "score": 60,
                       "created_at": "2026-12-01T10:00:00+00:00"}])
    assert record_attempt(db, TEST_ID, "1", 5, is_retake=True, now=NOW) == (9, 9)
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_reached_at"] == "2026-12-01T10:00:00+00:00"
    assert row["last_retake_on"] == "2026-12-20"


def test_record_attempt_keeps_best_and_reached_at():
    db = _db()
    record_attempt(db, TEST_ID, "1", 12, is_retake=False, now=NOW)
    first_reached = db.tables["new_year_tree_climbs"][0]["best_reached_at"]
    assert record_attempt(db, TEST_ID, "1", 8, is_retake=True, now=NOW) == (12, 12)
    assert db.tables["new_year_tree_climbs"][0]["best_reached_at"] == first_reached
    later = datetime(2026, 12, 21, 12, 0, tzinfo=TASHKENT)
    assert record_attempt(db, TEST_ID, "1", 13, is_retake=True, now=later) == (12, 13)
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_reached_at"] != first_reached and row["attempts"] == 3


def test_can_retake_once_per_day():
    db = _db()
    assert can_retake_today(db, TEST_ID, "1", now=NOW)
    record_attempt(db, TEST_ID, "1", 5, is_retake=False, now=NOW)
    assert can_retake_today(db, TEST_ID, "1", now=NOW)  # first attempt is not a retake
    record_attempt(db, TEST_ID, "1", 6, is_retake=True, now=NOW)
    assert not can_retake_today(db, TEST_ID, "1", now=NOW)


def test_can_retake_uses_tashkent_day():
    db = _db(climbs=[{"test_id": TEST_ID, "user_id": "1", "best_level": 5,
                      "best_reached_at": "2026-12-20T05:00:00+00:00", "attempts": 2,
                      "last_retake_on": "2026-12-20"}])
    # 19:30 UTC on Dec 20 == 00:30 Dec 21 in Tashkent -> new day
    assert can_retake_today(db, TEST_ID, "1", now=datetime(2026, 12, 20, 19, 30, tzinfo=timezone.utc))
    assert not can_retake_today(db, TEST_ID, "1", now=datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc))


def test_claim_pass_notice_once_per_day():
    db = _db()
    c = Climber(user_id="1", name="Ali", level=9, reached_at=datetime(2026, 12, 1, tzinfo=timezone.utc))
    assert claim_pass_notice(db, TEST_ID, c, now=NOW) is True
    row = db.tables["new_year_tree_climbs"][0]
    assert row["best_level"] == 9 and row["last_passed_notice_on"] == "2026-12-20"
    assert claim_pass_notice(db, TEST_ID, c, now=NOW) is False
    assert claim_pass_notice(db, TEST_ID, c, now=datetime(2026, 12, 21, 9, tzinfo=TASHKENT)) is True


# ---------------------------------------------------------------- Task 5: texts
import string

import tree_translations

REQUIRED_KEYS = {
    "tree_title", "tree_subtitle", "level_badge", "nudge_above", "nudge_above_one", "nudge_star",
    "nudge_top", "owner_card", "tree_empty", "more_climbers", "you", "btn_climb_again",
    "btn_create_tree", "btn_share_tree", "btn_open_tree", "btn_my_tree", "next_climb_tomorrow",
    "retake_used", "retake_not_allowed", "passed_you", "recreate_warning", "btn_yes", "btn_cancel",
    "share_tree_text", "tree_caption_title",
}


def _fields(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


def test_all_tree_keys_in_all_languages():
    texts = tree_translations.TREE_TEXTS
    assert set(texts) == {"uz", "ru", "en"}
    for lang in texts:
        assert set(texts[lang]) == REQUIRED_KEYS, lang
    for key in REQUIRED_KEYS:
        assert _fields(texts["uz"][key]) == _fields(texts["ru"][key]) == _fields(texts["en"][key]), key


def test_t_formats_and_falls_back_to_english():
    assert tree_translations.t("en", "level_badge", n=9) == "LEVEL 9 / 15"
    assert tree_translations.t("xx", "tree_title", name="Ali") == "Ali's New Year tree"
    assert tree_translations.t("ru", "tree_title", name="Али") == "Ёлка Али"


def test_test_share_texts_switch_in_season(monkeypatch):
    base = {"share_test_intro": "INTRO", "share_test_text": "TEXT"}
    monkeypatch.setattr(tree_translations, "is_season", lambda: False)
    assert tree_translations.test_share_texts("en", base) == ("INTRO", "TEXT")
    monkeypatch.setattr(tree_translations, "is_season", lambda: True)
    intro, text = tree_translations.test_share_texts("ru", base)
    assert intro == tree_translations.NY_SHARE["ru"]["intro"] and "ёлк" in text.lower()


# ---------------------------------------------------------------- Task 4: layout + render
import io
import random as _random

from PIL import Image

from new_year_tree import layout_climbers, render_tree, W as TREE_W, H as TREE_H


def _c(uid, level, day=1, name=None):
    return Climber(user_id=str(uid), name=name or f"User{uid}", level=level,
                   reached_at=datetime(2026, 12, day, tzinfo=timezone.utc))


def test_layout_top10_and_hidden_count():
    climbers = [_c(i, i % 15) for i in range(14)]  # levels 0..13, no star
    placements, star, hidden = layout_climbers(climbers, None, None)
    assert len(placements) == 10 and star == [] and hidden == 4
    assert [p.climber.level for p in placements] == sorted((p.climber.level for p in placements), reverse=True)


def test_layout_viewer_outside_top10_is_shown_and_highlighted():
    climbers = [_c(i, 10) for i in range(12)] + [_c("me", 1)]
    placements, _, hidden = layout_climbers(climbers, "me", None)
    mine = [p for p in placements if p.climber.user_id == "me"]
    assert len(placements) == 10 and hidden == 3
    assert mine and mine[0].highlighted
    assert sum(p.highlighted for p in placements) == 1


def test_layout_ties_by_reached_at():
    climbers = [_c("late", 9, day=5), _c("early", 9, day=2)]
    placements, _, _ = layout_climbers(climbers, None, None)
    assert [p.climber.user_id for p in placements] == ["early", "late"]
    assert placements[0].side == -placements[1].side


def test_layout_star_climbers():
    climbers = [_c("b", 15, day=3), _c("a", 15, day=1), _c("c", 15, day=4), _c("x", 5)]
    placements, star, hidden = layout_climbers(climbers, None, None)
    assert [c.user_id for c in star][0] == "a"
    assert hidden == 2 and [p.climber.user_id for p in placements] == ["x"]


def test_layout_viewer_on_star_gets_crown():
    climbers = [_c("a", 15, day=1), _c("me", 15, day=9)]
    _, star, _ = layout_climbers(climbers, "me", None)
    assert star[0].user_id == "me"


def test_layout_tags_inside_canvas_and_no_vertical_overlap():
    rnd = _random.Random(42)
    for _ in range(30):
        climbers = [_c(i, rnd.randint(0, 14), day=rnd.randint(1, 20), name="Александрина…")
                    for i in range(rnd.randint(1, 16))]
        placements, _, _ = layout_climbers(climbers, None, None)
        for p in placements:
            assert 24 <= p.tag_x - p.tag_w / 2 and p.tag_x + p.tag_w / 2 <= TREE_W - 24
        for side in (1, -1):
            ys = sorted(p.y for p in placements if p.side == side)
            assert all(b - a >= 44 for a, b in zip(ys, ys[1:]))


def _png(buf):
    img = Image.open(buf)
    img.load()
    return img


def test_render_returns_1080x1350_png():
    climbers = [_c(1, 15, name="Ali"), _c(2, 13, name="Dilnoza"), _c("me", 9, name="Bekzod"), _c(4, 11, name="Jamshid")]
    img = _png(render_tree("Sevinch", climbers, "en", viewer_id="me"))
    assert img.format == "JPEG" and img.size == (TREE_W, TREE_H)


def test_render_empty_tree():
    img = _png(render_tree("Sevinch", [], "uz"))
    assert img.size == (TREE_W, TREE_H)


def test_render_cyrillic_name():
    img = _png(render_tree("Ёлка", [_c(1, 3, name="Шахзода")], "ru", highlight_id="1"))
    assert img.size == (TREE_W, TREE_H)


def test_layout_low_levels_stay_above_the_gifts():
    climbers = [_c(i, 1 if i % 3 else 0, day=i + 1) for i in range(10)]
    placements, _, _ = layout_climbers(climbers, None, None)
    assert max(p.y for p in placements) <= 1040
    for side in (1, -1):
        ys = sorted(p.y for p in placements if p.side == side)
        assert all(b - a >= 44 for a, b in zip(ys, ys[1:]))


def test_bottom_ornaments_hang_outside_the_gift_boxes():
    climbers = [_c(i, 1, day=i + 1) for i in range(4)]
    placements, _, _ = layout_climbers(climbers, None, None)
    for p in placements:
        if p.y > 960:
            assert p.x < 270 or p.x > 800, (p.x, p.y)


def test_bottom_tags_stay_on_the_outer_side():
    climbers = [_c(i, 1, day=i + 1, name="Madina") for i in range(4)]
    placements, _, _ = layout_climbers(climbers, None, None)
    for p in placements:
        if p.y > 960:
            assert (p.tag_x - p.x) * p.side > 0


# ---------------------------------------------------------------- Task 8: passed set
from new_year_tree import passed_climbers


def test_passed_climbers_boundaries():
    climbers = [_c("a", 7), _c("b", 8), _c("c", 9), _c("d", 11), _c("e", 12), _c("me", 12)]
    got = sorted(c.user_id for c in passed_climbers(climbers, "me", 8, 12))
    assert got == ["b", "c", "d"]


def test_passed_climbers_first_attempt_and_no_rise():
    climbers = [_c("a", 0), _c("b", 3), _c("me", 5)]
    assert sorted(c.user_id for c in passed_climbers(climbers, "me", -1, 5)) == ["a", "b"]
    assert passed_climbers(climbers, "me", 5, 5) == []


# ---------------------------------------------------------------- Task 9: broadcast text
import re as _re

import new_year_broadcast


def test_new_year_message_all_languages_markdown_safe():
    for lang in ("uz", "ru", "en", "xx"):
        msg = new_year_broadcast.generate_new_year_message("Ali_K.", lang)
        assert "Ali\\_K\\." in msg and "/start" in msg
        # every MarkdownV2 special char outside bold markers must be escaped
        bare = msg.replace("\\\\", "")
        assert not _re.search(r"(?<!\\)[_\[\]()~`>#+\-=|{}.!]", bare), (lang, msg)


# ---------------------------------------------------------------- final review fixes
def test_requirements_files_parse():
    from packaging.requirements import Requirement
    for path in ("requirements.txt", "requirements-dev.txt"):
        for line in open(path).read().splitlines():
            line = line.strip()
            if line and not line.startswith(("#", "-r")):
                Requirement(line)  # raises InvalidRequirement on 'a>=1Pillow>=10'


def test_display_name_styled_and_unsupported_scripts():
    assert display_name("𝐀𝐥𝐢", None) == "Ali"          # math bold → NFKC
    assert display_name("𝓢𝓮𝓿𝓲𝓷𝓬𝓱", None) == "Sevinch"
    assert display_name("1️⃣ Ali", None) == "1 Ali"     # keycap mark dropped
    assert display_name("王小明", "wang") == "@wang"      # no CJK glyphs in the font
    assert display_name("Ўғил Қаҳрамон", None) == "Ўғил Қаҳрамо…"


def test_only_the_highlight_ornament_is_gold():
    import colorsys, os
    from new_year_tree import ASSET_DIR

    def is_gold(path):
        img = Image.open(path).convert("RGBA")
        px = [p for p in img.getdata() if p[3] > 200]
        r, g, b = (sum(p[i] for p in px) / len(px) / 255 for i in range(3))
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        return 0.08 <= h <= 0.17 and s > 0.35

    for i in range(6):
        assert not is_gold(os.path.join(ASSET_DIR, f"ornament_{i}.png")), i
    assert is_gold(os.path.join(ASSET_DIR, "ornament_you.png"))


# ---------------------------------------------------------------- broadcast promo image
def test_promo_image_per_language():
    for lang in ("uz", "ru", "en"):
        img = Image.open(new_year_broadcast.render_promo(lang))
        img.load()
        assert img.size == (TREE_W, TREE_H) and img.format == "JPEG"


def test_render_tree_custom_texts_still_default_without_them():
    a = render_tree("Sevinch", [_c(1, 3)], "en").getvalue()
    b = render_tree("Sevinch", [_c(1, 3)], "en", title="New Year tree", subtitle="x",
                    card_badge="NEW", card_line="Let your friends climb", footer="/start").getvalue()
    assert a != b


def test_broadcast_language_from_message():
    for lang in ("uz", "ru", "en"):
        msg = new_year_broadcast.generate_new_year_message("Ali", lang)
        assert new_year_broadcast.language_of(msg) == lang
    assert new_year_broadcast.language_of("something else") == "en"


def test_broadcast_caption_fits_telegram_limit():
    for lang in ("uz", "ru", "en"):
        assert len(new_year_broadcast.generate_new_year_message("Александрина-Мария", lang)) <= 1024


def test_broadcast_uploads_photo_once_then_reuses_file_id():
    import asyncio, json

    class Resp:
        def __init__(self, body):
            self.status, self._body = 200, body
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def text(self): return json.dumps(self._body)
        async def json(self): return self._body

    class Session:
        def __init__(self): self.posts = []
        def post(self, url, json=None, data=None):
            self.posts.append({"url": url, "json": json, "data": data})
            return Resp({"ok": True, "result": {"photo": [{"file_id": "small"}, {"file_id": "BIG"}]}})

    new_year_broadcast._FILE_IDS.clear()
    s = Session()
    msg = new_year_broadcast.generate_new_year_message("Ali", "uz")

    async def go():
        r1 = await new_year_broadcast.send_photo_safe(s, "TOKEN", 1, msg)
        r2 = await new_year_broadcast.send_photo_safe(s, "TOKEN", 2, msg)
        return r1, r2
    r1, r2 = asyncio.run(go())
    assert r1["success"] and r2["success"]
    assert s.posts[0]["data"] is not None and s.posts[0]["url"].endswith("/sendPhoto")  # upload
    assert s.posts[1]["json"]["photo"] == "BIG" and s.posts[1]["json"]["caption"] == msg  # reuse
