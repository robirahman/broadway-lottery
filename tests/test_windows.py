from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from broadway_lottery.config import Show
from broadway_lottery.windows import is_open_now

ET = ZoneInfo("America/New_York")


def at(y, m, d, h, minute=0):
    return datetime(y, m, d, h, minute, tzinfo=ET)


def show(provider: str, **kwargs) -> Show:
    return Show(name="Test", provider=provider, slug="test", **kwargs)


# --- Default windows: every provider is treated as always-open by default.
# Provider-side page checks are the real gate; the window only exists so users
# can *restrict* runs via per-show `window:` override.

@pytest.mark.parametrize("provider", ["broadway_direct", "lucky_seat", "telecharge", "hamilton"])
@pytest.mark.parametrize("hh", [0, 6, 11, 14, 16, 20, 23])
def test_default_window_always_open(provider, hh):
    assert is_open_now(show(provider), at(2026, 4, 28, hh, 0))


# --- Per-show overrides ---

def test_window_override_restricts_morning_only():
    s = show("broadway_direct", window={"opens": "08:00", "closes": "12:00"})
    assert is_open_now(s, at(2026, 4, 28, 9, 0))
    assert not is_open_now(s, at(2026, 4, 28, 7, 0))
    assert not is_open_now(s, at(2026, 4, 28, 13, 0))


def test_window_override_wraps_midnight():
    s = show("broadway_direct", window={"opens": "20:00", "closes": "08:00"})
    assert is_open_now(s, at(2026, 4, 28, 23, 0))
    assert is_open_now(s, at(2026, 4, 28, 1, 0))
    assert not is_open_now(s, at(2026, 4, 28, 12, 0))


def test_window_override_just_opened():
    s = show("broadway_direct", window={"opens": "10:00", "closes": "12:00"})
    assert is_open_now(s, at(2026, 4, 28, 10, 0))


def test_window_override_just_closed():
    s = show("broadway_direct", window={"opens": "10:00", "closes": "12:00"})
    assert not is_open_now(s, at(2026, 4, 28, 12, 0))


def test_window_override_days_excludes():
    # 2026-04-15 is Wednesday. Restrict to Mon/Tue → excluded.
    s = show("lucky_seat", window={"opens": "00:00", "closes": "23:59",
                                   "days": ["mon", "tue"]})
    assert not is_open_now(s, at(2026, 4, 15, 12, 0))


def test_window_override_days_includes():
    s = show("lucky_seat", window={"opens": "00:00", "closes": "23:59",
                                   "days": ["wed"]})
    assert is_open_now(s, at(2026, 4, 15, 12, 0))


# --- DST: zoneinfo handles correctly ---

def test_dst_spring_forward_is_in_window():
    s = show("broadway_direct", window={"opens": "08:00", "closes": "12:00"})
    # 2026-03-08 is spring-forward; 9 AM EDT is unambiguous.
    assert is_open_now(s, at(2026, 3, 8, 9, 0))


def test_dst_fall_back_is_in_window():
    s = show("broadway_direct", window={"opens": "08:00", "closes": "12:00"})
    assert is_open_now(s, at(2026, 11, 1, 9, 0))


# --- UTC input normalization ---

def test_utc_input_normalized():
    s = show("broadway_direct", window={"opens": "08:00", "closes": "12:00"})
    # 14:00 UTC = 10:00 ET in EDT — inside an 08:00–12:00 window.
    utc_now = datetime(2026, 4, 28, 14, 0, tzinfo=ZoneInfo("UTC"))
    assert is_open_now(s, utc_now)
    # 18:00 UTC = 14:00 ET — outside.
    utc_late = datetime(2026, 4, 28, 18, 0, tzinfo=ZoneInfo("UTC"))
    assert not is_open_now(s, utc_late)


# --- Unknown provider: fail open ---

def test_unknown_provider_fail_open():
    s = Show(name="X", provider="custom-thing", url="https://example.com")
    assert is_open_now(s, at(2026, 4, 28, 12, 0))
