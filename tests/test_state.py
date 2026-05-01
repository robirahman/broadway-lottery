import json

from broadway_lottery.state import NullTracker, Tracker


def test_empty_state_file_no_seen(tmp_path):
    t = Tracker(tmp_path / "opened.jsonl")
    assert not t.is_opened("broadway_direct", "1234")
    assert len(t) == 0


def test_mark_persists_across_instances(tmp_path):
    path = tmp_path / "opened.jsonl"
    t1 = Tracker(path)
    t1.mark(provider="broadway_direct", show="Wicked", performance_id="1088657",
            url="https://example.com/?lottery=1088657")
    assert t1.is_opened("broadway_direct", "1088657")

    t2 = Tracker(path)
    assert t2.is_opened("broadway_direct", "1088657")
    assert len(t2) == 1


def test_mark_idempotent(tmp_path):
    path = tmp_path / "opened.jsonl"
    t = Tracker(path)
    t.mark(provider="lucky_seat", show="BoM", performance_id="bom:2026-04-28")
    t.mark(provider="lucky_seat", show="BoM", performance_id="bom:2026-04-28")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1


def test_different_providers_dont_collide(tmp_path):
    t = Tracker(tmp_path / "opened.jsonl")
    t.mark(provider="broadway_direct", show="X", performance_id="123")
    assert t.is_opened("broadway_direct", "123")
    assert not t.is_opened("lucky_seat", "123")


def test_corrupt_line_is_skipped(tmp_path):
    path = tmp_path / "opened.jsonl"
    path.write_text(
        '{"provider":"broadway_direct","performance_id":"1"}\n'
        'this is not valid json\n'
        '{"provider":"lucky_seat","performance_id":"x"}\n',
        encoding="utf-8",
    )
    t = Tracker(path)
    assert t.is_opened("broadway_direct", "1")
    assert t.is_opened("lucky_seat", "x")
    assert len(t) == 2


def test_extras_round_trip_in_jsonl(tmp_path):
    path = tmp_path / "opened.jsonl"
    t = Tracker(path)
    t.mark(provider="broadway_direct", show="Wicked", performance_id="42",
           url="https://x", performance="04/28/26 7:00 PM")
    row = json.loads(path.read_text(encoding="utf-8").strip())
    assert row["url"] == "https://x"
    assert row["performance"] == "04/28/26 7:00 PM"
    assert row["show"] == "Wicked"
    assert "opened_at" in row


def test_null_tracker_pretends_empty(tmp_path):
    path = tmp_path / "opened.jsonl"
    Tracker(path).mark(provider="broadway_direct", show="X", performance_id="1")
    nt = NullTracker(path)
    assert not nt.is_opened("broadway_direct", "1")
    nt.mark(provider="broadway_direct", show="X", performance_id="2")
    # NullTracker still records new opens to the same file
    assert path.read_text(encoding="utf-8").count("\n") == 2
