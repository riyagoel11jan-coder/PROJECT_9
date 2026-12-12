import io
from unittest.mock import patch

import pytest

from src.analytics import entities, portfolio
from src.ingestion import news_service as ns
from src.rag import citations, documents, evaluate
from src.reporting import briefing


# ---------------------------------------------------------------- news cache
def _resp():
    return {"status": "ok", "articles": [{"title": "T", "url": "https://x.com/a", "source": {"name": "S"},
                                          "publishedAt": "2026-01-01T00:00:00Z", "description": "d"}]}


def test_cache_hits_bypass_and_isolation():
    ns.clear_cache()
    with patch.object(ns.NewsApiClient, "get_everything", return_value=_resp()) as m:
        a = ns.get_news_articles("q1")
        a[0]["tone"] = "mutated"                     # caller mutation must not poison the cache
        b = ns.get_news_articles("q1")
        assert m.call_count == 1 and "tone" not in b[0]
        ns.get_news_articles("q1", use_cache=False)
        assert m.call_count == 2
        ns.get_news_articles("q1", page_size=5)       # different params -> different key
        assert m.call_count == 3
    ns.clear_cache()


# ---------------------------------------------------------------- citations
def test_citation_check():
    cited, bad, warn = citations.check("A [S1] and B [S9]", {1, 2})
    assert cited == {1, 9} and bad == [9] and "S9" in warn
    assert citations.check("Plain.", {1})[2].startswith("No citations")
    assert citations.check("ok [D2]", {2}, "D")[2] is None


# ---------------------------------------------------------------- documents
def _pdf(pages):
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for t in pages:
        c.drawString(72, 750, t)
        c.showPage()
    c.save()
    return buf.getvalue()


def test_pdf_extract_chunk_and_search():
    pages = documents.extract_pages(_pdf(["Revenue grew twelve percent in fiscal year.", "Risk factors include currency volatility."]), "r.pdf")
    assert [p for p, _ in pages] == [1, 2]
    chunks = documents.chunk_pages(pages, "r.pdf")
    top = documents.ChunkIndex(chunks).search("currency risk", k=1)[0][0]
    assert chunks[top]["page"] == 2 and chunks[top]["doc"] == "r.pdf"


def test_document_errors_and_txt():
    with pytest.raises(documents.DocumentError):
        documents.extract_pages(b"x", "a.exe")
    with pytest.raises(documents.DocumentError):
        documents.extract_pages(b"not a pdf", "a.pdf")
    with pytest.raises(documents.DocumentError):
        documents.extract_pages(b"x" * (documents.MAX_BYTES + 1), "a.txt")
    assert documents.extract_pages("hello world".encode(), "n.txt") == [(1, "hello world")]
    assert documents.extract_pages(b"   ", "n.txt") == []


def test_chunks_do_not_cross_pages_and_overlap():
    ch = documents.chunk_pages([(1, "a" * 2000), (2, "b" * 100)], "d", size=900, overlap=150)
    assert all(set(c["text"]) <= {"a"} for c in ch if c["page"] == 1)
    assert len([c for c in ch if c["page"] == 1]) == 3 and ch[-1]["page"] == 2


# ---------------------------------------------------------------- entities
def test_entity_detection():
    arts = [{"title": "Nvidia and AMD rally; $TSLA slips", "description": "Reliance Industries eyes expansion."},
            {"title": "Nvidia beats estimates", "description": "Apple pie recipes trend. Admiral Insurance."}]
    d = {r["symbol"]: r for r in entities.detect(arts)}
    assert d["NVDA"]["articles"] == 2 and d["AMD"]["articles"] == 1 and d["TSLA"]["name"] == "TSLA"
    assert d["RELIANCE.NS"]["name"] == "Reliance"
    assert "AMD" in d and "MS" not in d  # 'Admiral' must not match 'AMD'/'MS'
    assert entities.detect([{"title": "amd lowercase", "description": ""}]) == []  # short names are case-sensitive


# ---------------------------------------------------------------- portfolio
def test_portfolio_clean_and_compute():
    rows, skipped = portfolio.clean([{"symbol": "aapl", "qty": 10, "cost": 100}, {"symbol": "", "qty": 1, "cost": 1},
                                     {"symbol": "X", "qty": -1, "cost": 1}, {"symbol": "Y", "qty": "abc", "cost": 1},
                                     {"symbol": "TCS.NS", "qty": 5, "cost": 3000}, {"symbol": "ZZ", "qty": 2, "cost": 10}])
    assert skipped == 3 and [r["symbol"] for r in rows] == ["AAPL", "TCS.NS", "ZZ"]
    quotes = {"AAPL": dict(last=110.0, change=2.0, pct=1.8, currency="USD"),
              "TCS.NS": dict(last=3300.0, change=-30.0, pct=-0.9, currency="INR")}
    out, tot = portfolio.compute(rows, quotes)
    a = out[0]
    assert a["value"] == 1100 and a["pnl"] == 100 and a["pnl_pct"] == pytest.approx(10.0) and a["day_pnl"] == 20
    assert set(tot) == {"USD", "INR"} and tot["INR"]["pnl"] == 1500 and tot["INR"]["day_pnl"] == -150  # never mixed
    assert out[0]["weight"] == 100.0
    z = out[2]
    assert z["value"] is None and z["pnl"] is None  # no quote -> not guessed


# ---------------------------------------------------------------- briefing
def test_briefing_escapes_and_handles_empty():
    sec = [dict(title="<b>X</b>", kind="topic", quote=dict(last=10.5, pct=-1.2, currency="USD"),
                articles=[dict(title="<script>1</script>", url="javascript:alert(1)", source="S&P",
                               published_at="2026-12-01T10:00:00Z", tone="Negative", tone_score=-0.5)])]
    h = briefing.render_html(sec, "now")
    assert "<script>" not in h and "javascript:" not in h and "&lt;b&gt;X" in h and "-1.20%" in h and "-0.50" in h
    assert "Watchlist is empty" in briefing.render_html([], "now")
    assert "No articles found" in briefing.render_html([dict(title="T", kind="topic", articles=[])], "now")


# ---------------------------------------------------------------- retrieval eval
def test_retrieval_eval_set_meets_threshold():
    data = evaluate.load()
    rate, misses = evaluate.hit_rate(data["articles"], data["cases"], k=3)
    assert rate >= 0.9, [m["question"] for m in misses]
