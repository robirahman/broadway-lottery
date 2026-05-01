"""Lucky Seat lottery (luckyseat.com).

Lucky Seat now gates entry behind an account login — the show page renders a
single "Log in/Sign up to enter" button instead of a form. There is nothing
to prefill until the user is authenticated.

What this provider does:
  * Navigates to the show page in a tab.
  * If the persistent browser profile already has a Lucky Seat session, the
    user clicks through to the actual entry form themselves (the form *after*
    login is short and varies per performance, so they finish manually).
  * If not signed in, the user logs in once. The persistent profile carries
    the session forward, so future runs land on the entry button directly.

Dedup unit: ``{slug}:{YYYY-MM-DD}`` — open each show's page at most once per day.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

    from ..config import Profile, Show
    from ..state import Tracker

logger = logging.getLogger(__name__)


async def prefill(page: "Page", show: "Show", profile: "Profile", tracker: "Tracker") -> int:
    today = datetime.now().date().isoformat()
    perf_id = f"{show.slug or show.name}:{today}"

    if tracker.is_opened("lucky_seat", perf_id):
        logger.info("[%s] already opened today (%s); skipping", show.name, today)
        return 0

    await page.goto(show.entry_url, wait_until="domcontentloaded")

    try:
        signed_out = await page.locator('button:has-text("Log in/Sign up")').count()
    except Exception:
        signed_out = 0

    if signed_out:
        logger.info("[%s] Lucky Seat session not detected — log in once; the persistent "
                    "profile will keep the session for future runs.", show.name)
    else:
        logger.info("[%s] Lucky Seat page open. Click through to enter.", show.name)

    tracker.mark(
        provider="lucky_seat",
        show=show.name,
        performance_id=perf_id,
        url=show.entry_url,
        performance=f"{show.name} on {today}",
    )
    return 1
