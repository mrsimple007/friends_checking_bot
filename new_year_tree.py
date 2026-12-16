"""
new_year_tree.py
New Year season "tree" for friendship tests: every friend who takes a test is
an ornament hung at the level (correct answers, 0-15) they reached.

Spec: docs/superpowers/specs/2026-12-04-new-year-tree-design.md
"""
from __future__ import annotations

import logging
import os
import unicodedata
from datetime import date, datetime
from typing import Optional
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

TASHKENT = ZoneInfo("Asia/Tashkent")
MAX_LEVEL = 15
DEFAULT_SEASON_START = "2026-12-04"
DEFAULT_SEASON_END = "2027-01-07"
NAME_MAX_CHARS = 12
FALLBACK_NAME = "Friend"

_DROP_CATEGORIES = {"So", "Sk", "Cs", "Co", "Cn", "Mn", "Me", "Cf"}
# Nunito only has Latin and Cyrillic glyphs: anything else would draw as an empty box.
_SUPPORTED_PREFIXES = ("LATIN", "CYRILLIC", "DIGIT", "MODIFIER LETTER")


def _now_tashkent(now: Optional[datetime] = None) -> datetime:
    if now is None:
        return datetime.now(TASHKENT)
    if now.tzinfo is None:
        now = now.replace(tzinfo=TASHKENT)
    return now.astimezone(TASHKENT)


def tashkent_today(now: Optional[datetime] = None) -> date:
    """Calendar day in Asia/Tashkent."""
    return _now_tashkent(now).date()


def _season_bounds() -> tuple[date, date]:
    start = os.environ.get("NEW_YEAR_START") or DEFAULT_SEASON_START
    end = os.environ.get("NEW_YEAR_END") or DEFAULT_SEASON_END
    try:
        return date.fromisoformat(start.strip()), date.fromisoformat(end.strip())
    except ValueError:
        logger.error("Invalid NEW_YEAR_START/NEW_YEAR_END, using defaults")
        return date.fromisoformat(DEFAULT_SEASON_START), date.fromisoformat(DEFAULT_SEASON_END)


def is_season(now: Optional[datetime] = None) -> bool:
    """True between NEW_YEAR_START and NEW_YEAR_END inclusive (Tashkent days)."""
    start, end = _season_bounds()
    return start <= tashkent_today(now) <= end


def level_from_correct(correct: int) -> int:
    return max(0, min(MAX_LEVEL, int(correct)))


def level_from_score(score: int) -> int:
    """Legacy results store only a percentage; map it back to 0-15."""
    return level_from_correct(int(float(score) * MAX_LEVEL / 100 + 0.5))


def _drawable(ch: str) -> bool:
    if unicodedata.category(ch) in _DROP_CATEGORIES:
        return False
    if ch.isascii():
        return True
    if unicodedata.category(ch).startswith(("Z", "P")):
        return True
    return unicodedata.name(ch, "").startswith(_SUPPORTED_PREFIXES)


def _strip_symbols(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # 𝐀𝐥𝐢 / 𝓐𝓵𝓲 styled names -> plain letters
    kept = "".join(ch for ch in text if _drawable(ch))
    return " ".join(kept.split())


def display_name(first_name: Optional[str], username: Optional[str]) -> str:
    """First name without emoji, max 12 chars + ellipsis; then @username; then 'Friend'."""
    name = _strip_symbols(first_name or "")
    if not name:
        uname = _strip_symbols(username or "")
        name = f"@{uname}" if uname else FALLBACK_NAME
    if len(name) > NAME_MAX_CHARS:
        name = name[:NAME_MAX_CHARS].rstrip() + "…"
    return name


# ---------------------------------------------------------------- storage
import re
from dataclasses import dataclass
from datetime import timezone

CLIMBS_TABLE = "new_year_tree_climbs"
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Climber:
    user_id: str
    name: str
    level: int
    reached_at: datetime


def _parse_ts(value) -> datetime:
    """Parse Supabase timestamps ('Z', 0-9 fractional digits) on Python 3.9+."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not value:
        return _EPOCH
    text = str(value).strip().replace("Z", "+00:00").replace(" ", "T")
    m = re.match(r"^(.*?T\d{2}:\d{2}:\d{2})(\.\d+)?(.*)$", text)
    if m:
        frac = (m.group(2) or "")[1:7].ljust(6, "0") if m.group(2) else ""
        text = m.group(1) + (f".{frac}" if frac else "") + m.group(3)
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return _EPOCH
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _climb_row(client, test_id: str, user_id: str) -> Optional[dict]:
    res = client.table(CLIMBS_TABLE).select("*").eq("test_id", test_id).eq("user_id", str(user_id)).execute()
    return res.data[0] if res.data else None


def _legacy_result(client, test_id: str, user_id: str) -> Optional[dict]:
    res = (client.table("test_results").select("score, created_at")
           .eq("test_id", test_id).eq("user_id", str(user_id)).execute())
    return res.data[0] if res.data else None


def get_test_owner_id(client, test_id: str) -> Optional[str]:
    res = client.table("tests").select("user_id").eq("id", test_id).execute()
    return str(res.data[0]["user_id"]) if res.data else None


def get_tree_climbers(client, test_id: str) -> list:
    """All friends on the owner's tree with their best level (owner excluded)."""
    owner_id = get_test_owner_id(client, test_id)
    results = (client.table("test_results").select("user_id, score, created_at")
               .eq("test_id", test_id).execute().data or [])
    climbs = client.table(CLIMBS_TABLE).select("*").eq("test_id", test_id).execute().data or []

    best: dict = {}
    for r in results:
        uid = str(r["user_id"])
        best[uid] = (level_from_score(r.get("score") or 0), _parse_ts(r.get("created_at")))
    for c in climbs:
        uid = str(c["user_id"])
        lvl = level_from_correct(c.get("best_level") or 0)
        if uid not in best or lvl >= best[uid][0]:
            reached = _parse_ts(c.get("best_reached_at"))
            if uid in best and lvl == best[uid][0]:
                reached = min(reached, best[uid][1])
            best[uid] = (lvl, reached)
    best.pop(owner_id, None)
    if not best:
        return []

    users = (client.table("friends_users").select("telegram_id, first_name, username")
             .in_("telegram_id", list(best)).execute().data or [])
    names = {str(u["telegram_id"]): display_name(u.get("first_name"), u.get("username")) for u in users}
    return [Climber(user_id=uid, name=names.get(uid, FALLBACK_NAME), level=lvl, reached_at=ts)
            for uid, (lvl, ts) in best.items()]


def can_retake_today(client, test_id: str, user_id: str, now: Optional[datetime] = None) -> bool:
    """One retake per friend per tree per Tashkent day (the first attempt is not a retake)."""
    row = _climb_row(client, test_id, user_id)
    if not row or not row.get("last_retake_on"):
        return True
    return str(row["last_retake_on"]) < tashkent_today(now).isoformat()


def record_attempt(client, test_id: str, user_id: str, level: int, is_retake: bool,
                   now: Optional[datetime] = None) -> tuple:
    """Store an in-season attempt. Returns (old_best, new_best); old_best is -1 on a first-ever attempt.

    Must be called BEFORE test_results is upserted, so the legacy row still holds the previous score.
    """
    now_utc = _now_tashkent(now).astimezone(timezone.utc)
    level = level_from_correct(level)
    row = _climb_row(client, test_id, user_id)
    if row:
        old = level_from_correct(row.get("best_level") or 0)
        old_reached = row.get("best_reached_at")
        attempts = int(row.get("attempts") or 0)
        last_retake = row.get("last_retake_on")
        last_notice = row.get("last_passed_notice_on")
    else:
        legacy = _legacy_result(client, test_id, user_id)
        old = level_from_score(legacy.get("score") or 0) if legacy else -1
        old_reached = legacy.get("created_at") if legacy else None
        attempts = 1 if legacy else 0
        last_retake = None
        last_notice = None

    new = max(old, level)
    payload = {
        "test_id": test_id,
        "user_id": str(user_id),
        "best_level": new,
        "best_reached_at": now_utc.isoformat() if level > old else old_reached,
        "attempts": attempts + 1,
        "last_retake_on": tashkent_today(now).isoformat() if is_retake else last_retake,
        "last_passed_notice_on": last_notice,
    }
    client.table(CLIMBS_TABLE).upsert(payload, on_conflict="test_id,user_id").execute()
    return old, new


def claim_pass_notice(client, test_id: str, climber: Climber, now: Optional[datetime] = None) -> bool:
    """True (and records today) if this friend has not had a 'passed you' message today on this tree."""
    today = tashkent_today(now).isoformat()
    row = _climb_row(client, test_id, climber.user_id)
    if row:
        if str(row.get("last_passed_notice_on") or "") == today:
            return False
        (client.table(CLIMBS_TABLE).update({"last_passed_notice_on": today})
         .eq("test_id", test_id).eq("user_id", climber.user_id).execute())
        return True
    client.table(CLIMBS_TABLE).upsert({
        "test_id": test_id,
        "user_id": climber.user_id,
        "best_level": climber.level,
        "best_reached_at": climber.reached_at.astimezone(timezone.utc).isoformat(),
        "attempts": 1,
        "last_retake_on": None,
        "last_passed_notice_on": today,
    }, on_conflict="test_id,user_id").execute()
    return True


# ---------------------------------------------------------------- layout + rendering
import functools
import io

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from tree_translations import t

W, H = 1080, 1350
CX = 540
APEX_Y, BASE_Y = 330, 1050
MAX_SHOWN = 10
TAG_H = 42
TAG_GAP = 44
CANVAS_MARGIN = 24
BOT_HANDLE = "@friend_checking_bot"
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "new_year_tree")
FONT_PATH = os.path.join(ASSET_DIR, "fonts", "Nunito-Variable.ttf")
BALL_R, BALL_R_YOU = 26, 34
# sprite size at 1x and where the ball centre sits inside it (see tools/build_tree_assets.py)
SPRITE, SPRITE_CENTRE = (60, 75), (30, 45)
SPRITE_YOU, SPRITE_YOU_CENTRE = (150, 160), (75, 90)


@dataclass(frozen=True)
class Placement:
    climber: Climber
    x: int
    y: int
    side: int
    tag_x: int
    tag_y: int
    tag_w: int
    tag_text: str
    highlighted: bool


FLOOR_Y = 1040  # lowest ornament centre: below this are the gifts
GIFT_ZONE_Y = 960


def level_y(level: int) -> float:
    if level <= 0:
        return float(FLOOR_Y)
    return 1035 - (level - 1) * (1035 - 420) / 13


def half_w(y: float) -> float:
    return max(0.0, (y - APEX_Y) / (BASE_Y - APEX_Y) * 385)


@functools.lru_cache(maxsize=32)
def _font(size: int, weight: int = 800):
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:  # pragma: no cover - static fallback font
        pass
    return f


def _text_w(text: str, font) -> int:
    l, _, r, _ = font.getbbox(text)
    return int(r - l)


def _sort_key(c: Climber):
    return (-c.level, c.reached_at)


def layout_climbers(climbers: list, viewer_id: Optional[str], highlight_id: Optional[str],
                    lang: str = "en") -> tuple:
    """Returns (placements for levels 0-14, climbers on the star (crown first), hidden count)."""
    focus = {str(x) for x in (viewer_id, highlight_id) if x}
    ordered = sorted(climbers, key=_sort_key)
    star = [c for c in ordered if c.level >= MAX_LEVEL]
    rest = [c for c in ordered if c.level < MAX_LEVEL]
    focus_star = [c for c in star if c.user_id in focus]
    if focus_star:
        star = focus_star[:1] + [c for c in star if c is not focus_star[0]]

    slots = MAX_SHOWN - min(len(star), 1)
    shown = rest[:slots]
    for c in rest[slots:]:
        if c.user_id in focus and shown:
            shown[-1] = c
            shown.sort(key=_sort_key)
            break
    hidden = len(rest) - len(shown) + max(len(star) - 1, 0)

    sides = [1 if i % 2 == 0 else -1 for i in range(len(shown))]
    ys = [level_y(c.level) for c in shown]
    for side in (1, -1):
        idx = [i for i, sd in enumerate(sides) if sd == side]
        for a, b in zip(idx, idx[1:]):          # push down to keep tags apart
            ys[b] = max(ys[b], ys[a] + TAG_GAP)
        if idx:
            ys[idx[-1]] = min(ys[idx[-1]], FLOOR_Y)
        for a, b in reversed(list(zip(idx, idx[1:]))):  # then up, so nobody sits on the gifts
            ys[a] = min(ys[a], ys[b] - TAG_GAP)

    tag_font = _font(24, 800)
    placements = []
    for i, c in enumerate(shown):
        side, y = sides[i], ys[i]
        hl = c.user_id in focus
        r = BALL_R_YOU if hl else BALL_R
        spread = 0.55 if y <= GIFT_ZONE_Y else 0.78  # bottom row hangs outside the gift boxes
        x = CX + side * half_w(y) * spread
        label = t(lang, "you") if (viewer_id and c.user_id == str(viewer_id)) else c.name
        text = f"{label} · {c.level}"
        tw = _text_w(text, tag_font) + 40  # int
        tag_x = x + side * (r + tw / 2 + 10)
        off_canvas = tag_x - tw / 2 < CANVAS_MARGIN or tag_x + tw / 2 > W - CANVAS_MARGIN
        if off_canvas and y <= GIFT_ZONE_Y:  # bottom row keeps tags outside, over the snow
            tag_x = x - side * (r + tw / 2 + 10)
        half_tag = (tw + 1) // 2
        tag_x = min(max(int(round(tag_x)), CANVAS_MARGIN + half_tag), W - CANVAS_MARGIN - half_tag)
        placements.append(Placement(climber=c, x=int(x), y=int(y), side=side, tag_x=int(tag_x),
                                    tag_y=int(y - TAG_H / 2), tag_w=int(tw), tag_text=text,
                                    highlighted=hl))
    return placements, star, hidden


@functools.lru_cache(maxsize=1)
def _assets():
    bg = Image.open(os.path.join(ASSET_DIR, "bg.png")).convert("RGBA")
    balls = [Image.open(os.path.join(ASSET_DIR, f"ornament_{i}.png")).convert("RGBA").resize(SPRITE, Image.LANCZOS)
             for i in range(6)]
    you = Image.open(os.path.join(ASSET_DIR, "ornament_you.png")).convert("RGBA").resize(SPRITE_YOU, Image.LANCZOS)
    return bg, balls, you


def _fit_font(text: str, size: int, weight: int, max_w: int):
    while size > 16 and _text_w(text, _font(size, weight)) > max_w:
        size -= 2
    return _font(size, weight)


def _centered(draw, y: int, text: str, font, fill):
    draw.text((CX, y), text, font=font, fill=fill, anchor="ms")


def _pill(layer, cx: float, top: float, w: float, h: float, fill, outline=None):
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([cx - w / 2, top, cx + w / 2, top + h], radius=h / 2, fill=fill, outline=outline, width=2)


def _nudge(viewer: Climber, climbers: list, lang: str):
    """(text with \\x00 marking the name, name) for the bottom card."""
    if viewer.level >= MAX_LEVEL:
        return t(lang, "nudge_star"), None
    above = sorted((c for c in climbers if c.level > viewer.level and c.user_id != viewer.user_id),
                   key=lambda c: (c.level, c.reached_at))
    if not above:
        return t(lang, "nudge_top"), None
    c = above[0]
    k = c.level - viewer.level
    key = "nudge_above_one" if k == 1 else "nudge_above"
    return t(lang, key, name="\x00", k=k), c.name


def _draw_two_tone(draw, y: int, template: str, name: Optional[str], font, base, accent, max_w: int):
    parts = template.split("\x00") if name else [template]
    pieces = []
    for i, p in enumerate(parts):
        if p:
            pieces.append((p, base))
        if name and i < len(parts) - 1:
            pieces.append((name, accent))
    full = "".join(p for p, _ in pieces)
    font = _fit_font(full, font.size, 900, max_w)
    x = CX - _text_w(full, font) / 2
    for text, color in pieces:
        draw.text((x, y), text, font=font, fill=color, anchor="ls")
        x += draw.textlength(text, font=font)


def render_tree(owner_name: str, climbers: list, lang: str, viewer_id: Optional[str] = None,
                highlight_id: Optional[str] = None, *, title: Optional[str] = None,
                subtitle: Optional[str] = None, card_badge: Optional[str] = None,
                card_line: Optional[str] = None, footer: Optional[str] = None) -> io.BytesIO:
    """Draw the owner's tree as a JPEG. viewer_id = the friend looking at it (gets 'You' + level card)."""
    bg, balls, you_ball = _assets()
    img = bg.copy()
    draw = ImageDraw.Draw(img)
    placements, star, hidden = layout_climbers(climbers, viewer_id, highlight_id, lang)

    # header
    title = title or t(lang, "tree_title", name=owner_name)
    _centered(draw, 105, title, _fit_font(title, 58, 900, 1000), (255, 255, 255))
    sub = subtitle or t(lang, "tree_subtitle")
    _centered(draw, 160, sub, _fit_font(sub, 30, 700, 1000), (255, 213, 79))

    # crown (first climber on the star)
    if star:
        c = star[0]
        crown_label = t(lang, "you") if viewer_id and c.user_id == str(viewer_id) else c.name
        text = f"{crown_label} · 15/15"
        f = _font(26, 800)
        w = _text_w(text, f) + 48
        _pill(img, CX, 198, w, 44, (255, 243, 196, 255))
        _centered(draw, 229, text, f, (59, 36, 0))

    # ornaments + tags
    tag_font = _font(24, 800)
    for i, p in enumerate(placements):
        if p.highlighted:
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse([p.x - 52, p.y - 52, p.x + 52, p.y + 52], fill=(255, 247, 194, 150))
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
            sprite, (ox, oy) = you_ball, SPRITE_YOU_CENTRE
        else:
            sprite, (ox, oy) = balls[i % len(balls)], SPRITE_CENTRE
        img.alpha_composite(sprite, (p.x - ox, p.y - oy))
        fill = (255, 213, 79, 255) if p.highlighted else (255, 255, 255, 238)
        _pill(img, p.tag_x, p.tag_y, p.tag_w, TAG_H, fill, outline=(0, 0, 0, 34))
        color = (59, 36, 0) if p.highlighted else (31, 42, 68)
        draw.text((p.tag_x, p.tag_y + 30), p.tag_text, font=tag_font, fill=color, anchor="ms")

    # bottom card
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([60, 1158, 1020, 1328], radius=36, fill=(0, 0, 0, 110))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)))
    draw.rounded_rectangle([60, 1150, 1020, 1320], radius=36, fill=(253, 246, 232))
    red, ink, muted = (214, 69, 69), (43, 26, 14), (138, 109, 82)

    viewer = next((c for c in climbers if viewer_id and c.user_id == str(viewer_id)), None)
    if card_line:  # custom card (broadcast promo)
        if card_badge:
            bf = _font(26, 900)
            bw = max(220, _text_w(card_badge, bf) + 60)
            draw.rounded_rectangle([CX - bw / 2, 1128, CX + bw / 2, 1180], radius=16, fill=red)
            _centered(draw, 1164, card_badge, bf, (255, 255, 255))
        _centered(draw, 1238, card_line, _fit_font(card_line, 36, 900, 900), ink)
    elif viewer is not None:
        badge = t(lang, "level_badge", n=viewer.level)
        bf = _font(26, 900)
        bw = max(320, _text_w(badge, bf) + 60)
        draw.rounded_rectangle([CX - bw / 2, 1128, CX + bw / 2, 1180], radius=16, fill=red)
        _centered(draw, 1164, badge, bf, (255, 255, 255))
        template, name = _nudge(viewer, climbers, lang)
        _draw_two_tone(draw, 1235, template, name, _font(34, 900), ink, red, 900)
    else:
        line = t(lang, "owner_card", n=len(climbers)) if climbers else t(lang, "tree_empty")
        _centered(draw, 1238, line, _fit_font(line, 36, 900, 900), ink)

    if footer is None:
        footer = f"{t(lang, 'more_climbers', m=hidden)} · {BOT_HANDLE}" if hidden else BOT_HANDLE
    _centered(draw, 1285, footer, _fit_font(footer, 24, 700, 900), muted)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="JPEG", quality=92, subsampling=0)
    out.seek(0)
    out.name = "new_year_tree.jpg"
    return out


# ---------------------------------------------------------------- Telegram helpers
import asyncio
import html
import urllib.parse

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode

CAPTION_LIMIT = 1024


def fit_caption(text: str, limit: int = CAPTION_LIMIT) -> str:
    """Telegram photo captions are capped at 1024 chars; keep the start (score line)."""
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def has_climbed(client, test_id: str, user_id: str) -> bool:
    """True if this friend already has a result on this tree (so another attempt is a retake)."""
    return bool(_climb_row(client, test_id, user_id) or _legacy_result(client, test_id, user_id))


def get_user_display_name(client, user_id: str) -> str:
    res = (client.table("friends_users").select("first_name, username")
           .eq("telegram_id", str(user_id)).execute())
    row = res.data[0] if res.data else {}
    return display_name(row.get("first_name"), row.get("username"))


def test_link(bot_username: str, test_id: str) -> str:
    return f"https://t.me/{bot_username}?start=s_{test_id}"


def with_gifts(client, owner_id, title: str, lang: str) -> str:
    """Caption title plus the gifts under this owner's tree, if there are any."""
    from gifts import tree_line  # lazy: gifts.py imports this module
    line = tree_line(client, owner_id, lang) if owner_id else ""
    return f"{title}\n{line}" if line else title


def friend_keyboard(lang: str, test_id: str, can_retake: bool, bot_username: str,
                    owner_name: str, owner_id: Optional[str] = None) -> InlineKeyboardMarkup:
    share_text = t(lang, "share_tree_text", name=owner_name)
    share_url = ("https://t.me/share/url?url=" + urllib.parse.quote(test_link(bot_username, test_id), safe="")
                 + "&text=" + urllib.parse.quote(share_text, safe=""))
    rows = []
    if can_retake:
        rows.append([InlineKeyboardButton(t(lang, "btn_climb_again"), callback_data=f"nyt_retake_{test_id}")])
    if owner_id:
        from gifts import tx as gift_tx
        import letters
        row = [InlineKeyboardButton(gift_tx(lang, "btn_gift"), callback_data=f"gift_to_{owner_id}")]
        if letters.can_write():
            row.append(InlineKeyboardButton(letters.tx(lang, "btn_write"), callback_data=f"letter_write_{owner_id}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(t(lang, "btn_create_tree"), callback_data="create_test")])
    rows.append([InlineKeyboardButton(t(lang, "btn_share_tree"), url=share_url)])
    return InlineKeyboardMarkup(rows)


async def _render(owner_name, climbers, lang, viewer_id=None, highlight_id=None):
    return await asyncio.to_thread(render_tree, owner_name, climbers, lang, viewer_id, highlight_id)


async def send_friend_tree(bot, client, chat_id: int, test_id: str, viewer_id: str, lang: str,
                           caption: str) -> None:
    """Send the owner's tree to a friend (their ornament highlighted) with Climb again / Create / Share."""
    owner_id = get_test_owner_id(client, test_id)
    owner_name = get_user_display_name(client, owner_id) if owner_id else FALLBACK_NAME
    climbers = get_tree_climbers(client, test_id)
    can = can_retake_today(client, test_id, str(viewer_id))
    title = with_gifts(client, owner_id, t(lang, "tree_caption_title", name=html.escape(owner_name)), lang)
    text = f"{title}\n\n{caption}" if caption else title
    if not can:
        text += f"\n\n{t(lang, 'next_climb_tomorrow')}"
    image = await _render(owner_name, climbers, lang, viewer_id=str(viewer_id))
    await bot.send_photo(chat_id=chat_id, photo=image, caption=fit_caption(text),
                         reply_markup=friend_keyboard(lang, test_id, can, bot.username, owner_name, owner_id),
                         parse_mode=ParseMode.HTML)


async def send_owner_tree(bot, client, owner_id: int, test_id: str, highlight_id: Optional[str],
                          caption: str, lang: str) -> None:
    """Send the owner their own tree (newest climber highlighted)."""
    owner_name = get_user_display_name(client, str(owner_id))
    climbers = get_tree_climbers(client, test_id)
    image = await _render(owner_name, climbers, lang, highlight_id=highlight_id)
    await bot.send_photo(chat_id=owner_id, photo=image, caption=fit_caption(caption),
                         parse_mode=ParseMode.HTML)


# ---------------------------------------------------------------- callback handlers
import uuid as _uuid
from types import SimpleNamespace


def _client():
    from config import supabase  # lazy: keeps this module importable without credentials
    return supabase


def _lang(user_id) -> str:
    from start_handler import get_user_language
    return get_user_language(int(user_id))


def _valid_test_id(raw: str) -> Optional[str]:
    try:
        return str(_uuid.UUID(raw))
    except (ValueError, TypeError, AttributeError):
        return None


def _may_view(client, test_id: str, user_id: str) -> bool:
    """Object-level check: only the owner or a friend who climbed this tree may open it."""
    return get_test_owner_id(client, test_id) == str(user_id) or has_climbed(client, test_id, user_id)


async def handle_tree_retake(update, context):
    """'Climb again' (nyt_retake_<test_id>): one retake per friend per tree per Tashkent day."""
    query = update.callback_query
    user_id = str(update.effective_user.id)
    lang = _lang(user_id)
    client = _client()
    test_id = _valid_test_id(query.data[len("nyt_retake_"):])
    if not test_id or not is_season() or not has_climbed(client, test_id, user_id):
        await query.answer(t(lang, "retake_not_allowed"), show_alert=True)
        return
    if not can_retake_today(client, test_id, user_id):
        await query.answer(t(lang, "retake_used"), show_alert=True)
        return
    await query.answer()
    context.user_data["taking_test_id"] = test_id
    context.user_data["taking_test_answers"] = {}
    context.user_data["taking_test_question"] = 0
    context.user_data["is_retake"] = True
    logger.info(f"NYT_RETAKE_START: user {user_id} test {test_id}")
    from main import show_taking_test_question
    # The button sits on a photo, which cannot be edited into text: send the quiz as new messages.
    fresh = SimpleNamespace(callback_query=None, effective_chat=update.effective_chat,
                            effective_user=update.effective_user, message=None)
    await show_taking_test_question(fresh, context, lang)


async def handle_open_tree(update, context):
    """'Open tree' (nyt_open_<test_id>) from a 'passed you' message."""
    query = update.callback_query
    user_id = str(update.effective_user.id)
    lang = _lang(user_id)
    client = _client()
    test_id = _valid_test_id(query.data[len("nyt_open_"):])
    if not test_id or not is_season() or not _may_view(client, test_id, user_id):
        await query.answer(t(lang, "retake_not_allowed"), show_alert=True)
        return
    await query.answer()
    await send_friend_tree(context.bot, client, update.effective_chat.id, test_id, user_id, lang, "")


async def handle_my_tree(update, context):
    """'My tree' (nyt_my_tree[_<test>]): one of the caller's own trees, never someone else's."""
    query = update.callback_query
    user_id = str(update.effective_user.id)
    lang = _lang(user_id)
    client = _client()
    mine = client.table("tests").select("id").eq("user_id", user_id)
    wanted = _valid_test_id((query.data or "")[len("nyt_my_tree_"):])
    if wanted:
        mine = mine.eq("id", wanted)
    res = mine.order("created_at", desc=True).limit(1).execute()
    if not res.data or not is_season():
        await query.answer(t(lang, "retake_not_allowed"), show_alert=True)
        return
    await query.answer()
    test_id = str(res.data[0]["id"])
    owner_name = get_user_display_name(client, user_id)
    caption = with_gifts(client, user_id, t(lang, "tree_caption_title", name=html.escape(owner_name)), lang)
    await send_owner_tree(context.bot, client, int(user_id), test_id, None, caption, lang)


async def send_tree_instead_of_already_taken(bot, chat_id: int, test_id: str, user_id: str, lang: str) -> bool:
    """In season, a friend reopening the test link sees the tree. Returns False to fall back to old text."""
    if not is_season():
        return False
    try:
        await send_friend_tree(bot, _client(), chat_id, test_id, str(user_id), lang, "")
        return True
    except Exception as e:
        logger.error(f"NYT_REENTRY_FAILED: user {user_id} test {test_id}: {e}")
        return False


# ---------------------------------------------------------------- "someone passed you"
from telegram.error import BadRequest, Forbidden, RetryAfter

PASS_NOTICE_DELAY = 0.04  # seconds between messages: stays under Telegram's ~30 msg/s
MAX_PASS_NOTICES = 30     # per climb: closest friends below get it first


def passed_climbers(climbers: list, climber_id: str, old: int, new: int) -> list:
    """Friends the climber just overtook: old <= their level < new."""
    return [c for c in climbers if c.user_id != str(climber_id) and old <= c.level < new]


def _user_lang_from(client, user_id: str) -> str:
    res = client.table("friends_users").select("language").eq("telegram_id", str(user_id)).execute()
    lang = (res.data[0].get("language") if res.data else None) or "en"
    return lang if lang in ("uz", "ru", "en") else "en"


async def notify_passed(bot, client, test_id: str, climber_id: str, old: int, new: int) -> int:
    """Message friends the climber passed (closest first, max MAX_PASS_NOTICES, once per person
    per tree per Tashkent day). A failed send does not use up that person's day. Returns count sent."""
    sent = 0
    try:
        if new <= old or not is_season():
            return 0
        climbers = get_tree_climbers(client, test_id)
        me = next((c for c in climbers if c.user_id == str(climber_id)), None)
        if me is None:
            return 0
        owner_id = get_test_owner_id(client, test_id)
        owner_name = get_user_display_name(client, owner_id) if owner_id else FALLBACK_NAME
        targets = sorted(passed_climbers(climbers, climber_id, old, new),
                         key=lambda c: (-c.level, c.reached_at))[:MAX_PASS_NOTICES]
        if not targets:
            return 0
        ids = [c.user_id for c in targets]
        rows = {str(r["user_id"]): r for r in (client.table(CLIMBS_TABLE).select("*").eq("test_id", test_id)
                                                .in_("user_id", ids).execute().data or [])}
        langs = {str(r["telegram_id"]): r.get("language") for r in (
            client.table("friends_users").select("telegram_id, language").in_("telegram_id", ids).execute().data or [])}
        today = tashkent_today().isoformat()
        for c in targets:
            row = rows.get(c.user_id)
            if row and str(row.get("last_passed_notice_on") or "") == today:
                continue
            lang = langs.get(c.user_id) if langs.get(c.user_id) in ("uz", "ru", "en") else "en"
            can_retake = not row or not row.get("last_retake_on") or str(row["last_retake_on"]) < today
            try:
                if await _send_pass_notice(bot, test_id, c, me, owner_name, climbers, lang, new, can_retake):
                    _mark_pass_notice(client, test_id, c, row, today)
                    sent += 1
            except Exception as e:
                logger.error(f"NYT_PASS_NOTICE_FAILED: user {c.user_id} test {test_id}: {e}")
            if PASS_NOTICE_DELAY:
                await asyncio.sleep(PASS_NOTICE_DELAY)
    except Exception as e:
        logger.error(f"NYT_PASS_NOTICES_FAILED: test {test_id}: {e}")
    if sent:
        logger.info(f"NYT_PASS_NOTICES: test {test_id} climber {climber_id} sent {sent}")
    return sent


async def _send_pass_notice(bot, test_id, c, me, owner_name, climbers, lang, new, can_retake) -> bool:
    caption = t(lang, "passed_you", climber=html.escape(me.name), owner=html.escape(owner_name),
                a=new, b=c.level)
    rows = []
    if can_retake:
        rows.append([InlineKeyboardButton(t(lang, "btn_climb_again"), callback_data=f"nyt_retake_{test_id}")])
    rows.append([InlineKeyboardButton(t(lang, "btn_open_tree"), callback_data=f"nyt_open_{test_id}")])
    for attempt in (1, 2):
        image = await _render(owner_name, climbers, lang, viewer_id=c.user_id)
        try:
            await bot.send_photo(chat_id=int(c.user_id), photo=image, caption=fit_caption(caption),
                                 reply_markup=InlineKeyboardMarkup(rows), parse_mode=ParseMode.HTML)
            return True
        except RetryAfter as e:
            wait = e.retry_after.total_seconds() if hasattr(e.retry_after, "total_seconds") else float(e.retry_after)
            logger.info(f"NYT_PASS_NOTICE_RETRY_AFTER: {wait}s")
            if attempt == 2:
                return False
            await asyncio.sleep(wait)
        except (Forbidden, BadRequest) as e:
            logger.info(f"NYT_PASS_NOTICE_SKIPPED: user {c.user_id} test {test_id}: {type(e).__name__}")
            return False
    return False


def _mark_pass_notice(client, test_id: str, climber: Climber, row: Optional[dict], today: str) -> None:
    if row:
        (client.table(CLIMBS_TABLE).update({"last_passed_notice_on": today})
         .eq("test_id", test_id).eq("user_id", climber.user_id).execute())
        return
    client.table(CLIMBS_TABLE).upsert({
        "test_id": test_id, "user_id": climber.user_id, "best_level": climber.level,
        "best_reached_at": climber.reached_at.astimezone(timezone.utc).isoformat(),
        "attempts": 1, "last_retake_on": None, "last_passed_notice_on": today,
    }, on_conflict="test_id,user_id").execute()

async def alert_owner(bot, client, owner_id: int, test_id: str, climber_id: str, text: str, lang: str) -> None:
    """Owner's 'new result' alert with their tree; plain text if the picture fails."""
    try:
        await send_owner_tree(bot, client, owner_id, test_id, climber_id, text, lang)
    except Exception as e:
        logger.error(f"NYT_OWNER_TREE_FAILED: owner {owner_id} test {test_id}: {e}")
        try:
            await bot.send_message(chat_id=owner_id, text=text, parse_mode=ParseMode.HTML)
        except Exception as e2:
            logger.error(f"NYT_OWNER_ALERT_FAILED: owner {owner_id} test {test_id}: {e2}")
