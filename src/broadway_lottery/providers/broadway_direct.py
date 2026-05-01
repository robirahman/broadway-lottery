"""Broadway Direct lottery (lottery.broadwaydirect.com).

Two-step flow discovered from the live site:

1. ``/show/{slug}/`` lists current performances. Each one has an anchor
   ``ENTER NOW FOR ... ON {date} {time}`` linking to
   ``/enter-lottery/?lottery={id}&window=popup``.
2. The entry-form page hosts a single ``form.dlslot-entry-form`` with these
   fields:
     - dlslot_name_first / dlslot_name_last  (text)
     - dlslot_email                          (email)
     - dlslot_dob_month / _day / _year       (text)
     - dlslot_country                        (select; option labels are USA/CANADA/OTHER)
     - dlslot_zip                            (text)
     - dlslot_ticket_qty                     (select; option values are "1", "2", ...)
     - dlslot_agree                          (checkbox; visually hidden, force-check)
   Plus several hidden fields auto-populated by the page.

We open one tab per performance with everything pre-filled including the
agree checkbox. The user clicks the green "ENTER" button on each tab.

The numeric lottery ID in the URL is the dedup key — once a performance is
prefilled, subsequent runs skip it.
"""
from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING

from .base import safe_fill, safe_select

if TYPE_CHECKING:
    from playwright.async_api import Page

    from ..config import Profile, Show
    from ..state import Tracker

logger = logging.getLogger(__name__)

_LOTTERY_ID_RE = re.compile(r"lottery=(\d+)")
_PERF_LABEL_RE = re.compile(r" ON (.+)$")


def _clean_perf_label(text: str) -> str:
    """Turn 'ENTER NOW\\nFOR WICKED (NY) ON 04/29/26, 2:00 PM' into '04/29/26, 2:00 PM'."""
    one_line = " ".join(text.split())
    m = _PERF_LABEL_RE.search(one_line)
    return m.group(1) if m else one_line

_COUNTRY_MAP = {
    "united states": "USA",
    "us": "USA",
    "u.s.": "USA",
    "usa": "USA",
    "america": "USA",
    "canada": "CANADA",
}


async def prefill(page: "Page", show: "Show", profile: "Profile", tracker: "Tracker") -> int:
    await page.goto(show.entry_url, wait_until="domcontentloaded")
    await _dismiss_cookies(page)

    enter_links = await page.eval_on_selector_all(
        'a[href*="/enter-lottery/?lottery="]',
        "els => Array.from(new Set(els.map(e => e.href)))",
    )

    if not enter_links:
        logger.info("[%s] no 'enter now' links — lottery not open right now", show.name)
        return 0

    # Pair links with their performance label so the state log captures it.
    perf_data = await page.eval_on_selector_all(
        'a[href*="/enter-lottery/?lottery="]',
        "els => els.map(e => ({href: e.href, text: e.innerText.trim()}))",
    )
    perf_label_by_href: dict[str, str] = {}
    for row in perf_data:
        perf_label_by_href.setdefault(row["href"], _clean_perf_label(row["text"]))

    todo: list[tuple[str, str, str]] = []  # (link, lottery_id, label)
    for link in enter_links:
        m = _LOTTERY_ID_RE.search(link)
        if not m:
            continue
        lid = m.group(1)
        if tracker.is_opened("broadway_direct", lid):
            logger.info("[%s] skip lottery %s (already opened in state)", show.name, lid)
            continue
        todo.append((link, lid, perf_label_by_href.get(link, "")))

    if not todo:
        logger.info("[%s] all open performances already entered", show.name)
        return 0

    logger.info("[%s] %d new performance(s) to prefill", show.name, len(todo))

    count = 0
    for i, (link, lid, label) in enumerate(todo):
        target = page if i == 0 else await page.context.new_page()
        try:
            await target.goto(link, wait_until="domcontentloaded")
            await _dismiss_cookies(target)
            await _fill_entry_form(target, show, profile)
            tracker.mark(
                provider="broadway_direct",
                show=show.name,
                performance_id=lid,
                url=link,
                performance=label,
            )
            count += 1
        except Exception:
            logger.exception("[%s] failed to fill performance #%d (%s)", show.name, i + 1, lid)
    return count


async def _fill_entry_form(page: "Page", show: "Show", profile: "Profile") -> None:
    where = f"broadway_direct/{show.slug or show.name}@{page.url[-40:]}"

    await safe_fill(page, profile.first_name, name="dlslot_name_first", where=where)
    await safe_fill(page, profile.last_name,  name="dlslot_name_last",  where=where)
    await safe_fill(page, profile.email,      name="dlslot_email",      where=where)
    await safe_fill(page, profile.zip_code,   name="dlslot_zip",        where=where)

    if profile.birthdate:
        try:
            year, month, day = profile.birthdate.split("-")
            await safe_fill(page, month.lstrip("0") or month, name="dlslot_dob_month", where=where)
            await safe_fill(page, day.lstrip("0") or day,     name="dlslot_dob_day",   where=where)
            await safe_fill(page, year,                       name="dlslot_dob_year",  where=where)
        except ValueError:
            logger.warning("birthdate %r not YYYY-MM-DD", profile.birthdate)

    if profile.country:
        mapped = _COUNTRY_MAP.get(profile.country.strip().lower(), "OTHER")
        await safe_select(page, mapped, name="dlslot_country", where=where)

    await safe_select(page, str(show.tickets(profile.num_tickets)),
                      name="dlslot_ticket_qty", where=where)

    try:
        await page.locator('input[name="dlslot_agree"]').first.check(force=True, timeout=3000)
        logger.info("checked dlslot_agree in %s", where)
    except Exception as e:
        logger.warning("could not check dlslot_agree in %s: %s", where, e)


async def _dismiss_cookies(page: "Page") -> None:
    for sel in ('#onetrust-accept-btn-handler', 'button:has-text("Accept All")',
                'button:has-text("Accept")'):
        try:
            btn = page.locator(sel).first
            if await btn.count():
                await btn.click(timeout=1500)
                await page.wait_for_timeout(300)
                return
        except Exception:
            continue
