"""Plain-English definitions for terms used in the app. Static text, no data."""
TERMS = {
    "News tone": ("Sentiment", "A rough score from -1 (very negative wording) to +1 (very positive) based on the words in a headline and summary. It measures wording, not whether the news is true or whether a price will move."),
    "Citation [S1]": ("Using the AI", "A tag pointing to the numbered source article a statement came from. Open that article to check it. Tags like [D2] point to passages of your uploaded document."),
    "Verify these figures": ("Using the AI", "A warning that a number in the answer does not appear in the sources. It may be invented or calculated; check before relying on it."),
    "Grounded answer": ("Using the AI", "An answer limited to the retrieved sources, instead of the AI's general memory."),
    "Temperature": ("Using the AI", "How adventurous the AI is. Low values are steadier and more factual; high values vary more."),
    "Delayed quote": ("Markets", "A price shown after a delay (often about 15 minutes). Fine for tracking, not for split-second trading."),
    "Intraday": ("Markets", "Price movement within a single day, shown minute by minute or in small steps."),
    "Candlestick": ("Markets", "A bar showing a period's open, high, low and close. Green usually means it closed higher than it opened."),
    "SMA (moving average)": ("Markets", "The average closing price over the last N days. It smooths noise; price above the line is often read as an uptrend."),
    "RSI": ("Markets", "A 0-100 gauge of recent momentum. Above 70 is often called overbought, below 30 oversold. These are rules of thumb, not predictions."),
    "Volatility": ("Risk", "How much a price swings. Higher volatility means bigger ups and downs."),
    "Drawdown": ("Risk", "The fall from a previous peak to a later low. A -30% maximum drawdown means it once lost 30% from its high."),
    "Sharpe ratio": ("Risk", "Return earned per unit of risk. Higher is better; compare only over similar periods."),
    "Portfolio P/L": ("Portfolio", "Profit or loss: current value minus what you paid. Shown per currency because currencies are not mixed."),
    "Allocation": ("Portfolio", "How your money is split across holdings, as percentages."),
    "Ticker symbol": ("Markets", "A short code for a listed company, e.g. AAPL (Apple) or RELIANCE.NS (Reliance on India's NSE)."),
    "Buyback": ("Business", "A company buying its own shares, which can raise the value of each remaining share."),
    "Guidance": ("Business", "A company's own forecast of its coming revenue or profit."),
    "Headwind / tailwind": ("Business", "A factor working against (headwind) or for (tailwind) a company's results."),
    "Upgrade / downgrade": ("Business", "An analyst raising or lowering their rating or target for a company."),
    "Regulatory probe": ("Business", "An official investigation by a regulator. It does not mean wrongdoing has been proven."),
    "Not investment advice": ("Important", "Everything here is for information only. Prices are delayed, tone scores are rough and AI can be wrong. Check sources and consult a qualified adviser before investing."),
}


def search(q: str = "", category: str = "All") -> dict:
    q = q.strip().lower()
    return {k: v for k, v in TERMS.items()
            if (category == "All" or v[0] == category) and (not q or q in k.lower() or q in v[1].lower())}


def categories() -> list[str]:
    return sorted({v[0] for v in TERMS.values()})
