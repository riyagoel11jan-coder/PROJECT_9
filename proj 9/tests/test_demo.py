import pytest

from src import demo


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("NEWS_API_KEY", "")


def test_no_keys_needed():
    from config import get_settings
    assert get_settings().missing() == []


def test_news_is_labelled_fictional_and_deterministic():
    from src.ingestion.news_service import get_news_articles
    a = get_news_articles("chips", page_size=5)
    assert len(a) == 5 and all(x["source"] == "Demo Wire" and "example.com" in x["url"] for x in a)
    assert [x["title"] for x in a] == [x["title"] for x in get_news_articles("chips", page_size=5)]


def test_report_has_five_sections_and_valid_citations():
    from langchain_config import stream_report
    from src.ingestion.news_service import get_summary
    from src.rag import citations
    summ, arts = get_summary("ai", page_size=4)
    txt = "".join(stream_report("ai", summ))
    for h in ("Executive Summary", "Key News Developments", "Implications", "Risks", "Sources and Links"):
        assert h in txt
    assert "Demo mode" in txt
    cited, bad, _ = citations.check(txt, set(range(1, len(arts) + 1)))
    assert cited and not bad


def test_answer_cites_a_source():
    from langchain_config import stream_answer
    ctx = "[S1] Title: Northwind beats estimates\nSource: x\nPublished: 2026-01-01\nDescription: d\nURL: https://example.com/demo/1"
    out = "".join(stream_answer("Did Northwind beat estimates?", "", ctx))
    assert "[S1]" in out


def test_prices_and_quotes():
    from src.analytics import live, market
    df = market.fetch_prices("RELIANCE.NS", "1y")
    assert len(df) > 200 and (df["High"] >= df["Low"]).all()
    q = live.quote("RELIANCE.NS")
    assert q["currency"] == "INR" and q["high"] >= q["low"]
    assert live.quote("AAPL")["currency"] == "USD"
    assert live.intraday("AAPL").shape[0] > 100


def test_health_checks_do_not_call_network():
    from src.utils import health
    assert health.check_groq()["ok"] and health.check_news()["ok"]
