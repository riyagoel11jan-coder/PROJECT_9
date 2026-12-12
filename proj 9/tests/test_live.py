import pandas as pd
import pytest

from src.analytics import live
from src.ui.theme import ticker_strip


def test_calc_change_and_missing():
    assert live.calc_change(110, 100) == (10, pytest.approx(10.0))
    assert live.calc_change(None, 100) == (None, None)
    assert live.calc_change(100, 0) == (None, None)


def test_range_pos_clamps_and_none():
    assert live.range_pos(15, 10, 20) == 50.0
    assert live.range_pos(25, 10, 20) == 100.0
    assert live.range_pos(5, 10, 20) == 0.0
    assert live.range_pos(10, 10, 10) is None and live.range_pos(None, 1, 2) is None


def test_staleness():
    now = pd.Timestamp.now(tz="Asia/Kolkata")
    fresh = pd.DataFrame({"Close": [1]}, index=[now - pd.Timedelta(minutes=5)])
    old = pd.DataFrame({"Close": [1]}, index=[now - pd.Timedelta(hours=20)])
    assert 4.5 < live.staleness_minutes(fresh) < 6
    assert live.staleness_minutes(old) > live.LIVE_MAX_AGE_MIN
    assert live.staleness_minutes(pd.DataFrame()) is None


def test_get_quotes_isolates_failures(monkeypatch):
    monkeypatch.setattr(live, "quote", lambda s: None if s == "BAD" else {"symbol": s})
    out = live.get_quotes(["AAPL", "BAD", "AAPL", ""])
    assert out == {"AAPL": {"symbol": "AAPL"}, "BAD": None}


def test_ticker_strip_skips_missing_and_shows_direction():
    html = ticker_strip([("UP", {"last": 10, "pct": 1.5}), ("DN", {"last": 5, "pct": -2.0}), ("NA", None),
                         ("NP", {"last": 1, "pct": None})])
    assert "▲" in html and "▼" in html and "NA" not in html and "NP" not in html
    assert ticker_strip([("X", None)]) == ""
