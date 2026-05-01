from __future__ import annotations

from datetime import datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from .config import Show

WEEKDAY_NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DEFAULT_TZ = "America/New_York"

# Provider-default entry windows in America/New_York.
#
# All defaults are "always open." Each provider checks the live site for actual
# open lotteries (Broadway Direct: presence of ENTER NOW links; Lucky Seat:
# presence of show page) and skips when nothing's there. The window check
# exists for users who want to *restrict* runs (per-show `window:` override
# in shows.yaml) — not for guessing the server's schedule, since real lottery
# windows vary by show, perf type (matinee/evening), and day of week.
DEFAULT_WINDOWS: dict[str, dict[str, Any]] = {
    "broadway_direct": {"opens": "00:00", "closes": "23:59", "days": WEEKDAY_NAMES},
    "lucky_seat":      {"opens": "00:00", "closes": "23:59", "days": WEEKDAY_NAMES},
    "telecharge":      {"opens": "00:00", "closes": "23:59", "days": WEEKDAY_NAMES},
    "hamilton":        {"opens": "00:00", "closes": "23:59", "days": WEEKDAY_NAMES},
}


def is_open_now(show: Show, now: datetime | None = None) -> bool:
    """Return True if the show's lottery is currently inside its entry window."""
    win = show.window or DEFAULT_WINDOWS.get(show.provider)
    if not win:
        return True  # unknown provider — fail open, let runner attempt

    tz = ZoneInfo(win.get("timezone", DEFAULT_TZ))
    now = (now or datetime.now(tz)).astimezone(tz)

    days = [d.lower() for d in win.get("days", WEEKDAY_NAMES)]
    if WEEKDAY_NAMES[now.weekday()] not in days:
        return False

    opens = _parse_hhmm(win["opens"])
    closes = _parse_hhmm(win["closes"])
    return _in_window(now.time(), opens, closes)


def _parse_hhmm(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def _in_window(now_t: time, opens: time, closes: time) -> bool:
    if opens <= closes:
        return opens <= now_t < closes
    # Window wraps midnight (e.g. 20:00 -> 11:00).
    return now_t >= opens or now_t < closes
