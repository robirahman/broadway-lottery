from __future__ import annotations

from . import broadway_direct, hamilton, lucky_seat, telecharge

REGISTRY = {
    "broadway_direct": broadway_direct,
    "lucky_seat": lucky_seat,
    "telecharge": telecharge,
    "hamilton": hamilton,
}


def get(provider: str):
    if provider not in REGISTRY:
        raise KeyError(f"Unknown provider: {provider!r}. Known: {sorted(REGISTRY)}")
    return REGISTRY[provider]
