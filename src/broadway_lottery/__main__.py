from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .runner import run

ET = ZoneInfo("America/New_York")


def _setup_logging(repo_root: Path) -> None:
    log_dir = repo_root / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / f"{datetime.now(ET).date().isoformat()}.log"
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers.clear()

    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(logging.Formatter(fmt))
    root.addHandler(fh)

    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(logging.Formatter(fmt))
    root.addHandler(sh)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="broadway-lottery")
    parser.add_argument("--profile", type=Path, default=Path("profile.yaml"))
    parser.add_argument("--shows",   type=Path, default=Path("shows.yaml"))
    parser.add_argument("--root",    type=Path, default=Path.cwd(),
                        help="Repo root for logs/ and browser-profile/")
    parser.add_argument("--only",    metavar="PROVIDER",
                        help="Only run shows from this provider (e.g. broadway_direct)")
    parser.add_argument("--show",    metavar="NAME_OR_SLUG",
                        help="Only run a single show by name or slug")
    parser.add_argument("--ignore-window", action="store_true",
                        help="Run regardless of entry window (for testing)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Prefill and close the browser immediately")
    parser.add_argument("--force", action="store_true",
                        help="Re-prefill performances already in the state log")
    args = parser.parse_args(argv)

    _setup_logging(args.root)

    return asyncio.run(run(
        profile_path=args.profile,
        shows_path=args.shows,
        repo_root=args.root,
        only_provider=args.only,
        only_show=args.show,
        ignore_window=args.ignore_window,
        dry_run=args.dry_run,
        force=args.force,
    ))


if __name__ == "__main__":
    sys.exit(main())
