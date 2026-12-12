"""Local JSON portfolio holdings (symbol, qty, avg cost)."""
import json
import os
from pathlib import Path

from src.analytics.portfolio import clean
from src.utils.logger import get_logger, log_event

PATH = Path("data/portfolio.json")
log = get_logger()


def load() -> list[dict]:
    try:
        rows = json.loads(PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return clean(rows if isinstance(rows, list) else [])[0]


def save(rows: list[dict]) -> int:
    """Validate and store; returns number of skipped invalid rows."""
    good, skipped = clean(rows)
    PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(good, indent=2))
    os.replace(tmp, PATH)
    log_event(log, "portfolio_saved", holdings=len(good), skipped=skipped)
    return skipped
