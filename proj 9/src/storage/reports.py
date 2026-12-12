"""Local library of saved research reports (JSON). Respect news-provider retention terms."""
import json
import os
import re
from datetime import datetime
from pathlib import Path

from src.utils.logger import get_logger, log_event

log = get_logger()

DIR = Path("data/saved")
_ID = re.compile(r"[0-9a-f]{8}")
FIELDS = ("id", "query", "ts", "model", "secs", "report", "articles", "fetched_at", "report_at")


def save(rec: dict) -> str:
    if not _ID.fullmatch(str(rec.get("id", ""))):
        raise ValueError("Invalid record id")
    DIR.mkdir(parents=True, exist_ok=True)
    data = {k: rec.get(k) for k in FIELDS} | {"saved_at": datetime.now().isoformat(timespec="seconds")}
    tmp = DIR / f"{rec['id']}.tmp"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    os.replace(tmp, DIR / f"{rec['id']}.json")
    log_event(log, "report_saved", id=rec["id"], articles=len(rec.get("articles") or []))
    return rec["id"]


def list_saved() -> list[dict]:
    out = []
    for p in DIR.glob("*.json") if DIR.exists() else []:
        try:
            d = json.loads(p.read_text())
            out.append(dict(id=d["id"], query=d["query"], model=d.get("model"), saved_at=d.get("saved_at", ""),
                            n=len(d.get("articles", [])), has_report=bool(d.get("report"))))
        except (json.JSONDecodeError, KeyError, OSError):
            continue  # skip corrupt files
    return sorted(out, key=lambda d: d["saved_at"], reverse=True)


def load(rec_id: str) -> dict | None:
    if not _ID.fullmatch(rec_id):
        return None  # blocks path traversal
    try:
        d = json.loads((DIR / f"{rec_id}.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    d.setdefault("secs", 0.0)
    d.setdefault("report", "")
    d.setdefault("fetched_at", "")
    d.setdefault("report_at", "")
    return d


def delete(rec_id: str) -> bool:
    if not _ID.fullmatch(rec_id):
        return False
    try:
        (DIR / f"{rec_id}.json").unlink()
        log_event(log, "report_deleted", id=rec_id)
        return True
    except FileNotFoundError:
        return False
