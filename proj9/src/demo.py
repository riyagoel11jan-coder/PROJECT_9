"""Demo mode: runs the whole app with NO API keys and NO network.

Everything here is FICTIONAL sample data (made-up companies, made-up prices) and the
"AI" text is produced by simple extractive rules, not a language model. The UI shows a
banner whenever demo mode is on so nobody mistakes it for real research.
"""
import hashlib
import math
import os
import re
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

LABEL = "DEMO DATA (fictional) - not real news, prices or AI output"


def enabled() -> bool:
    return os.getenv("DEMO_MODE", "").strip().lower() in ("1", "true", "yes", "on")


def _seed(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


# ---- news -------------------------------------------------------------------------
_TEMPLATES = [
    ("{c} beats quarterly estimates as demand surges", "{c} reported quarterly revenue of 4.2 billion, up 12% year over year, ahead of analyst forecasts. Management raised full-year guidance."),
    ("{c} faces regulatory probe over pricing practices", "Regulators opened a probe into {c}. The company said it would cooperate; analysts flagged headwinds for margins."),
    ("Analysts upgrade {c} after strong product launch", "Two brokerages upgrade {c} citing tailwinds from a new product line. Targets were raised by 8%."),
    ("{c} announces 500 million buyback and cost cuts", "{c} unveiled a 500 million share buyback and plans to cut costs by 3%. Shares rose in early trading."),
    ("{c} warns of supply-chain risks in coming quarter", "{c} cautioned that component shortages could weigh on output next quarter. It still expects growth of 5%."),
    ("{c} signs multi-year partnership with Fabrikam Cloud", "{c} agreed a multi-year deal with Fabrikam Cloud, expanding its enterprise footprint across 3 regions."),
]
_COMPANIES = ["Northwind Semiconductors", "Contoso Motors", "Fabrikam Cloud", "Adventure Works Energy", "Tailspin Pharma"]


def articles(query: str, n: int = 8) -> list[dict]:
    """Deterministic fictional articles; the query only picks which companies are featured."""
    rnd = np.random.default_rng(_seed("news", query.lower().strip()))
    q = query.strip().title()[:40] or "Markets"
    now = datetime.now(timezone.utc).replace(microsecond=0)
    out = []
    for i in range(min(n, 12)):
        c = _COMPANIES[int(rnd.integers(len(_COMPANIES)))] if i else q
        t, d = _TEMPLATES[(i + int(rnd.integers(len(_TEMPLATES)))) % len(_TEMPLATES)]
        out.append({
            "title": t.format(c=c), "description": d.format(c=c), "source": "Demo Wire",
            "published_at": (now - timedelta(hours=3 * i + 1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "url": f"https://example.com/demo/{i + 1}",
        })
    return out


# ---- text "AI" ---------------------------------------------------------------------
_BANNER = "> **Demo mode:** extractive summary written by simple rules from fictional sample articles. No AI model was used.\n\n"


def _blocks(summaries: str) -> list[dict]:
    out = []
    for m in re.finditer(r"\[([SDAB]?\d+)\]\s*(?:\((.*?)\)\s*)?(?:Title:\s*(.*?)\n.*?Published:\s*(.*?)\n.*?URL:\s*(\S+)|(.*?)(?=\n\n\[|\Z))", summaries, re.S):
        out.append(dict(id=m.group(1), title=(m.group(3) or "").strip(), date=(m.group(4) or "")[:10],
                        url=m.group(5) or "", text=(m.group(6) or "").strip()))
    return out


def report(query: str, summaries: str) -> str:
    bl = [b for b in _blocks(summaries) if b["title"]]
    if not bl:
        return _BANNER + "Insufficient evidence in the retrieved articles."
    top = ", ".join(f"{b['title']} [S{b['id'].lstrip('S')}]" for b in bl[:2])
    dev = "\n".join(f"- {b['date']}: {b['title']} [S{b['id'].lstrip('S')}]" for b in bl)
    links = "\n".join(f"- {b['url']}" for b in bl)
    return (f"{_BANNER}## 1. Executive Summary\nCoverage of **{query}** in the sample set centres on: {top}.\n\n"
            f"## 2. Key News Developments\n{dev}\n\n"
            "## 3. Potential Business / Market Implications\n*Interpretation (demo rule-based):* "
            "positive items (beats, upgrades, buybacks) may support sentiment; probes and supply warnings may weigh on it.\n\n"
            "## 4. Risks and Uncertainties\nSample data is fictional and small; nothing here is a forecast.\n\n"
            f"## 5. Sources and Links\n{links}\n\n*Not investment advice.*")


def _best_blocks(question: str, context: str, k: int = 2) -> list[dict]:
    words = set(re.findall(r"[a-z]{4,}", question.lower()))
    bl = _blocks(context) or []
    scored = sorted(bl, key=lambda b: -len(words & set(re.findall(r"[a-z]{4,}", (b["title"] + " " + b["text"]).lower()))))
    return scored[:k]


def answer(question: str, context: str):
    best = _best_blocks(question, context)
    if not best:
        return "The provided sources do not contain enough information to answer that. (Demo mode)"
    return "Demo mode (rule-based, no AI): the most relevant sources say: " + " ".join(
        f"{(b['title'] or b['text'][:160]).rstrip('.')} [{b['id']}]." for b in best)


def compare(a: str, b: str) -> str:
    return (f"{_BANNER}**{a}** vs **{b}**: in demo mode no AI comparison is generated. "
            "Use the tone chart and price tab, which are computed from fictional sample data.")


def stream(text: str):
    for tok in re.findall(r"\S+\s*", text):
        yield tok


# ---- prices ------------------------------------------------------------------------
def _ccy(sym: str) -> str:
    s = sym.upper()
    return "INR" if s.endswith((".NS", ".BO")) or s in ("^NSEI", "^BSESN") else "USD"


def prices(sym: str, days: int = 260) -> pd.DataFrame:
    """Synthetic daily OHLCV (geometric random walk, seeded by the symbol)."""
    rnd = np.random.default_rng(_seed("px", sym.upper()))
    base = 50 + _seed("base", sym.upper()) % 450
    ret = rnd.normal(0.0004, 0.014, days)
    close = base * np.exp(np.cumsum(ret))
    idx = pd.bdate_range(end=pd.Timestamp.now().normalize(), periods=days)
    op = close * (1 + rnd.normal(0, 0.004, days))
    hi = np.maximum(op, close) * (1 + abs(rnd.normal(0, 0.006, days)))
    lo = np.minimum(op, close) * (1 - abs(rnd.normal(0, 0.006, days)))
    return pd.DataFrame({"Open": op, "High": hi, "Low": lo, "Close": close,
                         "Volume": rnd.integers(1_000_000, 9_000_000, days)}, index=idx)


def intraday(sym: str, n: int = 390) -> pd.DataFrame:
    """Synthetic 1-minute bars ending now. A slow drift term keeps it changing minute to minute."""
    end = pd.Timestamp.now().floor("min")
    idx = pd.date_range(end=end, periods=n, freq="1min")
    rnd = np.random.default_rng(_seed("id", sym.upper(), end.date()))
    start = float(prices(sym)["Close"].iloc[-1])
    close = start * np.exp(np.cumsum(rnd.normal(0, 0.0006, n)))
    op = np.r_[start, close[:-1]]
    hi, lo = np.maximum(op, close) * 1.0004, np.minimum(op, close) * 0.9996
    return pd.DataFrame({"Open": op, "High": hi, "Low": lo, "Close": close,
                         "Volume": rnd.integers(1_000, 90_000, n)}, index=idx)


def quote(sym: str) -> dict:
    d = prices(sym)
    prev = float(d["Close"].iloc[-1])
    day = intraday(sym)
    last = float(day["Close"].iloc[-1])
    hi, lo = float(day["High"].max()), float(day["Low"].min())
    chg = last - prev
    return dict(symbol=sym, last=last, prev=prev, change=chg, pct=chg / prev * 100, high=hi, low=lo,
                volume=float(day["Volume"].sum()), currency=_ccy(sym),
                pos=0.5 if hi == lo else (last - lo) / (hi - lo))
