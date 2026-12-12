"""Watchlist briefing: deterministic HTML digest (news tone + prices). No LLM needed, all text escaped."""
import html

from src.utils.timefmt import local_str

DISCLAIMER = "News tone is a general-purpose lexicon baseline and prices may be delayed. Not investment advice."


def build_sections(items: list[dict], per: int = 5) -> list[dict]:
    """Fetch quotes + recent news (with tone) for each watchlist item. Failures degrade to empty sections."""
    from src.analytics import live
    from src.analytics.sentiment import annotate
    from src.ingestion.news_service import NewsError, get_news_articles
    from src.utils.logger import get_logger, log_event

    syms = [i["value"] for i in items if i["kind"] == "ticker"]
    quotes = live.get_quotes(syms) if syms else {}
    out = []
    for it in items:
        q = it["value"].split(".")[0] if it["kind"] == "ticker" else it["value"]
        try:
            arts = annotate(get_news_articles(q, page_size=per))
        except NewsError as e:
            log_event(get_logger(), "briefing_news", "warning", status="error", item=it["value"], err=str(e)[:60])
            arts = []
        out.append(dict(title=it["value"], kind=it["kind"], quote=quotes.get(it["value"]), articles=arts))
    return out


def avg_tone(articles: list[dict]):
    s = [a["tone_score"] for a in articles if isinstance(a.get("tone_score"), (int, float))]
    return sum(s) / len(s) if s else None


def render_html(sections: list[dict], generated: str) -> str:
    """sections: [{title, kind, quote?, articles}]. quote may be None."""
    blocks = []
    for sec in sections:
        q, arts = sec.get("quote"), sec.get("articles", [])
        head = html.escape(sec["title"])
        price = ""
        if q and q.get("last") is not None:
            pct = q.get("pct")
            cls = "up" if (pct or 0) >= 0 else "down"
            price = (f'<span class="px">{q["last"]:,.2f} {html.escape(q.get("currency", ""))}</span> '
                     + (f'<span class="{cls}">{pct:+.2f}%</span>' if pct is not None else ""))
        t = avg_tone(arts)
        tone = "n/a" if t is None else f"{t:+.2f}"
        items = "".join(
            f'<li><a href="{html.escape(a["url"]) if a["url"].startswith(("http://", "https://")) else ""}" rel="noopener">'
            f'{html.escape(a["title"])}</a> <small>{html.escape(a["source"])} · {html.escape(local_str(a["published_at"], "%d %b %H:%M"))}'
            f' · {html.escape(str(a.get("tone", "")))}</small></li>' for a in arts[:5]) or "<li>No articles found.</li>"
        blocks.append(f'<section><h2>{head} {price}</h2><p class="m">{len(arts)} articles · avg tone {tone}</p><ul>{items}</ul></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Watchlist briefing</title>
<style>body{{font-family:system-ui,sans-serif;max-width:820px;margin:2rem auto;padding:0 1rem;color:#1f2937;line-height:1.5}}
h1{{color:#4f46e5}}section{{border:1px solid #e5e7eb;border-radius:12px;padding:.6rem 1.1rem;margin:1rem 0}}
.up{{color:#16a34a;font-weight:600}}.down{{color:#dc2626;font-weight:600}}.px{{font-weight:600}}.m,.d,small{{color:#6b7280}}</style></head>
<body><h1>Watchlist briefing</h1><p class="m">Generated {html.escape(generated)}</p>{"".join(blocks) or "<p>Watchlist is empty.</p>"}
<p class="d">{DISCLAIMER}</p></body></html>"""
