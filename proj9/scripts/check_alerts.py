"""Check saved price alerts once. Schedule it (e.g. every 5 minutes) with Windows Task Scheduler:
    python scripts/check_alerts.py
Prints and logs each triggered alert; also sends Telegram if TELEGRAM_BOT_TOKEN/CHAT_ID are set.
Quotes are delayed (~15 min) and alerts fire once."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv  # noqa: E402

load_dotenv()
from src.analytics import live  # noqa: E402
from src.storage import alerts  # noqa: E402
from src.utils.logger import get_logger, log_event  # noqa: E402
from src.utils.notify import send_telegram, telegram_configured  # noqa: E402

log = get_logger()
pending = [a for a in alerts.load() if not a.get("fired")]
if not pending:
    print("No active alerts.")
    sys.exit(0)
quotes = live.get_quotes([a["sym"] for a in pending])
hits = alerts.evaluate(quotes)
for a, px in hits:
    msg = f"EquityIntel alert: {a['sym']} is {a['side']} {a['px']:,.2f} (now {px:,.2f}, delayed quote)"
    sent = send_telegram(msg) if telegram_configured() else False
    log_event(log, "alert_triggered", symbol=a["sym"], side=a["side"], target=a["px"], price=round(px, 4), via="script", telegram=sent)
    print(msg + (" [Telegram sent]" if sent else ""))
print(f"Checked {len(pending)} alert(s); {len(hits)} triggered.")
