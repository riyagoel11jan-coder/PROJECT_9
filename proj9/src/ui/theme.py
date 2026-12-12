import streamlit as st

from src.utils.timefmt import ago, local_str, parse_iso

ACCENT = "#6C63FF"
UP, DOWN = "#16a34a", "#dc2626"
PLOT_CFG = {"displaylogo": False,
            "toImageButtonOptions": {"format": "png", "scale": 2, "filename": "equityintel_chart"}}  # camera icon = PNG screenshot
TONE_STYLE = {"Positive": ("🟢", UP), "Neutral": ("⚪", "#6b7280"), "Negative": ("🔴", DOWN)}


def inject_css(large: bool = False, contrast: bool = False) -> None:
    extra = (".stApp {zoom: 1.18;} .stApp p, .stApp label, .stApp li {line-height: 1.6;}" if large else "") + (
        f".card, div[data-testid='stMetric'], .feat, .ticker {{border-color: currentColor !important; border-width: 2px !important;}} "
        ".pill {font-weight: 800;} a {text-decoration: underline;} :focus-visible {outline: 3px solid #000 !important; outline-offset: 2px;} "
        ".stApp {--text-color: #000;} .meta, .feat span {opacity: 1 !important;}" if contrast else "")
    st.markdown(
        f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp, button, input, textarea {{font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;}}
.block-container {{padding-top: 3.2rem; max-width: 1300px;}}
header [data-testid="stToolbar"] .stAppDeployButton, .stAppDeployButton {{display: none;}}
h1, h2, h3 {{letter-spacing: -.02em;}}
@keyframes flow {{0%{{background-position:0% 50%}}50%{{background-position:100% 50%}}100%{{background-position:0% 50%}}}}
@keyframes scroll {{from{{transform:translateX(0)}}to{{transform:translateX(-50%)}}}}
@keyframes pulse {{0%{{box-shadow:0 0 0 0 rgba(22,163,74,.6)}}70%{{box-shadow:0 0 0 8px rgba(22,163,74,0)}}100%{{box-shadow:0 0 0 0 rgba(22,163,74,0)}}}}
@keyframes rise {{from{{opacity:0; transform:translateY(8px)}}to{{opacity:1; transform:none}}}}
.block-container > div {{animation: rise .35s ease both;}}

/* hero */
.hero {{position: relative; overflow: hidden; padding: 1.5rem 1.9rem; border-radius: 20px; color: #fff; margin-bottom: 1.1rem;
  background: linear-gradient(120deg, {ACCENT}, #3B82F6, #06B6D4, #8B5CF6); background-size: 300% 300%;
  animation: flow 14s ease infinite; box-shadow: 0 10px 34px rgba(108,99,255,.30);}}
.hero::before {{content:""; position:absolute; right:-60px; top:-80px; width:260px; height:260px; border-radius:50%;
  background: radial-gradient(circle, rgba(255,255,255,.28), rgba(255,255,255,0) 70%);}}
.hero::after {{content:""; position:absolute; left:38%; bottom:-110px; width:300px; height:200px; border-radius:50%;
  background: radial-gradient(circle, rgba(255,255,255,.16), rgba(255,255,255,0) 70%);}}
.hero h1 {{position: relative; margin: 0; font-size: 1.9rem; color: #fff; padding: 0; font-weight: 700;}}
.hero p {{position: relative; margin: .35rem 0 0; opacity: .95; font-size: 1rem;}}

/* sidebar */
[data-testid="stSidebar"] {{border-right: 1px solid rgba(128,128,128,.18);}}
[data-testid="stSidebarNav"] a, [data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] {{border-radius: 10px; transition: background .15s, transform .15s;}}
[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"]:hover {{transform: translateX(2px);}}
[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"][aria-current="page"] {{
  background: linear-gradient(90deg, {ACCENT}30, {ACCENT}10); box-shadow: inset 3px 0 0 {ACCENT}; font-weight: 600;}}
[data-testid="stSidebar"] [data-testid="stExpander"] {{border-radius: 12px;}}

/* ticker */
.ticker {{overflow: hidden; white-space: nowrap; border-radius: 12px; margin-bottom: .9rem; padding: .5rem 0;
  border: 1px solid rgba(128,128,128,.22); background: rgba(128,128,128,.06);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 4%, #000 96%, transparent);
  mask-image: linear-gradient(90deg, transparent, #000 4%, #000 96%, transparent);}}
.ticker .track {{display: inline-block; animation: scroll 38s linear infinite;}}
.ticker:hover .track {{animation-play-state: paused;}}
.ticker span.t {{display: inline-block; margin: 0 1.4rem; font-size: .86rem; font-variant-numeric: tabular-nums;}}
.up {{color: {UP}; font-weight: 600;}} .down {{color: {DOWN}; font-weight: 600;}}

/* cards */
.card {{border: 1px solid rgba(128,128,128,.22); border-left: 4px solid var(--tone, {ACCENT}); border-radius: 14px;
  padding: .95rem 1.15rem; margin-bottom: .75rem; background: rgba(128,128,128,.055); transition: all .18s;}}
.card:hover {{border-color: {ACCENT}; border-left-color: var(--tone, {ACCENT}); transform: translateY(-2px);
  box-shadow: 0 8px 22px rgba(108,99,255,.16);}}
.card h4 {{margin: 0 0 .3rem; font-size: 1.03rem; line-height: 1.35;}}
.card a {{text-decoration: none; color: inherit;}}
.card a:hover {{color: {ACCENT};}}
.meta {{font-size: .8rem; opacity: .78; margin-bottom: .4rem;}}
.pill {{display:inline-block; padding: 1px 10px; border-radius: 999px; font-size: .72rem;
  background: {ACCENT}22; color: {ACCENT}; font-weight: 600; margin-right: 6px;}}
.live-dot {{display:inline-block; width:9px; height:9px; border-radius:50%; background:{UP};
  margin-right:6px; animation: pulse 1.8s infinite;}}
.status {{display:inline-block; padding: 3px 12px; border-radius: 999px; font-size: .8rem; font-weight: 600;
  border: 1px solid rgba(128,128,128,.3);}}

/* landing feature cards */
.features {{display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: .9rem; margin: .6rem 0 1rem;}}
.feat {{border: 1px solid rgba(128,128,128,.22); border-radius: 16px; padding: 1.1rem 1.2rem;
  background: linear-gradient(160deg, {ACCENT}14, rgba(128,128,128,.04)); transition: all .18s;}}
.feat:hover {{transform: translateY(-3px); box-shadow: 0 10px 26px rgba(108,99,255,.18); border-color: {ACCENT};}}
.feat .ic {{font-size: 1.6rem;}} .feat b {{display:block; margin: .35rem 0 .2rem; font-size: 1rem;}}
.feat span {{font-size: .86rem; opacity: .8;}}

/* widgets */
div[data-testid="stMetric"] {{border: 1px solid rgba(128,128,128,.22); border-left: 4px solid {ACCENT};
  border-radius: 14px; padding: .7rem 1.05rem; background: rgba(128,128,128,.055); transition: all .15s;}}
div[data-testid="stMetric"]:hover {{transform: translateY(-2px); box-shadow: 0 8px 18px rgba(0,0,0,.08);}}
div[data-testid="stMetricValue"] {{font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: -.02em;}}
.stButton>button, .stDownloadButton>button, .stFormSubmitButton>button {{border-radius: 11px; font-weight: 500; transition: all .15s;}}
.stButton>button:hover, .stDownloadButton>button:hover {{transform: translateY(-1px); border-color: {ACCENT}; color: {ACCENT};}}
.stButton>button[kind="primary"], .stFormSubmitButton>button[kind="primary"] {{
  background: linear-gradient(135deg, {ACCENT}, #4F8BFF); border: 0; color: #fff; box-shadow: 0 4px 14px rgba(108,99,255,.35);}}
.stButton>button[kind="primary"]:hover, .stFormSubmitButton>button[kind="primary"]:hover {{
  color: #fff; filter: brightness(1.08); box-shadow: 0 6px 18px rgba(108,99,255,.45);}}
div[data-testid="stMainBlockContainer"] .stButton>button p {{white-space: normal; line-height: 1.25;}}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {{border-radius: 11px !important;}}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within {{box-shadow: 0 0 0 3px {ACCENT}33;}}
.stTabs [data-baseweb="tab-list"] {{gap: 4px; border-bottom: 1px solid rgba(128,128,128,.2);}}
.stTabs [data-baseweb="tab"] {{border-radius: 10px 10px 0 0; padding: 9px 16px; transition: background .15s;}}
.stTabs [data-baseweb="tab"]:hover {{background: {ACCENT}14;}}
.stTabs [aria-selected="true"] {{font-weight: 600;}}
[data-testid="stExpander"], [data-testid="stStatusWidget"], div[data-testid="stStatus"] {{border-radius: 14px;}}
[data-testid="stChatMessage"] {{border-radius: 16px; border: 1px solid rgba(128,128,128,.18); background: rgba(128,128,128,.04);}}
[data-testid="stDataFrame"] {{border-radius: 12px; overflow: hidden;}}
[data-testid="stAlert"] {{border-radius: 12px;}}
::-webkit-scrollbar {{width: 10px; height: 10px;}} ::-webkit-scrollbar-thumb {{background: rgba(128,128,128,.35); border-radius: 8px;}}
.disclaimer {{font-size: .78rem; opacity: .65; margin-top: 1rem;}}
@media (max-width: 640px) {{.block-container {{padding: 3rem .8rem 1rem;}} .hero {{padding: .95rem 1.05rem;}}
  .hero h1 {{font-size: 1.35rem;}} .ticker span.t {{margin: 0 .8rem; font-size: .78rem;}} .card {{padding: .7rem .8rem;}}}}
@media (prefers-reduced-motion: reduce) {{.hero, .ticker .track, .live-dot, .block-container > div {{animation: none;}}}}
{extra}</style>""",
        unsafe_allow_html=True,
    )


FEATURES = [("🔍", "Research", "Pull recent news and get a cited five-section report."),
            ("💬", "Ask AI", "Question the articles; every answer cites its sources."),
            ("⚡", "Live Market", "Delayed quotes, intraday charts and saved price alerts."),
            ("📄", "Documents", "Upload a PDF and ask questions grounded in its pages.")]


def feature_cards() -> str:
    return '<div class="features">' + "".join(
        f'<div class="feat"><div class="ic">{i}</div><b>{t}</b><span>{d}</span></div>' for i, t, d in FEATURES) + "</div>"


def hero(title: str, sub: str) -> None:
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{sub}</p></div>', unsafe_allow_html=True)


def tone_badge(tone: str) -> str:
    icon, color = TONE_STYLE.get(tone, TONE_STYLE["Neutral"])
    return f'<span class="pill" style="background:{color}22;color:{color}">{icon} {tone}</span>'


def _when(iso: str) -> str:
    dt = parse_iso(iso)
    return f"{local_str(iso, '%d %b, %H:%M %Z')} · {ago(dt)}" if dt else iso[:10]


def article_card(i: int, a: dict) -> str:
    return (
        f'<div class="card" style="--tone:{TONE_STYLE.get(a.get("tone", "Neutral"), TONE_STYLE["Neutral"])[1]}"><div class="meta"><span class="pill">S{i}</span>'
        f'{tone_badge(a.get("tone", "Neutral"))}{a["source"]} · {_when(a["published_at"])}</div>'
        f'<h4><a href="{a["url"]}" target="_blank" rel="noopener">{a["title"]}</a></h4>'
        f'<div>{a["description"]}</div></div>'
    )


def ticker_strip(items: list[tuple[str, dict]]) -> str:
    """Scrolling marquee HTML from [(label, quote)] (quotes with None pct are skipped)."""
    parts = []
    for name, q in items:
        if not q or q.get("pct") is None:
            continue
        cls, arrow = ("up", "▲") if q["pct"] >= 0 else ("down", "▼")
        parts.append(f'<span class="t"><b>{name}</b> {q["last"]:,.2f} '
                     f'<span class="{cls}">{arrow} {q["pct"]:+.2f}%</span></span>')
    if not parts:
        return ""
    row = "".join(parts)
    return f'<div class="ticker"><div class="track">{row}{row}</div></div>'


def style_fig(fig, height: int = 380):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=40, b=0), hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=1.08))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,.18)")
    return fig
