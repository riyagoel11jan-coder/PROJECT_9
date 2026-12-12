import logging
import re
from datetime import datetime, timedelta, timezone

import pytest

from src.utils import logger as lg
from src.utils import logparse, timefmt


@pytest.fixture
def fresh(tmp_path, monkeypatch):
    """Isolated logger writing to tmp_path."""
    monkeypatch.setattr(lg, "LOG_DIR", tmp_path)
    monkeypatch.setattr(lg, "LOG_FILE", tmp_path / "app.log")
    name = f"t{tmp_path.name}"
    log = lg.get_logger(name)
    yield log, tmp_path / "app.log"
    for h in list(log.handlers):
        h.close()
        log.removeHandler(h)


def test_line_format_has_iso_timestamp_with_offset_and_rid(fresh):
    log, f = fresh
    lg.set_context("abc12345-3")
    lg.log_event(log, "unit", n=2, q="two words")
    line = f.read_text().strip()
    assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{2}:\d{2} \| INFO \| abc12345-3 \| event=unit n=2 q=\"two words\"$", line)


def test_secrets_are_redacted(fresh, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "supersecretvalue123")
    log, f = fresh
    log.warning("failed with key supersecretvalue123 and api_key=abc999 header Authorization: Bearer1 gsk_abcdefgh12345678")
    txt = f.read_text()
    assert "supersecretvalue123" not in txt and "abc999" not in txt and "gsk_abcdefgh" not in txt and "***" in txt


def test_multiline_messages_stay_single_line(fresh):
    log, f = fresh
    log.error("boom\nTraceback line2")
    assert len(f.read_text().strip().splitlines()) == 1


def test_timed_ok_and_error(fresh):
    log, f = fresh
    with lg.timed(log, "work", model="m") as ex:
        ex["n"] = 5
    with pytest.raises(ValueError):
        with lg.timed(log, "bad"):
            raise ValueError("x")
    df = logparse.read_logs(f)
    ok = df[df.event == "work"].iloc[0]
    bad = df[df.event == "bad"].iloc[0]
    assert ok.status == "ok" and ok.dur_ms >= 0 and "n=5" in ok.message
    assert bad.status == "error" and bad.level == "WARNING" and "err=ValueError" in bad.message


def test_parse_roundtrip_and_garbage():
    r = logparse.parse_line('2026-12-10T11:19:03.512+05:30 | INFO | s-1 | event=x dur_ms=12 q="a b"')
    assert r["event"] == "x" and r["dur_ms"] == "12" and r["rid"] == "s-1"
    assert logparse.parse_line("not a log line") is None


def test_read_logs_includes_rotated_and_sorts_newest_first(tmp_path):
    cur, old = tmp_path / "app.log", tmp_path / "app.log.1"
    old.write_text("2026-12-09T10:00:00.000+05:30 | INFO | a-1 | event=old\n")
    cur.write_text("2026-12-10T10:00:00.000+05:30 | ERROR | a-2 | event=new\njunk\n")
    df = logparse.read_logs(cur)
    assert list(df.event) == ["new", "old"]
    assert logparse.read_logs(tmp_path / "missing.log").empty


def test_q_repr_respects_flag(monkeypatch):
    monkeypatch.setenv("LOG_QUERIES", "false")
    assert lg.q_repr("Reliance Industries") == "<19 chars>"
    monkeypatch.setenv("LOG_QUERIES", "true")
    assert lg.q_repr("x" * 100).endswith("…") and len(lg.q_repr("x" * 100)) == 81


def test_timefmt():
    assert timefmt.parse_iso("2026-12-01T10:00:00Z").utcoffset() == timedelta(0)
    assert timefmt.parse_iso("garbage") is None and timefmt.parse_iso(None) is None
    now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    ago = lambda **k: timefmt.ago(now - timedelta(**k), now)  # noqa: E731
    assert ago(seconds=10) == "just now" and ago(minutes=5) == "5 min ago"
    assert ago(hours=3) == "3 h ago" and ago(days=1) == "1 day ago" and ago(days=3) == "3 days ago"
    assert timefmt.local_str("2026-12-01T10:00:00Z") != "n/a" and timefmt.local_str("x") == "n/a"
