"""News tone baseline using VADER (general-purpose lexicon, NOT finance-tuned).
Shown as news tone, never as a buy/sell signal."""
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_an = SentimentIntensityAnalyzer()

# VADER knows everyday language, not market jargon. Single words only (its lexicon is
# token-based); scores are on VADER's -4..+4 scale and deliberately moderate.
FINANCE_LEXICON = {
    "surge": 2.5, "surges": 2.5, "surged": 2.5, "soar": 2.5, "soars": 2.5, "rally": 2.0, "rallies": 2.0,
    "beat": 1.8, "beats": 1.8, "upgrade": 2.0, "upgrades": 2.0, "upgraded": 2.0, "outperform": 2.0,
    "buyback": 1.5, "tailwind": 1.5, "tailwinds": 1.5, "profit": 1.5, "profits": 1.5, "record": 1.2, "rebound": 1.5,
    "plunge": -2.8, "plunges": -2.8, "plunged": -2.8, "tumble": -2.3, "tumbles": -2.3, "slump": -2.3,
    "miss": -1.8, "misses": -1.8, "missed": -1.8, "downgrade": -2.0, "downgrades": -2.0, "downgraded": -2.0,
    "underperform": -2.0, "recall": -1.8, "probe": -1.8, "lawsuit": -2.0, "bankruptcy": -3.5, "default": -2.5,
    "headwind": -1.5, "headwinds": -1.5, "layoffs": -2.0, "fraud": -3.2, "shortfall": -2.0, "writedown": -2.2,
    "selloff": -2.3, "bearish": -1.8, "bullish": 1.8, "volatility": -0.8,
}
_an.lexicon.update(FINANCE_LEXICON)


def label(score: float) -> str:
    return "Positive" if score >= 0.05 else "Negative" if score <= -0.05 else "Neutral"


def score_text(text: str) -> float:
    return _an.polarity_scores(text or "")["compound"]


def annotate(articles: list[dict]) -> list[dict]:
    for a in articles:
        s = score_text(f"{a['title']}. {a.get('description', '')}")
        a["tone_score"] = round(s, 3)
        a["tone"] = label(s)
    return articles
