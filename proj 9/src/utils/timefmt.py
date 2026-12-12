"""Timestamp helpers: parse provider ISO strings, show in local time with relative age."""
from datetime import datetime, timezone


def parse_iso(s):
    if not s or not isinstance(s, str):
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)  # provider timestamps are UTC


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def local_str(s, fmt: str = "%d %b %Y, %H:%M %Z") -> str:
    dt = parse_iso(s)
    return dt.astimezone().strftime(fmt) if dt else "n/a"


def ago(dt, now=None) -> str:
    if dt is None:
        return ""
    secs = ((now or datetime.now(timezone.utc)) - dt).total_seconds()
    if secs < 0:
        return "in the future"
    for unit, size in (("day", 86400), ("h", 3600), ("min", 60)):
        if secs >= size:
            n = int(secs // size)
            return f"{n} {unit}{'s' if unit == 'day' and n != 1 else ''} ago"
    return "just now"
