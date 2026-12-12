from unittest.mock import patch

import pytest

from src.ingestion import news_service as ns


def _resp(articles):
    return {"status": "ok", "articles": articles}


def test_filters_bad_records_and_fills_missing():
    arts = [
        {"title": "Good", "url": "https://x.com/a", "source": {"name": "X"}, "publishedAt": "2026-01-01T00:00:00Z", "description": None},
        {"title": "", "url": "https://x.com/b"},
        {"title": "Bad url", "url": "notaurl"},
    ]
    with patch.object(ns.NewsApiClient, "get_everything", return_value=_resp(arts)):
        out = ns.get_news_articles("q")
    assert len(out) == 1 and out[0]["description"] == "No description available"


def test_empty_results():
    with patch.object(ns.NewsApiClient, "get_everything", return_value=_resp([])):
        assert ns.get_news_articles("q") == []


def test_error_is_sanitized():
    with patch.object(ns.NewsApiClient, "get_everything", side_effect=RuntimeError("key=SECRET")):
        with pytest.raises(ns.NewsError) as e:
            ns.get_news_articles("q")
    assert "SECRET" not in str(e.value)


def test_summary_has_source_ids():
    s = ns.summarize_articles([{"title": "T", "source": "S", "published_at": "d", "description": "x", "url": "https://u"}])
    assert s.startswith("[S1]")
