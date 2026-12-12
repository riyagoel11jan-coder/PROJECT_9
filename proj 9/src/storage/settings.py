"""Remember the user's model and research settings between sessions (no secrets)."""
import json
import os
from pathlib import Path

from src.utils.logger import get_logger, log_event

log = get_logger()

PATH = Path("data/settings.json")
KEYS = {"model": str, "temperature": float, "n_articles": int, "sort_label": str, "exact": bool,
        "tour_done": bool, "use_cache": bool, "lite_mode": bool,
        "level": str, "language": str, "focus": str, "large_text": bool, "high_contrast": bool}


def load() -> dict:
    try:
        raw = json.loads(PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    out = {}
    for k, t in KEYS.items():
        if k in raw:
            try:
                out[k] = t(raw[k])
            except (TypeError, ValueError):
                pass
    return out


def save(d: dict) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps({k: d[k] for k in KEYS if k in d}, indent=2))
    os.replace(tmp, PATH)
    log_event(log, "settings_saved", **{f"s_{k}": d[k] for k in KEYS if k in d})  # prefixed: a bare "level" key would clash with the logger argument
