import pathlib
import re

from src import glossary, styles


def test_style_levels_languages_focus():
    assert "complete beginner" in styles.build("Simple")
    assert "Hindi" in styles.build("Standard", "Hindi") and "[S1]" in styles.build("Standard", "Hindi")
    assert "may not be about business" in styles.build("Standard", "English", "Any topic")
    assert "Hindi" not in styles.build("Standard", "English")
    assert "Klingon" not in styles.build("Standard", "Klingon")  # unknown language ignored, no injection of arbitrary text
    assert styles.build("Standard", "English", "Finance & markets").startswith("Output style")


def test_style_is_appended_to_prompt(monkeypatch):
    import langchain_config as lc
    from langchain_core.prompts import PromptTemplate
    from langchain_core.runnables import RunnableLambda
    seen = {}

    def fake(model=None, temperature=None):
        def run(pv):
            seen["text"] = pv.to_string()
            return "ok"
        return RunnableLambda(run)
    monkeypatch.setattr(lc, "_llm", fake)
    "".join(lc._stream(PromptTemplate.from_template("Q {x}"), {"x": "{braces}"}, "m", 0.1, styles.build("Simple", "Spanish")))
    assert "Q {braces}" in seen["text"] and "Spanish" in seen["text"] and "beginner" in seen["text"]


def test_glossary_search():
    assert "RSI" in glossary.search("momentum")
    assert glossary.search("zzzz") == {}
    assert all(v[0] == "Risk" for v in glossary.search("", "Risk").values())


def test_launchers_and_settings_keys():
    root = pathlib.Path(__file__).resolve().parents[1]
    assert "streamlit run app.py" in (root / "run.bat").read_text()
    from src.storage.settings import KEYS
    assert {"level", "language", "focus", "large_text", "high_contrast"} <= KEYS.keys()


def test_saving_every_setting_roundtrips(tmp_path, monkeypatch):
    from src.storage import settings
    monkeypatch.setattr(settings, "PATH", tmp_path / "s.json")
    full = dict(model="m", temperature=0.3, n_articles=5, sort_label="Newest", exact=True, tour_done=True,
                use_cache=False, lite_mode=True, level="Simple", language="Hindi", focus="Any topic",
                large_text=True, high_contrast=True)
    settings.save(full)  # used to raise: 'level' collided with log_event(level=...)
    assert settings.load() == full
