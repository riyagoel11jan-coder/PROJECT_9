"""Price alerts saved to data/alerts.json so they survive closing the page and can be
checked by scripts/check_alerts.py on a schedule. Contains no secrets."""
import json
import os
import uuid
from pathlib import Path

PATH = Path("data/alerts.json")


def load() -> list[dict]:
    try:
        raw = json.loads(PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return [a for a in raw if isinstance(a, dict) and {"id", "sym", "side", "px"} <= a.keys()]


def _save(items: list[dict]) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=2))
    os.replace(tmp, PATH)


def add(sym: str, side: str, px: float) -> bool:
    sym = (sym or "").strip().upper()
    if not sym or side not in ("above", "below") or not px or px <= 0:
        return False
    items = load()
    items.append(dict(id=uuid.uuid4().hex[:8], sym=sym, side=side, px=float(px), fired=False))
    _save(items)
    return True


def clear() -> None:
    _save([])


def is_hit(alert: dict, last: float) -> bool:
    return (alert["side"] == "above" and last >= alert["px"]) or (alert["side"] == "below" and last <= alert["px"])


def evaluate(quotes: dict) -> list[tuple[dict, float]]:
    """Mark newly triggered alerts as fired (persisted) and return [(alert, price)]."""
    items, hits = load(), []
    for a in items:
        q = quotes.get(a["sym"])
        if q and not a.get("fired") and is_hit(a, q["last"]):
            a["fired"] = True
            hits.append((dict(a), q["last"]))
    if hits:
        _save(items)
    return hits
