import pytest

from src.storage import alerts
from src.utils import notify
from src.utils.logger import redact


@pytest.fixture(autouse=True)
def tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(alerts, "PATH", tmp_path / "alerts.json")


def test_persist_and_fire_once():
    assert alerts.add("aapl", "above", 100) and alerts.add("TCS.NS", "below", 50)
    assert not alerts.add("", "above", 1) and not alerts.add("X", "sideways", 1) and not alerts.add("X", "above", 0)
    hits = alerts.evaluate({"AAPL": {"last": 101.0}, "TCS.NS": {"last": 60.0}})
    assert [(a["sym"], p) for a, p in hits] == [("AAPL", 101.0)]
    assert alerts.evaluate({"AAPL": {"last": 105.0}}) == []  # already fired, survives reload
    assert [a["fired"] for a in alerts.load()] == [True, False]


def test_corrupt_file_is_empty(tmp_path):
    alerts.PATH.write_text("{nope")
    assert alerts.load() == []


def test_telegram_off_by_default_and_token_redacted(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert notify.send_telegram("hi") is False
    tok = "123456789:AAH_abcdefghijklmnop"
    assert tok not in redact(f"POST https://api.telegram.org/bot{tok}/sendMessage")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", tok)
    assert tok not in redact(f"err {tok}")


def test_no_log_event_call_passes_reserved_level_kwarg():
    import pathlib, re
    root = pathlib.Path(__file__).resolve().parents[1]
    for f in [*root.glob("pages/*.py"), *root.glob("scripts/*.py"), *root.glob("src/**/*.py")]:
        for m in re.finditer(r"log_event\((?:[^()]|\([^()]*\))*\)", f.read_text(encoding="utf-8")):
            assert not re.search(r"[,(]\s*level=", m.group(0)), f"{f.name}: {m.group(0)[:80]}"
