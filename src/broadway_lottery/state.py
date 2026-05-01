"""Persistent dedup of opened lottery entries.

State lives in ``state/opened.jsonl`` (gitignored). Each line records one tab
that was opened and prefilled. The (provider, performance_id) pair is the
dedup key:

  * broadway_direct: performance_id is the numeric lottery ID from the URL,
    so each (show, date, time) is unique forever.
  * lucky_seat:      performance_id is "{slug}:{YYYY-MM-DD}", so we open each
    show's page at most once per calendar day.

JSONL is append-only and tolerant of partial writes — corrupt lines are
skipped on load.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class Tracker:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._seen: set[str] = set()
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    logger.warning("skipping corrupt state line in %s", self.path)
                    continue
                provider = row.get("provider", "")
                pid = row.get("performance_id", "")
                if provider and pid:
                    self._seen.add(self._key(provider, pid))

    @staticmethod
    def _key(provider: str, performance_id: str) -> str:
        return f"{provider}::{performance_id}"

    def is_opened(self, provider: str, performance_id: str) -> bool:
        return self._key(provider, performance_id) in self._seen

    def mark(
        self,
        *,
        provider: str,
        show: str,
        performance_id: str,
        **extra: Any,
    ) -> None:
        key = self._key(provider, performance_id)
        if key in self._seen:
            return
        self._seen.add(key)
        row = {
            "opened_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "provider": provider,
            "show": show,
            "performance_id": performance_id,
            **extra,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        logger.info("tracker: marked %s/%s as opened", provider, performance_id)

    def __len__(self) -> int:
        return len(self._seen)


class NullTracker(Tracker):
    """Used by --force runs: pretends nothing has been opened, but still records new opens."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._seen: set[str] = set()  # intentionally empty

    def _load(self) -> None:
        return
