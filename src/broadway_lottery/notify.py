from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def toast(title: str, body: str) -> None:
    """Show a Windows toast. Falls back to a printed line on non-Windows or if winotify is missing."""
    try:
        from winotify import Notification, audio  # type: ignore
    except Exception:
        print(f"[{title}] {body}")
        return

    try:
        n = Notification(app_id="Broadway Lottery", title=title, msg=body)
        n.set_audio(audio.Default, loop=False)
        n.show()
    except Exception as e:
        logger.warning("Toast failed (%s); printing instead", e)
        print(f"[{title}] {body}")
