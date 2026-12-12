# EquityIntel AI - multi-page research workspace. Run: streamlit run app.py
import os
from datetime import date, timedelta

import streamlit as st

from config import get_settings
from uuid import uuid4

from src import styles
from src.analytics import live
from src.storage import settings as store
from src.utils import health
from src.ui.theme import inject_css, ticker_strip
from src.utils.logger import get_logger, log_event, set_context

st.set_page_config(page_title="EquityIntel AI", page_icon="📈", layout="wide")
_a11y = store.load()
inject_css(large=_a11y.get("large_text", False), contrast=_a11y.get("high_contrast", False))

settings = get_settings()
if settings.missing():
    st.error("Missing configuration in `.env`: " + ", ".join(settings.missing()))
    st.info("No keys yet? Try the app with clearly labelled **fictional sample data** (no AI model, no network).")
    if st.button("🧪 Try demo mode", type="primary"):
        os.environ["DEMO_MODE"] = "1"
        st.rerun()
    st.stop()

from src.utils import auth

if not auth.require_login():
    st.stop()

ss = st.session_state
from src import demo

if demo.enabled():
    st.warning("🧪 **Demo mode** - " + demo.LABEL + ". Set real keys in `.env` and remove DEMO_MODE to use live data.")
log = get_logger()
if "sid" not in ss:
    ss["sid"], ss["run_no"] = uuid4().hex[:8], 0
    set_context(f"{ss['sid']}-0")
    log_event(log, "session_start")
ss["run_no"] += 1
set_context(f"{ss['sid']}-{ss['run_no']}")  # every rerun/user action gets its own id
ss.setdefault("history", [])
ss.setdefault("current", None)

# ------------------------------------------------ shared sidebar settings
with st.sidebar:
    _lite = store.load().get("lite_mode", os.getenv("APP_MODE", "").strip().lower() == "lite")
    _P = {
        "live": st.Page("pages/live.py", title="Live Market", icon="⚡"),
        "charts": st.Page("pages/markets.py", title="Charts", icon="📊"),
        "pf": st.Page("pages/portfolio.py", title="Portfolio", icon="💼"),
        "wl": st.Page("pages/watchlist.py", title="Watchlist", icon="⭐"),
        "res": st.Page("pages/research.py", title="Research", icon="🔍", default=True),
        "ask": st.Page("pages/ask.py", title="Ask AI", icon="💬"),
        "docs": st.Page("pages/documents.py", title="Documents", icon="📄"),
        "cmp": st.Page("pages/compare.py", title="Compare", icon="⚖️"),
        "log": st.Page("pages/logs.py", title="Activity Log", icon="📜"),
        "help": st.Page("pages/glossary.py", title="Help & Glossary", icon="📖"),
    }
    if _lite:  # fewer pages, less to learn
        pg = st.navigation({"Research": [_P["res"], _P["ask"]], "Markets": [_P["live"], _P["wl"]], "Help": [_P["help"]]})
    else:
        pg = st.navigation({
            "Markets": [_P["live"], _P["charts"], _P["pf"], _P["wl"]],
            "Research": [_P["res"], _P["ask"], _P["docs"], _P["cmp"]],
            "System": [_P["help"], _P["log"]],
        })
    with st.expander("🔌 Connections", expanded=False):
        st.caption(f"Groq model: `{settings.groq_model}` · keys are read from `.env`")
        if st.button("Initialize Groq", type="primary", width="stretch",
                     help="Connect with your key, list available models and send one tiny test request."):
            with st.spinner("Connecting to Groq…"):
                res = health.check_groq(ss.get("groq_pick"))
            ss["groq_status"] = res
            if res["models"]:
                ss["groq_models"] = res["models"]
            log_event(log, "groq_init", "info" if res["ok"] else "warning", status="ok" if res["ok"] else "error",
                      models=len(res["models"]), ms=res["ms"])
        if st.button("Test NewsAPI", width="stretch", help="Sends one minimal request (uses 1 of your daily requests)."):
            with st.spinner("Contacting NewsAPI…"):
                ss["news_status"] = health.check_news()
            log_event(log, "news_init", "info" if ss["news_status"]["ok"] else "warning",
                      status="ok" if ss["news_status"]["ok"] else "error")
        for key, label in (("groq_status", "Groq"), ("news_status", "NewsAPI")):
            if r_ := ss.get(key):
                (st.success if r_["ok"] else st.error)(f"**{label}:** {r_['message']}")
        if ss.get("groq_models"):
            st.caption(f"{len(ss['groq_models'])} chat models available to your key.")

    with st.expander("⚙️ Research settings", expanded=False):
        models = list(dict.fromkeys([settings.groq_model, *(ss.get("groq_models") or health.DEFAULT_MODELS)]))
        saved = store.load()  # remembered from the last session
        SORTS = ["Newest", "Relevance", "Popularity"]
        model = st.selectbox("Model", models, index=models.index(saved["model"]) if saved.get("model") in models else 0,
                             help="Press Initialize Groq (Connections) to load the models your key can use. Remembered between sessions.", key="groq_pick")
        temperature = st.slider("Temperature", 0.0, 1.0, min(1.0, saved.get("temperature", settings.temperature)), 0.1,
                                help="Lower = more factual.")
        n_articles = st.slider("Articles to analyse", 3, 30, min(30, max(3, saved.get("n_articles", settings.page_size))))
        sort_label = st.radio("Sort by", SORTS, horizontal=True,
                              index=SORTS.index(saved["sort_label"]) if saved.get("sort_label") in SORTS else 0)
        use_dates = st.toggle("Limit date range")
        dates = None
        if use_dates:
            t = date.today()
            dates = st.date_input("Date range", (t - timedelta(days=7), t), max_value=t,
                                  help="Free NewsAPI plans only cover about a month.")
        exact = st.toggle("Exact phrase match", value=saved.get("exact", False), help="Wraps the query in quotes.")
        lite_now = st.toggle("Lite mode (fewer pages)", value=bool(_lite),
                             help="Shows only Research, Ask AI, Live Market and Watchlist.")
        if lite_now != bool(_lite):
            store.save({**store.load(), "lite_mode": lite_now})
            st.rerun()
        use_cache = st.toggle("Reuse recent news (10 min)", value=saved.get("use_cache", True),
                              help="Repeat searches reuse results instead of spending NewsAPI quota.")
        now = dict(model=model, temperature=temperature, n_articles=n_articles, sort_label=sort_label, exact=exact,
                   use_cache=use_cache)
        if now != {k: saved.get(k) for k in now}:
            try:
                store.save({**saved, **now})
                st.caption("💾 Settings saved")
            except OSError:
                pass
    with st.expander("🌍 Audience & accessibility", expanded=False):
        saved2 = store.load()
        level = st.radio("Explain at", list(styles.LEVELS), horizontal=True, index=list(styles.LEVELS).index(saved2.get("level", "Standard")) if saved2.get("level") in styles.LEVELS else 1,
                         help="Simple = plain words for beginners. Expert = compact and technical.")
        language = st.selectbox("Answer language", styles.LANGUAGES,
                                index=styles.LANGUAGES.index(saved2["language"]) if saved2.get("language") in styles.LANGUAGES else 0,
                                help="Reports and answers are written in this language. Source titles stay as published.")
        focus = st.radio("Topic focus", list(styles.FOCUS), index=list(styles.FOCUS).index(saved2["focus"]) if saved2.get("focus") in styles.FOCUS else 0,
                         help="'Any topic' researches health, tech, policy, sports... without forcing a financial angle.")
        large = st.toggle("Larger text", value=bool(saved2.get("large_text")))
        contrast = st.toggle("High contrast", value=bool(saved2.get("high_contrast")))
        aud = dict(level=level, language=language, focus=focus, large_text=large, high_contrast=contrast)
        if aud != {k: saved2.get(k, {"level": "Standard", "language": "English", "focus": "Finance & markets"}.get(k, False)) for k in aud}:
            store.save({**saved2, **aud})
            if (large, contrast) != (bool(saved2.get("large_text")), bool(saved2.get("high_contrast"))):
                st.rerun()  # CSS is applied at the top of the script
    ss["cfg"] = dict(
        style=styles.build(level, language, focus), focus=focus,
        model=model, temperature=temperature, n_articles=n_articles, dates=dates, exact=exact, use_cache=use_cache,
        sort_by={"Newest": "publishedAt", "Relevance": "relevancy", "Popularity": "popularity"}[sort_label],
    )

    if st.button("❓ Quick tour", width="stretch"):
        ss["show_tour"] = True
    st.markdown("**🕘 History**")
    if ss["history"]:
        for i, h in enumerate(reversed(ss["history"][-8:])):
            if st.button(f"{h['query'][:26]} · {h['ts']}", key=f"h{i}", width="stretch"):
                ss["current"] = h
        if st.button("Clear history", width="stretch"):
            ss["history"], ss["current"] = [], None
            st.rerun()
    else:
        st.caption("Your searches appear here.")

@st.dialog("Welcome to EquityIntel AI 👋", width="large")
def tour():
    st.markdown("""
**What you can do here**
- ⚡ **Live Market** · auto-refreshing quotes, indices, intraday charts and price alerts
- 🔍 **Research** · news search → cited report, tone analysis, companies mentioned, exports (PDF/Excel/HTML)
- 💬 **Ask AI** · ask follow-up questions about the articles; answers cite sources `[S1]`
- 📄 **Documents** · upload a PDF (annual report, filing) and ask questions with page citations
- ⚖️ **Compare** · two companies side by side · 💼 **Portfolio** · live profit/loss
- ⭐ **Watchlist** · saved tickers, saved reports and a one-click briefing

**Good to know**
- Prices come from Yahoo Finance and can be **delayed up to ~15 minutes**.
- Tone scores describe wording only. Nothing here is investment advice.
- Hover any chart and click the 📷 icon to save it as a PNG. The **Activity Log** shows what the app did.
""")
    if st.button("Got it, let's go", type="primary", width="stretch"):
        try:
            store.save({**store.load(), "tour_done": True})
        except OSError:
            pass
        ss["show_tour"] = False
        st.rerun()


if ss.pop("show_tour", False) or (not store.load().get("tour_done") and not ss.get("tour_seen")):
    ss["tour_seen"] = True
    tour()


@st.cache_data(ttl=60, show_spinner=False)
def strip_quotes():
    return live.get_quotes(list(live.INDICES.values()))


try:  # scrolling market strip on every page; hidden if data is unavailable
    _q = strip_quotes()
    _html = ticker_strip([(n, _q.get(s)) for n, s in live.INDICES.items()])
    if _html:
        st.markdown(_html, unsafe_allow_html=True)
except Exception:
    pass

log_event(log, "page_view", "debug", page=pg.title)
pg.run()
