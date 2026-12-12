"""News retrieval and formatting (guide Phase 4)."""
import copy
import time

from newsapi import NewsApiClient

from config import get_settings
from src.utils.logger import get_logger, log_event, q_repr

log = get_logger()


CACHE_TTL = 600  # seconds; protects the free NewsAPI quota on repeated searches
_CACHE: dict[tuple, tuple[float, list]] = {}


def clear_cache() -> None:
    _CACHE.clear()


class NewsError(Exception):
    """Sanitized news retrieval error (never contains the API key)."""


def get_news_articles(
    query: str,
    page_size: int | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    sort_by: str = "publishedAt",
    use_cache: bool = True,
) -> list[dict]:
    """Fetch articles. Dates are ISO strings (YYYY-MM-DD); NewsAPI plans may cap history."""
    from src import demo

    if demo.enabled():
        log_event(log, "news_fetch", status="ok", cache="demo", q=q_repr(query))
        return demo.articles(query, page_size or 8)
    s = get_settings()
    kwargs = dict(q=query, language="en", sort_by=sort_by, page_size=page_size or s.page_size)
    if from_date:
        kwargs["from_param"] = from_date
    if to_date:
        kwargs["to"] = to_date
    ck = (query, kwargs["page_size"], from_date, to_date, sort_by)
    hit = _CACHE.get(ck)
    if use_cache and hit and time.time() - hit[0] < CACHE_TTL:
        log_event(log, "news_fetch", status="ok", cache="hit", q=q_repr(query), usable=len(hit[1]))
        return copy.deepcopy(hit[1])  # callers mutate (tone annotation)
    t0 = time.perf_counter()
    try:
        client = NewsApiClient(api_key=s.news_api_key)
        resp = client.get_everything(**kwargs)
    except Exception as exc:  # network, auth, rate limit
        log_event(log, "news_fetch", "warning", status="error", err=type(exc).__name__, q=q_repr(query),
                  dur_ms=round((time.perf_counter() - t0) * 1000))
        raise NewsError(f"News retrieval failed ({type(exc).__name__}). Check key, quota and network.") from None
    if resp.get("status") != "ok":
        log_event(log, "news_fetch", "warning", status="error", err=resp.get("code", "unknown"), q=q_repr(query))
        raise NewsError(f"NewsAPI error: {resp.get('code', 'unknown')}")
    out, seen = [], set()
    for a in resp.get("articles", []):
        title = (a.get("title") or "").strip()
        url = (a.get("url") or "").strip()
        if not title or not url.startswith("http"):
            continue  # unusable record
        key = (url.split("?")[0].lower(), title.lower())
        if url.split("?")[0].lower() in {k[0] for k in seen} or title.lower() in {k[1] for k in seen}:
            continue  # exact URL / headline duplicate
        seen.add(key)
        out.append(
            {
                "title": title,
                "description": (a.get("description") or "No description available").strip(),
                "source": ((a.get("source") or {}).get("name") or "Unknown source"),
                "published_at": a.get("publishedAt") or "Unknown date",
                "url": url,
            }
        )
    log_event(log, "news_fetch", status="ok", q=q_repr(query), raw=len(resp.get("articles", [])), usable=len(out),
              sort=sort_by, cache="miss", dur_ms=round((time.perf_counter() - t0) * 1000))
    _CACHE[ck] = (time.time(), copy.deepcopy(out))
    return out


def summarize_articles(articles: list[dict]) -> str:
    """Format articles with stable source IDs [S1], [S2]... for citation."""
    return "\n\n".join(
        f"[S{i}] Title: {a['title']}\nSource: {a['source']}\nPublished: {a['published_at']}\n"
        f"Description: {a['description']}\nURL: {a['url']}"
        for i, a in enumerate(articles, 1)
    )


def get_summary(query: str, **filters) -> tuple[str, list[dict]]:
    articles = get_news_articles(query, **filters)
    return summarize_articles(articles), articles
