import io

import pytest
from openpyxl import load_workbook

from src.reporting import export as ex
from src.storage import reports, settings

REC = {
    "id": "abcd1234", "query": "Reliance <b>Industries</b>", "ts": "10:00", "model": "m", "secs": 1.2,
    "report": "## 1. Executive Summary\nRevenue rose to ₹1,000 cr [S1] with **strong** growth.\n- Point <script>alert(1)</script>\n"
              "See [site](https://example.com/x).",
    "articles": [
        {"title": "=HYPERLINK(\"http://evil\")", "description": "d", "source": "Src", "published_at": "2026-12-01T10:00:00Z",
         "url": "https://ex.com/a", "tone": "Positive", "tone_score": 0.6},
        {"title": "<img src=x onerror=1>", "description": "d2", "source": "S2", "published_at": "2026-12-02T10:00:00Z",
         "url": "javascript:alert(1)", "tone": "Negative", "tone_score": -0.4},
    ],
}


def test_html_escapes_everything():
    h = ex.to_html(REC)
    assert "<script>" not in h and "<img src=x" not in h and "javascript:" not in h
    assert "&lt;script&gt;" in h and "<b>strong</b>" in h and 'href="https://example.com/x"' in h


def test_pdf_valid_and_nonempty():
    pdf = ex.to_pdf(REC)
    assert pdf.startswith(b"%PDF") and len(pdf) > 1500
    assert ex.to_pdf({**REC, "report": "", "articles": []}).startswith(b"%PDF")  # empty case


def test_xlsx_sheets_and_formula_injection():
    wb = load_workbook(io.BytesIO(ex.to_xlsx(REC)))
    assert wb.sheetnames == ["Report", "Articles", "Tone summary"]
    a = wb["Articles"]
    assert a["B2"].value.startswith("'=") and a["G3"].value in (None, "")  # formula neutralised, bad URL dropped
    t = wb["Tone summary"]
    assert t["B2"].value == 1 and t["B4"].value == 1 and t["B5"].value == pytest.approx(0.1)


def test_json_roundtrip():
    import json
    d = json.loads(ex.to_json(REC))
    assert d["query"] == REC["query"] and len(d["articles"]) == 2 and "disclaimer" in d


def test_reports_library(tmp_path, monkeypatch):
    monkeypatch.setattr(reports, "DIR", tmp_path / "saved")
    assert reports.list_saved() == []
    reports.save(REC)
    (tmp_path / "saved" / "bad.json").write_text("{not json")
    lst = reports.list_saved()
    assert len(lst) == 1 and lst[0]["n"] == 2 and lst[0]["has_report"]
    assert reports.load("abcd1234")["query"] == REC["query"]
    assert reports.load("../../etc/passwd") is None and not reports.delete("../x")
    with pytest.raises(ValueError):
        reports.save({**REC, "id": "../evil"})
    assert reports.delete("abcd1234") and reports.load("abcd1234") is None


def test_settings_roundtrip_and_garbage(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "PATH", tmp_path / "s.json")
    assert settings.load() == {}
    settings.save({"model": "x", "temperature": 0.3, "n_articles": 12, "sort_label": "Newest", "exact": True, "extra": 1})
    assert settings.load() == {"model": "x", "temperature": 0.3, "n_articles": 12, "sort_label": "Newest", "exact": True}
    (tmp_path / "s.json").write_text('{"temperature": "abc", "n_articles": 5}')
    assert settings.load() == {"n_articles": 5}
