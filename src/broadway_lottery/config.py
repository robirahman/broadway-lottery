from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class Profile:
    first_name: str
    last_name: str
    email: str
    zip_code: str = ""
    birthdate: str = ""
    country: str = "United States"
    phone: str = ""
    num_tickets: int = 2

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class Show:
    name: str
    provider: str
    slug: str = ""
    url: str = ""
    enabled: bool = True
    num_tickets: int | None = None
    window: dict[str, Any] | None = None

    @property
    def entry_url(self) -> str:
        if self.url:
            return self.url
        if self.provider == "broadway_direct":
            return f"https://lottery.broadwaydirect.com/show/{self.slug}/"
        if self.provider == "lucky_seat":
            return f"https://luckyseat.com/shows/{self.slug}/"
        if self.provider == "telecharge":
            return f"https://rush.telecharge.com/{self.slug}/" if self.slug else "https://rush.telecharge.com/"
        if self.provider == "hamilton":
            return "https://hamiltonmusical.com/new-york/lottery/"
        raise ValueError(f"No URL for show {self.name!r} (provider={self.provider!r})")

    def tickets(self, profile_default: int) -> int:
        return self.num_tickets if self.num_tickets is not None else profile_default


def load_profile(path: Path | str) -> Profile:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    allowed = {f.name for f in Profile.__dataclass_fields__.values()}
    return Profile(**{k: v for k, v in data.items() if k in allowed})


def load_shows(path: Path | str) -> list[Show]:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    out: list[Show] = []
    for raw in data.get("shows", []) or []:
        out.append(Show(
            name=raw["name"],
            provider=raw["provider"],
            slug=raw.get("slug", ""),
            url=raw.get("url", ""),
            enabled=raw.get("enabled", True),
            num_tickets=raw.get("num_tickets"),
            window=raw.get("window"),
        ))
    return out
