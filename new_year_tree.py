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
DEFAULT_SEASON_START = "2026-12-15"
DEFAULT_SEASON_END = "2027-01-07"
NAME_MAX_CHARS = 12
FALLBACK_NAME = "Friend"

_DROP_CATEGORIES = {"So", "Sk", "Cs", "Co", "Cn", "Mn", "Cf"}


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


def _strip_symbols(text: str) -> str:
    kept = "".join(ch for ch in text if unicodedata.category(ch) not in _DROP_CATEGORIES)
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
