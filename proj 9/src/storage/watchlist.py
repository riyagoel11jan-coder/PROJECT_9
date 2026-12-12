"""Local JSON watchlist (tickers and topics). Contains no API data or secrets."""
import json
import os
from pathlib import Path

from src.utils.logger import get_logger, log_event

log = get_logger()

PATH = Path("data/watchlist.json")


def load() -> list[dict]:
    try:
        return json.loads(PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(items: list[dict]) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=2))
    os.replace(tmp, PATH)  # atomic


def add(kind: str, value: str) -> bool:
    value = value.strip()
    if kind not in ("ticker", "topic") or not value:
        return False
    value = value.upper() if kind == "ticker" else value
    items = load()
    if any(i["kind"] == kind and i["value"].lower() == value.lower() for i in items):
        return False
    items.append({"kind": kind, "value": value})
    _save(items)
    log_event(log, "watchlist_add", kind=kind, value=value)
    return True


def remove(kind: str, value: str) -> None:
    _save([i for i in load() if not (i["kind"] == kind and i["value"] == value)])
    log_event(log, "watchlist_remove", kind=kind, value=value)
