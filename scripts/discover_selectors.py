"""One-off selector-discovery script.

Loads a page in headed Chromium, optionally clicks an "enter" button to reveal
a hidden form, and dumps every input/select/textarea with its name, id, type,
placeholder, and the closest visible label text. Use this output to update the
provider modules' fill targets.

Usage:
    python scripts/discover_selectors.py <URL> [--click-text "Enter Lottery"] [--wait-ms 2000]
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))


JS_DUMP = """
() => {
  const out = [];
  const findLabel = (el) => {
    if (el.id) {
      const lbl = document.querySelector(`label[for="${el.id}"]`);
      if (lbl) return lbl.innerText.trim();
    }
    let p = el.parentElement;
    for (let i = 0; i < 5 && p; i++, p = p.parentElement) {
      const lbl = p.querySelector('label');
      if (lbl) return lbl.innerText.trim();
    }
    const aria = el.getAttribute('aria-label');
    if (aria) return `aria: ${aria}`;
    return '';
  };
  document.querySelectorAll('input, select, textarea').forEach((el) => {
    out.push({
      tag: el.tagName.toLowerCase(),
      type: el.type || '',
      name: el.name || '',
      id: el.id || '',
      placeholder: el.placeholder || '',
      value: el.tagName === 'SELECT' ? '' : (el.value || ''),
      label: findLabel(el),
      visible: el.offsetParent !== null || el.type === 'hidden',
    });
  });
  return out;
}
"""


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--click-text", help="Click an element containing this text before dumping")
    ap.add_argument("--wait-ms", type=int, default=2500, help="Wait after load/click")
    ap.add_argument("--all-frames", action="store_true", help="Also dump inputs in iframes")
    args = ap.parse_args()

    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            user_data_dir=str(REPO / "browser-profile"),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
            viewport=None,
        )
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.goto(args.url, wait_until="domcontentloaded")
        await page.wait_for_timeout(args.wait_ms)

        if args.click_text:
            try:
                await page.get_by_text(args.click_text, exact=False).first.click(timeout=5000)
                await page.wait_for_timeout(args.wait_ms)
            except Exception as e:
                print(f"click failed: {e}", file=sys.stderr)

        async def dump(scope, label):
            try:
                rows = await scope.evaluate(JS_DUMP)
            except Exception as e:
                print(f"  evaluate failed in {label}: {e}", file=sys.stderr)
                return
            print(f"\n=== {label} ({len(rows)} fields) ===")
            for r in rows:
                visible = "vis" if r["visible"] else "HID"
                print(f"  [{visible}] <{r['tag']} type={r['type']!r} name={r['name']!r} "
                      f"id={r['id']!r} placeholder={r['placeholder']!r}> label={r['label']!r}")

        await dump(page, "main document")
        if args.all_frames:
            for i, frame in enumerate(page.frames[1:], start=1):
                await dump(frame, f"frame[{i}] {frame.url}")

        await ctx.close()


if __name__ == "__main__":
    asyncio.run(main())
