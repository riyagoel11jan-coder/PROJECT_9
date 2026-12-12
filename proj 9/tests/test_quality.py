from src.analytics.sentiment import score_text
from src.rag.grounding import ungrounded, warning

SRC = "[S1] Revenue rose 12% to 4.2 billion. Buyback of 500 million. Shares fell 1,200 points."


def test_finance_direction():
    assert score_text("Shares surge as company beats estimates after upgrade") > 0.3
    assert score_text("Stock plunges after probe, downgrade and recall") < -0.3
    assert score_text("Firm files for bankruptcy") < -0.3


def test_grounded_numbers_pass():
    ans = "1. Executive Summary\nRevenue rose 12% [S1] to 4.2 billion in 2026; buyback of 500 million; 1200 points."
    assert ungrounded(ans, SRC) == []
    assert warning(ans, SRC) is None


def test_invented_number_flagged():
    assert ungrounded("Revenue rose 15% [S1].", SRC) == ["15"]
    assert "15" in warning("Revenue rose 15% [S1].", SRC)


def test_ignores_citation_ids_years_and_list_numbers():
    assert ungrounded("2. Key News [S3] in 2025", SRC) == []
