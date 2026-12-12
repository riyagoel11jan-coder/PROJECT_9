"""Generate a watchlist briefing HTML without opening the app (no Docker, no Streamlit needed).

Run:      python scripts/daily_briefing.py
Output:   briefings/briefing_YYYYMMDD_HHMM.html
Schedule on Windows: Task Scheduler -> Create Basic Task -> Daily -> Start a program:
   Program:  python        Arguments: scripts\\daily_briefing.py        Start in: <project folder>
"""
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)  # so .env and data/ resolve

from config import get_settings  # noqa: E402
from src.reporting.briefing import build_sections, render_html  # noqa: E402
from src.storage import watchlist  # noqa: E402
from src.utils.logger import get_logger, log_event  # noqa: E402


if __name__ == "__main__":
    s = get_settings()
    if s.news_api_key.strip() in ("", "your_key", "your_newsapi_key_here"):
        sys.exit("NEWS_API_KEY is not set in .env")
    items = watchlist.load()
    if not items:
        sys.exit("Watchlist is empty. Add tickers/topics in the app first.")
    html_doc = render_html(build_sections(items), datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"))
    out = ROOT / "briefings" / f"briefing_{datetime.now():%Y%m%d_%H%M}.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html_doc, encoding="utf-8")
    log_event(get_logger(), "briefing_generated", items=len(items), file=out.name)
    print("Saved", out)
