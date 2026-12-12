"""Shared research pipeline used by several pages."""
import time
import uuid
from datetime import datetime

import streamlit as st

from langchain_config import stream_report
from src.analytics.sentiment import annotate
from src.ingestion.news_service import get_news_articles, summarize_articles
from src.utils.logger import get_logger, timed
from src.utils.timefmt import now_iso

log = get_logger()


def build_kwargs(cfg: dict) -> dict:
    kw = dict(page_size=cfg["n_articles"], sort_by=cfg["sort_by"], use_cache=cfg.get("use_cache", True))
    d = cfg.get("dates")
    if d and len(d) == 2:
        kw.update(from_date=d[0].isoformat(), to_date=d[1].isoformat())
    return kw


def prepare_query(q: str, exact: bool) -> str:
    q = q.strip()
    return f'"{q}"' if exact and not q.startswith('"') else q


def fetch_articles(q: str, cfg: dict) -> list[dict]:
    return annotate(get_news_articles(prepare_query(q, cfg["exact"]), **build_kwargs(cfg)))


def new_record(q: str, articles: list[dict], model: str) -> dict:
    return dict(id=uuid.uuid4().hex[:8], query=q, ts=datetime.now().strftime("%H:%M"),
                articles=articles, report="", model=model, secs=0.0, fetched_at=now_iso(), report_at="")


def save_record(rec: dict) -> None:
    hist = st.session_state["history"]
    if not any(h["id"] == rec["id"] for h in hist):
        hist.append(rec)
    st.session_state["current"] = rec


def run_report(rec: dict, cfg: dict, placeholder) -> None:
    """Stream the grounded report into `placeholder` and store it on the record."""
    t0, text = time.time(), ""
    with timed(log, "report_generate", model=cfg["model"], temp=cfg["temperature"], articles=len(rec["articles"])) as ex:
        for chunk in stream_report(rec["query"], summarize_articles(rec["articles"]), cfg["model"], cfg["temperature"], cfg.get("style", "")):
            text += chunk
            placeholder.markdown(text + "▌")
        placeholder.empty()
        ex["chars"] = len(text)
    rec.update(report=text, model=cfg["model"], secs=round(rec["secs"] + time.time() - t0, 1), report_at=now_iso())
