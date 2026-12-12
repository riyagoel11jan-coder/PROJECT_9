"""Optional Telegram notifications. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env."""
import os


def telegram_configured() -> bool:
    return bool(os.getenv("TELEGRAM_BOT_TOKEN", "").strip() and os.getenv("TELEGRAM_CHAT_ID", "").strip())


def send_telegram(text: str, timeout: float = 10.0) -> bool:
    """Send a message; returns False (never raises, never logs the token) on any failure."""
    if not telegram_configured():
        return False
    try:
        import requests

        r = requests.post(
            f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN'].strip()}/sendMessage",
            json={"chat_id": os.environ["TELEGRAM_CHAT_ID"].strip(), "text": text[:3500]}, timeout=timeout)
        return r.ok
    except Exception:
        return False
