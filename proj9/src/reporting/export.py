"""Report exports: PDF, Excel, HTML, JSON. All article/model text is escaped."""
import html
import io
import json
import os
import re
from datetime import datetime
from xml.sax.saxutils import escape as xesc

from src.utils.timefmt import local_str

DISCLAIMER = ("Generated from retrieved news articles only. Implications are interpretation, not investment "
              "advice. Verify before acting.")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def stamp() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


# --------------------------------------------------------------- markdown-lite
def md_blocks(text: str) -> list[tuple]:
    """('h', level, text) | ('li', text) | ('p', text) blocks from simple markdown."""
    out, para = [], []

    def flush():
        if para:
            out.append(("p", " ".join(para)))
            para.clear()

    for line in (text or "").splitlines():
        s = line.strip()
        if not s:
            flush()
        elif m := re.match(r"^(#{1,4})\s+(.*)", s):
            flush()
            out.append(("h", len(m.group(1)), m.group(2)))
        elif m := re.match(r"^[-*•]\s+(.*)", s):
            flush()
            out.append(("li", m.group(1)))
        else:
            para.append(s)
    flush()
    return out


def _inline_html(t: str) -> str:
    t = html.escape(t)
    t = _LINK.sub(lambda m: f'<a href="{m.group(2)}" rel="noopener">{m.group(1)}</a>', t)
    return _BOLD.sub(r"<b>\1</b>", t)


def _inline_pdf(t: str) -> str:
    t = _LINK.sub(lambda m: f"{m.group(1)} ({m.group(2)})", t)
    return _BOLD.sub(r"<b>\1</b>", xesc(t))


def _safe_url(u: str) -> str:
    return u if u.startswith(("http://", "https://")) else ""


# ------------------------------------------------------------------------ HTML
def to_html(rec: dict) -> str:
    body = []
    for b in md_blocks(rec.get("report") or "_No report generated._"):
        if b[0] == "h":
            body.append(f"<h{min(b[1] + 1, 4)}>{_inline_html(b[2])}</h{min(b[1] + 1, 4)}>")
        elif b[0] == "li":
            body.append(f"<ul><li>{_inline_html(b[1])}</li></ul>")
        else:
            body.append(f"<p>{_inline_html(b[1])}</p>")
    rows = "".join(
        f'<tr><td>S{i}</td><td><a href="{html.escape(_safe_url(a["url"]))}" rel="noopener">{html.escape(a["title"])}</a></td>'
        f'<td>{html.escape(a["source"])}</td><td>{html.escape(a["published_at"][:10])}</td>'
        f'<td>{html.escape(str(a.get("tone", "")))}</td></tr>' for i, a in enumerate(rec["articles"], 1))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Research report: {html.escape(rec["query"])}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;line-height:1.55;color:#1f2937}}
h1{{color:#4f46e5}}table{{border-collapse:collapse;width:100%;font-size:.9rem}}td,th{{border-bottom:1px solid #e5e7eb;padding:6px;text-align:left}}
.meta,.dis{{color:#6b7280;font-size:.85rem}}</style></head><body>
<h1>Research report: {html.escape(rec["query"])}</h1>
<p class="meta">Generated {stamp()} · articles retrieved {html.escape(local_str(rec.get("fetched_at")))} · model {html.escape(str(rec.get("model", "")))} · {len(rec["articles"])} sources</p>
{"".join(body)}<h2>Retrieved sources</h2>
<table><tr><th>ID</th><th>Title</th><th>Publisher</th><th>Date</th><th>Tone</th></tr>{rows}</table>
<p class="dis">{DISCLAIMER}</p></body></html>"""


# ------------------------------------------------------------------------- PDF
def _font() -> tuple[str, str]:
    """Regular/bold font names; prefers a Unicode TTF so symbols like the rupee sign render."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    pairs = [("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
             ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
             ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf")]
    for reg, bold in pairs:
        if os.path.exists(reg) and os.path.exists(bold):
            try:
                pdfmetrics.registerFont(TTFont("EI-Reg", reg))
                pdfmetrics.registerFont(TTFont("EI-Bold", bold))
                pdfmetrics.registerFontFamily("EI-Reg", normal="EI-Reg", bold="EI-Bold")
                return "EI-Reg", "EI-Bold"
            except Exception:
                pass
    return "Helvetica", "Helvetica-Bold"


def _latin(t: str, unicode_ok: bool) -> str:
    if unicode_ok:
        return t
    return t.replace("₹", "Rs ").encode("latin-1", "replace").decode("latin-1")


def to_pdf(rec: dict) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

    reg, bold = _font()
    uni = reg != "Helvetica"
    T = lambda s: _latin(s, uni)  # noqa: E731
    base = ParagraphStyle("b", fontName=reg, fontSize=10, leading=14, spaceAfter=6)
    h1 = ParagraphStyle("h1", parent=base, fontName=bold, fontSize=18, leading=22, textColor=colors.HexColor("#4f46e5"))
    h2 = ParagraphStyle("h2", parent=base, fontName=bold, fontSize=13, leading=17, spaceBefore=8)
    small = ParagraphStyle("s", parent=base, fontSize=8.5, leading=11, textColor=colors.HexColor("#6b7280"))
    story = [Paragraph(T(f"Research report: {xesc(rec['query'])}"), h1),
             Paragraph(T(f"Generated {stamp()} · articles retrieved {local_str(rec.get('fetched_at'))} · model {xesc(str(rec.get('model', '')))} · {len(rec['articles'])} sources"), small),
             Spacer(1, 6)]
    items = []

    def flush_items():
        if items:
            story.append(ListFlowable(list(items), bulletType="bullet", leftIndent=14))
            items.clear()

    for b in md_blocks(rec.get("report") or "No report generated."):
        if b[0] == "li":
            items.append(ListItem(Paragraph(T(_inline_pdf(b[1])), base)))
            continue
        flush_items()
        story.append(Paragraph(T(_inline_pdf(b[2])), h2) if b[0] == "h" else Paragraph(T(_inline_pdf(b[1])), base))
    flush_items()
    story.append(Paragraph("Retrieved sources", h2))
    for i, a in enumerate(rec["articles"], 1):
        story.append(Paragraph(T(f"<b>[S{i}]</b> {xesc(a['title'])}<br/>{xesc(a['source'])} · {xesc(a['published_at'][:10])}"
                                 f" · {xesc(str(a.get('tone', '')))}<br/>{xesc(_safe_url(a['url']))}"), small))
    story += [Spacer(1, 8), Paragraph(DISCLAIMER, small)]

    def footer(c, d):
        c.saveState()
        c.setFont(reg, 8)
        c.setFillColor(colors.grey)
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"EquityIntel AI · page {d.page}")
        c.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                      bottomMargin=16 * mm, title=f"Research report: {rec['query']}").build(
        story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


# ----------------------------------------------------------------------- Excel
def _cell(v):
    """Neutralise spreadsheet formula injection from external text."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v


def to_xlsx(rec: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    head = PatternFill("solid", fgColor="4F46E5")
    ws.append(["Research report", _cell(rec["query"])])
    ws.append(["Generated", stamp()])
    ws.append(["Articles retrieved", local_str(rec.get("fetched_at"))])
    ws.append(["Model", _cell(str(rec.get("model", "")))])
    ws.append([])
    for b in md_blocks(rec.get("report") or "No report generated."):
        txt = b[2] if b[0] == "h" else ("• " + b[1] if b[0] == "li" else b[1])
        ws.append([_cell(re.sub(r"\*\*(.+?)\*\*", r"\1", txt))])
        if b[0] == "h":
            ws.cell(ws.max_row, 1).font = Font(bold=True, size=12)
    ws.append([])
    ws.append([DISCLAIMER])
    ws.column_dimensions["A"].width = 110
    for r in ws.iter_rows(min_row=5):
        r[0].alignment = Alignment(wrap_text=True, vertical="top")
    ws["A1"].font = Font(bold=True, size=14)

    wa = wb.create_sheet("Articles")
    wa.append(["ID", "Title", "Publisher", "Published (UTC)", "Tone", "Tone score", "URL", "Description"])
    for c in wa[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), head
    for i, a in enumerate(rec["articles"], 1):
        wa.append([f"S{i}", _cell(a["title"]), _cell(a["source"]), a["published_at"], a.get("tone", ""),
                   a.get("tone_score", ""), _cell(_safe_url(a["url"])), _cell(a["description"])])
    for col, w in zip("ABCDEFGH", (6, 60, 20, 22, 10, 11, 50, 70)):
        wa.column_dimensions[col].width = w
    wa.freeze_panes = "A2"
    wa.auto_filter.ref = wa.dimensions

    wt = wb.create_sheet("Tone summary")
    wt.append(["Tone", "Articles"])
    for c in wt[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), head
    for tone in ("Positive", "Neutral", "Negative"):
        wt.append([tone, sum(1 for a in rec["articles"] if a.get("tone") == tone)])
    scores = [a["tone_score"] for a in rec["articles"] if isinstance(a.get("tone_score"), (int, float))]
    wt.append(["Average tone score (-1..+1, VADER baseline)", round(sum(scores) / len(scores), 3) if scores else None])
    wt.column_dimensions["A"].width = 46
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ------------------------------------------------------------------------ JSON
def to_json(rec: dict) -> str:
    keep = {k: rec.get(k) for k in ("id", "query", "ts", "fetched_at", "report_at", "model", "secs", "report", "articles")}
    return json.dumps({"generated_at": stamp(), "disclaimer": DISCLAIMER, **keep}, indent=2, ensure_ascii=False)
