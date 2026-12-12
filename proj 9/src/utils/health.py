"""Connection checks for Groq and NewsAPI. Messages never contain API keys."""
import time

DEFAULT_MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
_NOT_CHAT = ("whisper", "guard", "tts", "playai", "embed", "orpheus")  # non-chat models on Groq


def classify(exc: Exception) -> str:
    """Short, key-free explanation for a failed call."""
    name, msg = type(exc).__name__, str(exc).lower()
    if "authentication" in name.lower() or "401" in msg or "invalid api key" in msg:
        return "Invalid or revoked API key. Create a new one and update .env."
    if "ratelimit" in name.lower() or "429" in msg or "rate limit" in msg:
        return "Rate limit or quota reached. Wait a minute or check your plan."
    if "notfound" in name.lower() or "404" in msg or "decommission" in msg or "does not exist" in msg:
        return "Model not available for your account. Pick another model from the list."
    if any(k in name.lower() for k in ("connection", "proxy", "timeout")) or "connection" in msg:
        return "Network problem reaching the service (firewall, proxy or offline)."
    return f"Unexpected error ({name})."


def list_groq_models(api_key: str, timeout: float = 8.0) -> list[str]:
    """Chat-capable model ids available to this key, sorted. Raises on failure."""
    from groq import Groq

    client = Groq(api_key=api_key, timeout=timeout, max_retries=0)
    ids = [m.id for m in client.models.list().data]
    return sorted(i for i in ids if not any(x in i.lower() for x in _NOT_CHAT))


def check_groq(model: str | None = None) -> dict:
    """Initialise the client with .env settings, list models and make one tiny test call."""
    from config import get_settings
    from src import demo

    if demo.enabled():
        return dict(ok=True, message="Demo mode is on: no Groq call is made.", models=[], ms=0)
    s = get_settings()
    if s.groq_api_key.strip() in ("", "your_key", "your_groq_api_key_here"):
        return dict(ok=False, message="GROQ_API_KEY is not set in .env.", models=[], ms=None)
    model = model or s.groq_model
    t0 = time.perf_counter()
    models: list[str] = []
    note = ""
    try:
        models = list_groq_models(s.groq_api_key)
    except Exception as exc:  # listing is optional; the test call decides success
        note = f" (model list unavailable: {classify(exc)})"
    try:
        from langchain_config import _llm

        reply = _llm(model, 0.0).bind(max_tokens=8).invoke("Reply with the single word OK.")
        ms = round((time.perf_counter() - t0) * 1000)
        ok_text = str(getattr(reply, "content", "")).strip()[:20]
        warn = "" if not models or model in models else f" Note: '{model}' is not in your account's model list."
        return dict(ok=True, message=f"Connected. Model '{model}' replied '{ok_text}' in {ms} ms.{warn}{note}", models=models, ms=ms)
    except Exception as exc:
        return dict(ok=False, message=classify(exc) + note, models=models, ms=None)


def check_news() -> dict:
    """One minimal NewsAPI request (uses 1 of your daily requests)."""
    from src import demo
    from src.ingestion.news_service import NewsError, get_news_articles

    if demo.enabled():
        return dict(ok=True, message="Demo mode is on: sample articles are used, NewsAPI is not called.")
    t0 = time.perf_counter()
    try:
        n = len(get_news_articles("markets", page_size=1, use_cache=False))
        return dict(ok=True, message=f"Connected. NewsAPI answered in {round((time.perf_counter() - t0) * 1000)} ms ({n} result).")
    except NewsError as e:
        msg = str(e)
        hint = " Check NEWS_API_KEY, daily quota (free plan: 100/day) and network." if "failed" in msg else ""
        return dict(ok=False, message=msg + hint)


_PREFER = ("llama-3.3-70b", "llama-3.1-70b", "llama-3.1-8b", "llama", "gpt-oss", "qwen", "mixtral", "gemma")


def pick_fallback(api_key: str, bad_model: str) -> str | None:
    """A chat model the key CAN use, other than bad_model (preferred families first); None if unknown."""
    try:
        ids = [m for m in list_groq_models(api_key) if m != bad_model]
    except Exception:
        return None
    for fam in _PREFER:
        for m in ids:
            if fam in m.lower():
                return m
    return ids[0] if ids else None
