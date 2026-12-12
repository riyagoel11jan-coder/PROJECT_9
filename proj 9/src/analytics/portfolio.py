"""Portfolio maths. Mixed currencies are never summed together."""
import re

SYMBOL = re.compile(r"^[A-Z0-9.^=&-]{1,15}$")


def clean(rows: list[dict]) -> tuple[list[dict], int]:
    """Validate editor rows -> (holdings, skipped_count)."""
    out, skipped = [], 0
    for r in rows:
        try:
            sym = str(r.get("symbol") or "").strip().upper()
            qty, cost = float(r.get("qty")), float(r.get("cost"))
        except (TypeError, ValueError):
            skipped += 1
            continue
        if not SYMBOL.match(sym) or qty <= 0 or cost < 0 or qty != qty or cost != cost:
            skipped += 1
            continue
        out.append(dict(symbol=sym, qty=qty, cost=cost))
    return out, skipped


def compute(holdings: list[dict], quotes: dict) -> tuple[list[dict], dict]:
    """Per-holding rows and per-currency totals. Holdings without a quote are flagged, not guessed."""
    rows, totals = [], {}
    for h in holdings:
        q = quotes.get(h["symbol"])
        basis = h["qty"] * h["cost"]
        if not q or q.get("last") is None:
            rows.append(dict(**h, price=None, currency="", value=None, basis=basis, pnl=None, pnl_pct=None,
                             day_pnl=None, day_pct=None))
            continue
        value = h["qty"] * q["last"]
        pnl = value - basis
        day = h["qty"] * q["change"] if q.get("change") is not None else None
        rows.append(dict(**h, price=q["last"], currency=q.get("currency") or "?", value=value, basis=basis, pnl=pnl,
                         pnl_pct=(pnl / basis * 100) if basis else None, day_pnl=day, day_pct=q.get("pct")))
        t = totals.setdefault(rows[-1]["currency"], dict(value=0.0, basis=0.0, pnl=0.0, day_pnl=0.0))
        t["value"] += value
        t["basis"] += basis
        t["pnl"] += pnl
        t["day_pnl"] += day or 0.0
    for t in totals.values():
        t["pnl_pct"] = t["pnl"] / t["basis"] * 100 if t["basis"] else None
    for r in rows:
        tot = totals.get(r["currency"])
        r["weight"] = (r["value"] / tot["value"] * 100) if tot and r["value"] is not None and tot["value"] else None
    return rows, totals
