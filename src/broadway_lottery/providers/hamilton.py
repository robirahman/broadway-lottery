"""Hamilton self-hosted lottery (hamiltonmusical.com).

The form is on hamiltonmusical.com/new-york/lottery/. We fill name + email +
ZIP and leave the age-confirmation checkbox + CAPTCHA + submit for the user
(some flows want explicit affirmation rather than auto-check).
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from .base import safe_fill

if TYPE_CHECKING:
    from playwright.async_api import Page

    from ..config import Profile, Show
    from ..state import Tracker

logger = logging.getLogger(__name__)


async def prefill(page: "Page", show: "Show", profile: "Profile", tracker: "Tracker") -> int:
    from datetime import datetime
    today = datetime.now().date().isoformat()
    perf_id = f"{show.slug or show.name}:{today}"
    if tracker.is_opened("hamilton", perf_id):
        logger.info("[%s] already opened today; skipping", show.name)
        return 0

    await page.goto(show.entry_url, wait_until="domcontentloaded")
    where = f"hamilton/{show.name}"

    await safe_fill(page, profile.first_name, label="First Name", name="firstName", where=where)
    await safe_fill(page, profile.last_name,  label="Last Name",  name="lastName",  where=where)
    await safe_fill(page, profile.email,      label="Email",      name="email",     where=where)
    await safe_fill(page, profile.zip_code,   label="Zip",        name="zip",       where=where)

    tracker.mark(provider="hamilton", show=show.name, performance_id=perf_id, url=show.entry_url)
    return 1
