from types import SimpleNamespace
from unittest.mock import patch

from src.utils import health


class AuthenticationError(Exception): ...
class RateLimitError(Exception): ...
class NotFoundError(Exception): ...
class APIConnectionError(Exception): ...


def test_classify_is_helpful_and_key_free():
    assert "Invalid" in health.classify(AuthenticationError("401 invalid api key gsk_SECRET"))
    assert "Rate limit" in health.classify(RateLimitError("429"))
    assert "Model not available" in health.classify(NotFoundError("model has been decommissioned"))
    assert "Network" in health.classify(APIConnectionError("x"))
    assert "SECRET" not in health.classify(AuthenticationError("gsk_SECRET")) and "Unexpected" in health.classify(ValueError("x"))


def test_list_models_filters_non_chat():
    data = [SimpleNamespace(id=i) for i in ["whisper-large-v3", "llama-3.3-70b-versatile", "meta-llama/llama-guard-4-12b",
                                            "playai-tts", "llama-3.1-8b-instant"]]
    fake = SimpleNamespace(models=SimpleNamespace(list=lambda: SimpleNamespace(data=data)))
    with patch("groq.Groq", return_value=fake):
        assert health.list_groq_models("k") == ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]


def test_check_groq_missing_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    r = health.check_groq()
    assert not r["ok"] and ".env" in r["message"]


def test_check_groq_success_and_failure(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_testkey1234567890")

    class FakeLLM:
        def bind(self, **kw): return self
        def invoke(self, p): return SimpleNamespace(content="OK")

    with patch.object(health, "list_groq_models", return_value=["a-model"]), patch("langchain_config._llm", return_value=FakeLLM()):
        r = health.check_groq("a-model")
        assert r["ok"] and "OK" in r["message"] and r["models"] == ["a-model"]
        r2 = health.check_groq("other")
        assert r2["ok"] and "not in your account" in r2["message"]

    class BadLLM(FakeLLM):
        def invoke(self, p): raise NotFoundError("model not found")

    with patch.object(health, "list_groq_models", side_effect=APIConnectionError("x")), patch("langchain_config._llm", return_value=BadLLM()):
        r3 = health.check_groq("m")
        assert not r3["ok"] and "Model not available" in r3["message"] and "gsk_" not in r3["message"]
