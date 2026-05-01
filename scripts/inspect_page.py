"""Print the visible interactive structure of a page: buttons, links, headings, form info."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

JS = """
() => {
  const trim = s => (s || '').replace(/\\s+/g,' ').trim().slice(0, 100);
  const visible = el => !!el && (el.offsetParent !== null);
  const out = {
    title: document.title,
    url: location.href,
    headings: [...document.querySelectorAll('h1,h2,h3')].map(e => `${e.tagName}: ${trim(e.innerText)}`),
    buttons: [...document.querySelectorAll('button, [role="button"], input[type="submit"], input[type="button"]')]
      .filter(visible).map(e => `<${e.tagName.toLowerCase()}> "${trim(e.innerText || e.value)}" id=${e.id} class=${(e.className||'').slice(0,60)}`),
    links: [...document.querySelectorAll('a')].filter(visible)
      .filter(a => a.href && !a.href.startsWith('javascript:'))
      .slice(0, 40)
      .map(a => `"${trim(a.innerText)}" -> ${a.href.slice(0, 100)}`),
    forms: [...document.querySelectorAll('form')].map(f => ({
      action: f.action, method: f.method, id: f.id, class: f.className,
      inputs: [...f.querySelectorAll('input,select,textarea')]
        .map(i => `<${i.tagName.toLowerCase()} type=${i.type} name=${i.name||'?'} id=${i.id||'?'}>`),
    })),
    iframes: [...document.querySelectorAll('iframe')].map(f => `${f.src || '(blank)'} title=${f.title}`),
  };
  return out;
};
"""


async def main():
    url = sys.argv[1]
    click_text = sys.argv[2] if len(sys.argv) > 2 else None

    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            user_data_dir=str(REPO / "browser-profile"),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
            viewport=None,
        )
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # Dismiss OneTrust cookie banner if present
        for sel in ['#onetrust-accept-btn-handler', 'button:has-text("Accept")', 'button:has-text("Agree")']:
            try:
                btn = page.locator(sel).first
                if await btn.count():
                    await btn.click(timeout=2000)
                    await page.wait_for_timeout(1000)
                    break
            except Exception:
                pass

        if click_text:
            try:
                await page.get_by_text(click_text, exact=False).first.click(timeout=5000)
                await page.wait_for_timeout(2500)
            except Exception as e:
                print(f"click failed: {e}", file=sys.stderr)

        info = await page.evaluate(JS)
        import json
        print(json.dumps(info, indent=2))

        # Also dump iframe contents
        for i, fr in enumerate(page.frames[1:], start=1):
            try:
                sub = await fr.evaluate(JS)
                print(f"\n=== frame[{i}] {fr.url} ===")
                print(json.dumps(sub, indent=2))
            except Exception as e:
                print(f"frame[{i}] dump failed: {e}", file=sys.stderr)

        await ctx.close()


if __name__ == "__main__":
    asyncio.run(main())
