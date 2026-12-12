import numpy as np
import pandas as pd
import pytest

from src.analytics import market as mk
from src.analytics.sentiment import annotate, label, score_text


def test_sentiment_direction_and_labels():
    assert score_text("Record profits, excellent growth and strong demand") > 0.05
    assert score_text("Company faces fraud probe, losses and bankruptcy fears") < -0.05
    assert label(0.0) == "Neutral" and label(0.5) == "Positive" and label(-0.5) == "Negative"
    a = annotate([{"title": "Great results", "description": "Wonderful quarter"}])[0]
    assert a["tone"] == "Positive" and "tone_score" in a


def _df(prices):
    return pd.DataFrame({"Close": prices}, index=pd.date_range("2026-01-01", periods=len(prices)))


def test_metrics_hand_checked():
    m = mk.metrics(_df([100, 110, 99, 120]))
    assert m["total_return"] == pytest.approx(0.2)
    assert m["max_drawdown"] == pytest.approx(99 / 110 - 1)
    r = np.array([0.10, -0.10, 120 / 99 - 1])
    assert m["ann_vol"] == pytest.approx(r.std(ddof=1) * np.sqrt(252))
    assert m["sharpe"] == pytest.approx(r.mean() * 252 / (r.std(ddof=1) * np.sqrt(252)))


def test_metrics_insufficient_data_returns_none():
    m = mk.metrics(_df([100]))
    assert m["total_return"] is None and m["sharpe"] is None


def test_sma_rsi_and_normalize():
    s = pd.Series(range(1, 31), dtype=float)
    assert mk.sma(s, 5).iloc[4] == 3.0 and np.isnan(mk.sma(s, 5).iloc[3])
    assert mk.rsi(s).dropna().iloc[-1] == pytest.approx(100.0)  # monotonic rise
    n = mk.normalize({"A": pd.Series([10, 20]), "B": pd.Series([5, 5])})
    assert list(n.iloc[0]) == [100, 100] and list(n.iloc[1]) == [200, 100]
