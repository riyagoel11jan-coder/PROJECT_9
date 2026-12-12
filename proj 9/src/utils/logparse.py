"""Parse app.log back into a DataFrame for the Activity Log page."""
import re
from collections import deque
from pathlib import Path

import pandas as pd

LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}T[\d:.]+[+-]\d{2}:\d{2}) \| (\w+) \| (\S+) \| (.*)$")
KV = re.compile(r'(\w+)=("[^"]*"|\S+)')
COLS = ["time", "level", "rid", "event", "status", "dur_ms", "message"]


def parse_line(line: str) -> dict | None:
    m = LINE.match(line.rstrip("\n"))
    if not m:
        return None
    ts, level, rid, msg = m.groups()
    f = {k: v.strip('"') for k, v in KV.findall(msg)}
    return dict(time=ts, level=level, rid=rid, event=f.get("event", ""), status=f.get("status", ""),
                dur_ms=f.get("dur_ms"), message=msg)


def log_files(log_file: Path) -> list[Path]:
    """Oldest rotated file first, current file last."""
    rotated = sorted(log_file.parent.glob(log_file.name + ".*"), key=lambda p: -int(p.suffix[1:]) if p.suffix[1:].isdigit() else 0)
    return [*rotated, log_file]


def read_logs(log_file: Path, max_lines: int = 20000) -> pd.DataFrame:
    rows: deque = deque(maxlen=max_lines)
    for p in log_files(log_file):
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if (r := parse_line(line)):
                        rows.append(r)
        except OSError:
            continue
    df = pd.DataFrame(list(rows), columns=COLS)
    if df.empty:
        return df
    df["time"] = pd.to_datetime(df["time"], errors="coerce", utc=True)
    df["dur_ms"] = pd.to_numeric(df["dur_ms"], errors="coerce")
    return df.dropna(subset=["time"]).sort_values("time", ascending=False).reset_index(drop=True)
