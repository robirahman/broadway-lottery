"""Telecharge Rush lottery (rush.telecharge.com).

Selectors are best-effort; the form structure is less publicly documented than
the others. First real run will likely need a tune-up: open DevTools, find the
field name attributes, and update this file.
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
    if tracker.is_opened("telecharge", perf_id):
        logger.info("[%s] already opened today; skipping", show.name)
        return 0

    await page.goto(show.entry_url, wait_until="domcontentloaded")
    where = f"telecharge/{show.slug or show.name}"

    filled = 0
    filled += await safe_fill(page, profile.first_name, label="First Name", name="firstName", where=where)
    filled += await safe_fill(page, profile.last_name,  label="Last Name",  name="lastName",  where=where)
    filled += await safe_fill(page, profile.email,      label="Email",      name="email",     where=where)
    filled += await safe_fill(page, profile.zip_code,   label="Zip",        name="zip",       where=where)

    tracker.mark(provider="telecharge", show=show.name, performance_id=perf_id,
                 url=show.entry_url, fields_filled=int(filled))
    return 1
