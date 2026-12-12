"""Near-real-time quotes and intraday bars via Yahoo Finance (yfinance).
Data is typically delayed up to ~15 min depending on exchange; it is NOT tick-level real time."""
import contextvars
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from src.utils.logger import get_logger, log_event

log = get_logger()

INDICES = {
    "NIFTY 50": "^NSEI", "SENSEX": "^BSESN", "S&P 500": "^GSPC", "NASDAQ": "^IXIC",
    "DOW": "^DJI", "Gold": "GC=F", "Crude Oil": "CL=F", "USD/INR": "INR=X",
}
DEFAULT_WATCH = ["AAPL", "MSFT", "NVDA", "RELIANCE.NS", "TCS.NS", "INFY.NS"]
TIMEFRAMES = {"1D · 1m": ("1d", "1m"), "5D · 5m": ("5d", "5m"),
              "1M · 30m": ("1mo", "30m"), "3M · 1h": ("3mo", "1h")}
LIVE_MAX_AGE_MIN = 20  # last bar older than this => treat market as closed


def calc_change(last, prev):
    """(absolute change, percent change) or (None, None) when it cannot be computed."""
    if last is None or not prev:
        return None, None
    return last - prev, (last / prev - 1) * 100


def range_pos(last, lo, hi):
    """Position of price within the day's range, 0-100, or None."""
    if None in (last, lo, hi) or hi <= lo:
        return None
    return float(min(100, max(0, (last - lo) / (hi - lo) * 100)))


def staleness_minutes(df):
    """Minutes since the last bar (None if unknown). Needs a datetime index."""
    if df is None or len(df) == 0:
        return None
    t = df.index[-1]
    now = pd.Timestamp.now(tz=t.tz) if t.tzinfo else pd.Timestamp.now()
    return max(0.0, (now - t).total_seconds() / 60)


def _num(fi, *keys):
    for k in keys:
        try:
            v = fi[k]
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                return float(v)
        except Exception:
            continue
    return None


def quote(sym: str):
    """Latest quote dict, or None if unavailable."""
    from src import demo

    if demo.enabled():
        return demo.quote(sym)
    import yfinance as yf

    try:
        tk = yf.Ticker(sym)
        fi = tk.fast_info
        last = _num(fi, "last_price", "lastPrice")
        prev = _num(fi, "previous_close", "previousClose")
        hi, lo = _num(fi, "day_high", "dayHigh"), _num(fi, "day_low", "dayLow")
        vol = _num(fi, "last_volume", "lastVolume")
        try:
            cur = fi["currency"]
        except Exception:
            cur = ""
        if last is None:
            h = tk.history(period="5d")
            if h.empty:
                return None
            last = float(h["Close"].iloc[-1])
            prev = float(h["Close"].iloc[-2]) if len(h) > 1 else prev
            hi, lo = float(h["High"].iloc[-1]), float(h["Low"].iloc[-1])
        chg, pct = calc_change(last, prev)
        return dict(symbol=sym, last=last, prev=prev, change=chg, pct=pct, high=hi, low=lo,
                    volume=vol, currency=cur or "", pos=range_pos(last, lo, hi))
    except Exception as exc:
        log_event(log, "quote", "warning", status="error", symbol=sym, err=type(exc).__name__)
        return None


def get_quotes(symbols, max_workers: int = 8) -> dict:
    """Fetch quotes in parallel. Missing/failed symbols map to None."""
    syms = list(dict.fromkeys(s for s in symbols if s))
    ctx, t0 = contextvars.copy_context(), time.perf_counter()  # keep request id in worker threads
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        out = dict(zip(syms, ex.map(lambda s: ctx.copy().run(quote, s), syms)))
    log_event(log, "quotes_batch", "debug", n=len(syms), ok=sum(1 for v in out.values() if v),
              dur_ms=round((time.perf_counter() - t0) * 1000))
    return out


def intraday(sym: str, period: str = "1d", interval: str = "1m") -> pd.DataFrame:
    from src import demo

    if demo.enabled():
        return demo.intraday(sym)
    import yfinance as yf

    df = yf.Ticker(sym).history(period=period, interval=interval, auto_adjust=False)
    if df is None or df.empty:
        raise ValueError(f"No intraday data for '{sym}' (market closed, bad symbol, or interval unsupported).")
    return df[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Close"])


def sparklines(symbols, points: int = 48) -> dict:
    """Recent intraday closes per symbol for tiny trend charts; failures map to None."""
    syms = list(dict.fromkeys(s for s in symbols if s))
    ctx = contextvars.copy_context()

    def one(sym):
        try:
            vals = intraday(sym, "1d", "5m")["Close"].tail(points).tolist()
            return [float(v) for v in vals] if len(vals) >= 2 else None
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=8) as ex:
        return dict(zip(syms, ex.map(lambda s: ctx.copy().run(one, s), syms)))
