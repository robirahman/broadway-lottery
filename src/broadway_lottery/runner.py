from __future__ import annotations

import logging
from pathlib import Path

from . import providers
from .config import load_profile, load_shows
from .notify import toast
from .state import NullTracker, Tracker
from .windows import is_open_now

logger = logging.getLogger(__name__)


async def run(
    *,
    profile_path: Path,
    shows_path: Path,
    repo_root: Path,
    only_provider: str | None = None,
    only_show: str | None = None,
    ignore_window: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> int:
    profile = load_profile(profile_path)
    shows = load_shows(shows_path)

    eligible = []
    for show in shows:
        if not show.enabled:
            continue
        if only_provider and show.provider != only_provider:
            continue
        if only_show:
            needle = only_show.lower()
            if needle not in show.name.lower() and needle not in (show.slug or "").lower():
                continue
        if not ignore_window and not is_open_now(show):
            logger.info("skip %s: window closed", show.name)
            continue
        eligible.append(show)

    if not eligible:
        logger.info("No lotteries open right now.")
        toast("Broadway Lottery", "No lotteries currently open.")
        return 0

    logger.info("Eligible: %s", ", ".join(s.name for s in eligible))

    state_path = repo_root / "state" / "opened.jsonl"
    tracker = NullTracker(state_path) if force else Tracker(state_path)
    if force:
        logger.info("--force: ignoring %d previously-opened entries in state", len(Tracker(state_path)))

    from playwright.async_api import async_playwright

    user_data = repo_root / "browser-profile"
    user_data.mkdir(exist_ok=True)

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(user_data),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
            viewport=None,
        )

        results: list[tuple[str, int]] = []
        for i, show in enumerate(eligible):
            page = context.pages[0] if i == 0 and context.pages else await context.new_page()
            try:
                module = providers.get(show.provider)
                count = await module.prefill(page, show, profile, tracker)
                results.append((show.name, int(count or 0)))
            except Exception as e:
                logger.exception("prefill failed for %s", show.name)
                results.append((show.name, -1))

        new_total = sum(n for _, n in results if n > 0)
        skipped = sum(1 for _, n in results if n == 0)
        errors = sum(1 for _, n in results if n < 0)

        logger.info("Summary: %d new tabs, %d shows skipped (already entered or no open lottery), "
                    "%d errors. Detail: %s", new_total, skipped, errors, results)

        if new_total == 0:
            toast("Broadway Lottery",
                  "Nothing new — all current lotteries already entered (or none open).")
            await context.close()
            return 0

        toast(
            "Broadway Lottery",
            f"{new_total} new lotter{'y' if new_total == 1 else 'ies'} ready — solve CAPTCHAs and submit.",
        )

        if dry_run:
            await context.close()
            return 0

        logger.info("Waiting for browser close...")
        try:
            await context.wait_for_event("close", timeout=0)
        except Exception:
            pass

    return 0
