from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Locator, Page

logger = logging.getLogger(__name__)


async def safe_fill(
    page: "Page",
    value: str | int | None,
    *,
    label: str | None = None,
    name: str | None = None,
    selector: str | None = None,
    where: str = "form",
) -> bool:
    """Fill the first matching field. Tries label, then name=, then a CSS selector.

    Returns True on success, False if no candidate matched. Never raises — providers
    keep going even when a field is renamed or missing, and the log shows what stuck.
    """
    if value is None or value == "":
        return False

    for kind, loc in _candidates(page, label=label, name=name, selector=selector):
        try:
            if await loc.count() == 0:
                continue
            await loc.first.fill(str(value))
            logger.info("filled %s via %s in %s", label or name or selector, kind, where)
            return True
        except Exception as e:
            logger.debug("fill via %s failed (%s)", kind, e)
            continue

    logger.warning("could not fill %s in %s (no matching field)", label or name or selector, where)
    return False


async def safe_select(
    page: "Page",
    value: str,
    *,
    label: str | None = None,
    name: str | None = None,
    selector: str | None = None,
    where: str = "form",
) -> bool:
    """Select an <option> in a <select> by its visible label."""
    if not value:
        return False
    for kind, loc in _candidates(page, label=label, name=name, selector=selector):
        try:
            if await loc.count() == 0:
                continue
            await loc.first.select_option(label=value)
            logger.info("selected %r in %s via %s", value, label or name or selector, kind)
            return True
        except Exception:
            try:
                await loc.first.select_option(value=value)
                return True
            except Exception:
                continue
    logger.warning("could not select %s in %s", label or name or selector, where)
    return False


async def safe_check(
    page: "Page",
    *,
    label: str | None = None,
    name: str | None = None,
    selector: str | None = None,
    value: str | None = None,
    where: str = "form",
) -> bool:
    """Check a checkbox or click a radio button. `value` selects a specific radio in a group."""
    target_selector = selector
    if name and value:
        target_selector = f'input[name="{name}"][value="{value}"]'
    elif name:
        target_selector = f'input[name="{name}"]'

    candidates: list[tuple[str, "Locator"]] = []
    if label:
        candidates.append(("label", page.get_by_label(label, exact=False)))
    if target_selector:
        candidates.append(("selector", page.locator(target_selector)))

    for kind, loc in candidates:
        try:
            if await loc.count() == 0:
                continue
            await loc.first.check()
            logger.info("checked %s via %s in %s", label or target_selector, kind, where)
            return True
        except Exception:
            continue
    logger.warning("could not check %s in %s", label or target_selector, where)
    return False


def _candidates(
    page: "Page",
    *,
    label: str | None,
    name: str | None,
    selector: str | None,
) -> list[tuple[str, "Locator"]]:
    out: list[tuple[str, "Locator"]] = []
    if label:
        out.append(("label", page.get_by_label(label, exact=False)))
    if name:
        out.append(("name", page.locator(f'[name="{name}"]')))
    if selector:
        out.append(("selector", page.locator(selector)))
    return out
