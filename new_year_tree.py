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
