from src.rag.retriever import ArticleIndex
from src.storage import watchlist as wl

ARTS = [
    {"title": "Chipmaker raises guidance", "description": "semiconductor demand strong", "source": "A"},
    {"title": "Oil prices slide", "description": "crude inventories rise", "source": "B"},
    {"title": "Bank cuts rates", "description": "central bank policy", "source": "C"},
]


def test_retrieval_ranks_relevant_first():
    top = ArticleIndex(ARTS).search("semiconductor chip demand", k=2)
    assert top[0][0] == 0 and len(top) == 2


def test_generic_question_keeps_recency_order_and_empty_safe():
    assert [i for i, _ in ArticleIndex(ARTS).search("zzzz qqqq", k=3)] == [0, 1, 2]
    assert ArticleIndex([]).search("anything") == []


def test_watchlist_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(wl, "PATH", tmp_path / "w.json")
    assert wl.load() == []
    assert wl.add("ticker", " aapl ") and not wl.add("ticker", "AAPL")
    assert wl.add("topic", "EV market") and not wl.add("bogus", "x") and not wl.add("topic", "  ")
    assert wl.load()[0] == {"kind": "ticker", "value": "AAPL"}
    wl.remove("ticker", "AAPL")
    assert [i["value"] for i in wl.load()] == ["EV market"]
