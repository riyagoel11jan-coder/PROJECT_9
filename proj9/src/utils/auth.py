"""Optional shared-passcode gate (guide Task 7.1). Active only when APP_PASSWORD is set in .env.
This is a simple access gate for a small trusted group, not per-user accounts."""
import hmac
import os
import time

MAX_FAILS, LOCK_SECONDS = 5, 60


def configured() -> bool:
    return bool(os.getenv("APP_PASSWORD", "").strip())


def verify(candidate: str) -> bool:
    """Constant-time comparison against APP_PASSWORD."""
    expected = os.getenv("APP_PASSWORD", "")
    return bool(expected) and hmac.compare_digest(candidate.encode(), expected.encode())


def require_login() -> bool:
    """Render a passcode form until the session is authorised. Returns True when the app may proceed."""
    import streamlit as st

    from src.utils.logger import get_logger, log_event

    if not configured():
        return True
    ss, log = st.session_state, get_logger()
    if ss.get("authed"):
        return True
    st.markdown("### 🔒 EquityIntel AI")
    st.caption("Enter the access passcode to continue.")
    locked = ss.get("lock_until", 0) - time.time()
    with st.form("login"):
        pw = st.text_input("Passcode", type="password", disabled=locked > 0)
        ok = st.form_submit_button("Unlock", type="primary", disabled=locked > 0)
    if locked > 0:
        st.error(f"Too many attempts. Try again in {int(locked) + 1} seconds.")
    elif ok:
        if verify(pw):
            ss["authed"], ss["fails"] = True, 0
            log_event(log, "login", status="ok")
            st.rerun()
        ss["fails"] = ss.get("fails", 0) + 1
        log_event(log, "login", "warning", status="denied", fails=ss["fails"])
        if ss["fails"] >= MAX_FAILS:
            ss["lock_until"], ss["fails"] = time.time() + LOCK_SECONDS, 0
        st.error("Incorrect passcode.")
    return False
