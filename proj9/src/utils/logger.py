"""Structured, timestamped, rotating logging with secret redaction.

Line format:  2026-12-10T11:19:03.512+05:30 | INFO | a1b2c3d4-7 | event=news_fetch dur_ms=412 n=9
(timestamp with UTC offset | level | session-run id | logfmt message)
"""
import contextvars
import logging
import os
import re
import time
from contextlib import contextmanager
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(os.getenv("LOG_DIR") or Path(__file__).resolve().parents[2] / "logs")
LOG_FILE = LOG_DIR / "app.log"
FORMAT = "%(asctime)s | %(levelname)s | %(rid)s | %(message)s"
_rid: contextvars.ContextVar[str] = contextvars.ContextVar("rid", default="-")
_SECRET_ENV = ("GROQ_API_KEY", "NEWS_API_KEY", "TELEGRAM_BOT_TOKEN")
_PLACEHOLDERS = {"", "your_key", "your_groq_api_key_here", "your_newsapi_key_here"}
_PATTERNS = [re.compile(r"gsk_[A-Za-z0-9]{8,}|bot\d{5,}:[A-Za-z0-9_-]{10,}"),
             re.compile(r"(?i)\b(api[_-]?key|apikey|token|authorization|secret|password)\b(\s*[=:]\s*)\S+")]


def set_context(rid: str) -> None:
    """Tag all following log lines of this thread/run with a session-run id."""
    _rid.set(rid)


def redact(text: str) -> str:
    for name in _SECRET_ENV:
        v = os.getenv(name, "").strip()
        if len(v) >= 6 and v not in _PLACEHOLDERS:
            text = text.replace(v, "***")
    text = _PATTERNS[0].sub("***", text)
    return _PATTERNS[1].sub(lambda m: f"{m.group(1)}{m.group(2)}***", text)


class _Filter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.rid = _rid.get()
        record.msg = redact(" ".join(record.getMessage().splitlines()))  # one line, no secrets
        record.args = ()
        return True


class _Formatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):  # ISO-8601 with ms and UTC offset
        return datetime.fromtimestamp(record.created).astimezone().isoformat(timespec="milliseconds")


def get_logger(name: str = "equityintel") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    from config import get_settings

    logger.setLevel(getattr(logging, get_settings().log_level, logging.INFO))
    logger.propagate = False
    fmt = _Formatter(FORMAT)
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        handlers.append(RotatingFileHandler(LOG_FILE, maxBytes=2_000_000, backupCount=5, encoding="utf-8"))
    except OSError:  # read-only filesystem on some hosts: console only
        pass
    for h in handlers:
        h.setFormatter(fmt)
        h.addFilter(_Filter())
        logger.addHandler(h)
    return logger


def _kv(**kv) -> str:
    parts = []
    for k, v in kv.items():
        if v is None:
            continue
        s = str(v)
        if s == "" or re.search(r'[\s"]', s):
            s = '"' + s.replace('"', "'") + '"'
        parts.append(f"{k}={s}")
    return " ".join(parts)


def log_event(log: logging.Logger, event: str, level: str = "info", **kv) -> None:
    getattr(log, level)("event=%s %s", event, _kv(**kv))


def q_repr(q: str, limit: int = 80) -> str:
    """Query text for logs, honouring LOG_QUERIES=false."""
    from config import get_settings

    return (q[:limit] + ("…" if len(q) > limit else "")) if get_settings().log_queries else f"<{len(q)} chars>"


@contextmanager
def timed(log: logging.Logger, event: str, **kv):
    """Log duration and outcome. Yields a dict; add fields to it before exit."""
    extra: dict = {}
    t0 = time.perf_counter()
    try:
        yield extra
    except Exception as exc:
        log_event(log, event, "warning", status="error", err=type(exc).__name__,
                  dur_ms=round((time.perf_counter() - t0) * 1000), **kv, **extra)
        raise
    log_event(log, event, "info", status="ok", dur_ms=round((time.perf_counter() - t0) * 1000), **kv, **extra)
