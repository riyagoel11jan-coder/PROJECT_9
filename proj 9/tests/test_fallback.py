import pytest

import langchain_config as lc
from src.utils import health


class NotFound(Exception):
    pass


def fake_llm_factory(calls, bad="bad-model"):
    from langchain_core.runnables import RunnableLambda

    def make(model=None, temperature=None):
        calls.append(model)

        def run(_):
            if model == bad:
                raise NotFound("Error code: 404 - model does not exist")
            return "answer text"
        return RunnableLambda(run)
    return make


def test_falls_back_once_and_says_so(monkeypatch):
    from langchain_core.prompts import PromptTemplate
    calls = []
    monkeypatch.setattr(lc, "_llm", fake_llm_factory(calls))
    monkeypatch.setattr(health, "pick_fallback", lambda k, m: "good-model")
    out = "".join(lc._stream(PromptTemplate.from_template("hi {x}"), {"x": 1}, "bad-model", 0.2))
    assert calls == ["bad-model", "good-model"]
    assert "good-model" in out and "answer text" in out


def test_other_errors_not_swallowed(monkeypatch):
    from langchain_core.prompts import PromptTemplate

    class Boom(Exception):
        pass

    def make(model=None, temperature=None):
        from langchain_core.runnables import RunnableLambda
        return RunnableLambda(lambda _: (_ for _ in ()).throw(Boom("kaput")))
    monkeypatch.setattr(lc, "_llm", make)
    with pytest.raises(Boom):
        "".join(lc._stream(PromptTemplate.from_template("hi"), {}, "m", 0.2))


def test_pick_fallback_prefers_llama(monkeypatch):
    monkeypatch.setattr(health, "list_groq_models", lambda k: ["gemma2-9b-it", "llama-3.1-8b-instant", "bad"])
    assert health.pick_fallback("k", "bad") == "llama-3.1-8b-instant"
    monkeypatch.setattr(health, "list_groq_models", lambda k: (_ for _ in ()).throw(RuntimeError()))
    assert health.pick_fallback("k", "bad") is None
