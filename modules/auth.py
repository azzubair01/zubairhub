from collections import deque
from datetime import datetime
import html
import logging
import os
import threading
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st

logger = logging.getLogger("zubairhub.auth")

MYT_TZ = ZoneInfo("Asia/Kuala_Lumpur")
MAX_AUDIT_EVENTS = 200


class _AuditLogStore:
    """Thread-safe in-memory ring buffer tracking sign-in attempts across sessions."""

    def __init__(self, maxlen: int = MAX_AUDIT_EVENTS) -> None:
        self._lock = threading.Lock()
        self._events: deque[dict[str, str]] = deque(maxlen=maxlen)

    def add(self, entry: dict[str, str]) -> None:
        with self._lock:
            self._events.appendleft(entry)

    def list_events(self) -> list[dict[str, str]]:
        with self._lock:
            return list(self._events)


@st.cache_resource
def _get_audit_store() -> _AuditLogStore:
    return _AuditLogStore()


def _get_secret(key: str, default: Any = None) -> Any:
    """Safely read a key from st.secrets, falling back to environment variables."""
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    env_val = os.getenv(key)
    return env_val if env_val is not None else default


def is_dev_bypass_enabled() -> bool:
    """
    Explicit opt-in local development bypass.
    Only enabled when AUTH_DEV_BYPASS=true is explicitly set in local environment.
    Never triggers automatically when secrets are missing.
    """
    return os.getenv("AUTH_DEV_BYPASS", "").strip().lower() in {"1", "true", "yes"}


def is_oidc_configured() -> bool:
    """Return True when Streamlit's [auth] OIDC secrets section is configured."""
    try:
        auth_cfg = st.secrets.get("auth")
        if not auth_cfg:
            return False
        required_keys = (
            "redirect_uri",
            "cookie_secret",
            "client_id",
            "client_secret",
            "server_metadata_url",
        )
        return all(bool(str(auth_cfg.get(k, "")).strip()) for k in required_keys)
    except Exception:
        return False


def get_allowed_emails() -> set[str]:
    """Resolve the strict allowlist of authorized lowercase email addresses."""
    raw = _get_secret("ALLOWED_EMAILS", [])
    if isinstance(raw, str):
        items = [part.strip().lower() for part in raw.split(",") if part.strip()]
        return set(items)
    try:
        return {str(item).strip().lower() for item in raw if str(item).strip()}
    except TypeError:
        return set()


def _extract_client_metadata() -> tuple[str, str]:
    """Safely inspect client IP (forwarded) and User-Agent headers when available."""
    ip = "unknown"
    ua = "unknown"
    try:
        headers = st.context.headers
        if headers:
            fwd = headers.get("X-Forwarded-For") or headers.get("x-forwarded-for") or ""
            if fwd:
                ip = str(fwd).split(",")[0].strip()[:64]
            raw_ua = headers.get("User-Agent") or headers.get("user-agent") or ""
            if raw_ua:
                ua = str(raw_ua).strip()[:140]
    except Exception:
        pass
    return ip, ua


def _send_webhook_async(entry: dict[str, str]) -> None:
    """
    Optionally push a real-time access alert to Discord, Slack, or Telegram
    in a background daemon thread so login latency stays zero.
    """
    webhook_url = str(_get_secret("AUDIT_WEBHOOK_URL", "") or "").strip()
    tg_token = str(_get_secret("TELEGRAM_BOT_TOKEN", "") or "").strip()
    tg_chat_id = str(_get_secret("TELEGRAM_CHAT_ID", "") or "").strip()

    if not webhook_url and not (tg_token and tg_chat_id):
        return

    icon = "✅" if entry["status"] == "ALLOWED" else "🚫"
    message = (
        f"{icon} **ZubairHub Access {entry['status']}**\n"
        f"• Email: `{entry['email']}`\n"
        f"• Name: {entry['name']}\n"
        f"• Time (MYT): {entry['timestamp']}\n"
        f"• IP: `{entry['ip']}`"
    )

    def _deliver() -> None:
        if webhook_url.startswith("https://"):
            try:
                # Compatible with both Discord ("content") and Slack ("text") webhooks
                payload = {"content": message, "text": message}
                requests.post(webhook_url, json=payload, timeout=5)
            except Exception:
                logger.debug("Audit webhook delivery failed", exc_info=True)

        if tg_token and tg_chat_id:
            try:
                tg_url = f"https://api.telegram.org/bot{tg_token}/sendMessage"
                requests.post(
                    tg_url,
                    json={"chat_id": tg_chat_id, "text": message.replace("**", "")},
                    timeout=5,
                )
            except Exception:
                logger.debug("Telegram audit alert delivery failed", exc_info=True)

    threading.Thread(target=_deliver, daemon=True).start()


def _record_access_event(status: str, email: str, name: str, reason: str = "") -> None:
    """Record a deduplicated sign-in audit event for the current session."""
    dedupe_key = f"{status}:{email}:{reason}"
    if st.session_state.get("_zh_auth_audit_key") == dedupe_key:
        return
    st.session_state["_zh_auth_audit_key"] = dedupe_key

    ts = datetime.now(MYT_TZ).strftime("%Y-%m-%d %H:%M:%S MYT")
    ip, ua = _extract_client_metadata()

    entry = {
        "timestamp": ts,
        "status": status,
        "email": email or "unknown",
        "name": name or "—",
        "ip": ip,
        "client": ua,
        "reason": reason or ("Authorized owner" if status == "ALLOWED" else "Not on allowlist"),
    }
    _get_audit_store().add(entry)

    log_line = (
        f"ACCESS_{status} email={entry['email']} name={entry['name']!r} "
        f"ip={entry['ip']} time={entry['timestamp']} reason={entry['reason']!r}"
    )
    if status == "ALLOWED":
        logger.info(log_line)
    else:
        logger.warning(log_line)

    _send_webhook_async(entry)


def _render_centered_auth_shell(title: str, subtitle: str, badge_text: str, badge_color: str = "primary") -> None:
    st.markdown(
        f"""
        <div style="max-width: 520px; margin: 2.5rem auto 1rem auto; text-align: center; animation: zhFadeUp 380ms var(--zh-ease) both;">
            <div style="
                width: 54px; height: 54px; margin: 0 auto 1rem auto;
                border-radius: 14px;
                background: var(--zh-primary-soft);
                border: 1px solid var(--zh-primary-border);
                display: flex; align-items: center; justify-content: center;
                font-size: 1.55rem;
            ">🔐</div>
            <h1 class="zh-page-title" style="font-size: 1.85rem; margin-bottom: 0.45rem;">
                {html.escape(title)}
            </h1>
            <p class="zh-page-subtitle" style="margin: 0 auto; max-width: 44ch;">
                {html.escape(subtitle)}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid:
        st.badge(badge_text, icon=":material/verified_user:", color=badge_color)


def _render_setup_required_screen() -> None:
    _render_centered_auth_shell(
        title="ZubairHub · Authentication Setup Required",
        subtitle=(
            "This app is locked in fail-closed private mode. Configure Auth0 (or any OIDC provider) "
            "and ALLOWED_EMAILS in Streamlit Cloud Secrets to sign in."
        ),
        badge_text="Fail-Closed Protection Active",
        badge_color="orange",
    )

    _, center, _ = st.columns([0.6, 2.2, 0.6])
    with center:
        with st.card(
            label="Quick Setup (Auth0 Free Tier + Streamlit Cloud Secrets)",
            icon=":material/settings:",
            border=True,
        ):
            st.markdown(
                """
                1. Create a free **Regular Web Application** at [auth0.com](https://auth0.com/) (no GCP or credit card needed).
                2. In Auth0 Application **Settings**, add:
                   - **Allowed Callback URLs:** `https://<your-app>.streamlit.app/oauth2callback`
                   - **Allowed Logout URLs:** `https://<your-app>.streamlit.app/`
                   - **Allowed Web Origins:** `https://<your-app>.streamlit.app`
                3. Paste the configuration below into Streamlit Cloud **App Settings → Secrets**:
                """
            )
            st.code(
                """ALLOWED_EMAILS = ["azzubairazeman@gmail.com"]

[auth]
redirect_uri = "https://<your-app>.streamlit.app/oauth2callback"
cookie_secret = "<32+ random characters>"
client_id = "<auth0-client-id>"
client_secret = "<auth0-client-secret>"
server_metadata_url = "https://<your-tenant>.auth0.com/.well-known/openid-configuration"

# Optional instant login alerts (Discord/Slack webhook):
# AUDIT_WEBHOOK_URL = "https://discord.com/api/webhooks/..."
""",
                language="toml",
            )
            st.caption("For local development without OAuth, set `AUTH_DEV_BYPASS=true` in your local `.env` file.")


def _render_sign_in_screen() -> None:
    _render_centered_auth_shell(
        title="ZubairHub · Private Workspace",
        subtitle="Sign in with your authorized account to access Azzubair's data and AI tools.",
        badge_text="OIDC Protected · Auth0",
        badge_color="primary",
    )

    _, center, _ = st.columns([1, 1.4, 1])
    with center:
        with st.card(label="Owner Sign-In", icon=":material/lock:", border=True):
            st.write("Access is restricted to verified, allowlisted email addresses. All sign-in attempts are audited.")
            st.button(
                "Sign in",
                on_click=st.login,
                type="primary",
                icon=":material/login:",
                width="stretch",
            )


def _render_access_denied_screen(email: str, reason: str) -> None:
    _render_centered_auth_shell(
        title="Access Denied",
        subtitle="Your account is not authorized to view this private workspace.",
        badge_text="Attempt Logged",
        badge_color="red",
    )

    _, center, _ = st.columns([1, 1.5, 1])
    with center:
        with st.card(label="Unauthorized Account", icon=":material/block:", border=True):
            st.error(f"Signed in as **{email or 'unknown account'}** — {reason}.")
            st.caption("This access attempt has been recorded in the workspace audit log.")
            st.button(
                "Sign out & switch account",
                on_click=st.logout,
                type="primary",
                icon=":material/logout:",
                width="stretch",
            )


def require_auth() -> dict[str, Any]:
    """
    Enforce OIDC login (Auth0 or any OIDC provider) and strict email allowlist before loading the app.
    Calls st.stop() if unauthenticated, unconfigured (fail-closed), or unauthorized.
    Returns an authenticated user dict when access is granted.
    """
    if is_dev_bypass_enabled():
        return {
            "email": "local-dev@localhost",
            "name": "Local Developer",
            "mode": "dev_bypass",
        }

    if not is_oidc_configured():
        _render_setup_required_screen()
        st.stop()

    allowed_emails = get_allowed_emails()
    if not allowed_emails:
        _render_setup_required_screen()
        st.stop()

    try:
        is_logged_in = bool(st.user.is_logged_in)
    except Exception:
        is_logged_in = False

    if not is_logged_in:
        _render_sign_in_screen()
        st.stop()

    email = str(st.user.get("email", "") or "").strip().lower()
    name = str(st.user.get("name", "") or "").strip()
    email_verified = st.user.get("email_verified", False)

    if not email:
        _record_access_event("DENIED", "missing-email", name, reason="OIDC token missing email claim")
        _render_access_denied_screen("unknown", "No email claim returned by identity provider")
        st.stop()

    if email_verified is not True:
        _record_access_event("DENIED", email, name, reason="Email address is not verified")
        _render_access_denied_screen(email, "Your email address must be verified before signing in")
        st.stop()

    if email not in allowed_emails:
        _record_access_event("DENIED", email, name, reason="Email not in ALLOWED_EMAILS")
        _render_access_denied_screen(email, "This account is not on the owner allowlist")
        st.stop()

    _record_access_event("ALLOWED", email, name, reason="Authorized owner")
    return {
        "email": email,
        "name": name or email,
        "mode": "oidc",
    }


def render_auth_sidebar_controls(user_info: dict[str, Any]) -> None:
    """Render signed-in identity, Access Log viewer, and Sign-Out button in the sidebar."""
    st.divider()
    st.caption("ACCESS & SECURITY")

    mode = user_info.get("mode", "oidc")
    email = user_info.get("email", "")

    if mode == "dev_bypass":
        st.badge("Local dev bypass", icon=":material/developer_mode:", color="orange")
    else:
        st.badge(f"Signed in · {email}", icon=":material/verified_user:", color="green")

    events = _get_audit_store().list_events()
    denied_count = sum(1 for e in events if e["status"] == "DENIED")
    log_label = f"Access Log ({len(events)})" + (f" · {denied_count} denied" if denied_count else "")

    with st.popover(log_label, icon=":material/history:", width="stretch"):
        st.markdown("**Recent Sign-In Activity (since server start)**")
        if events:
            audit_df = pd.DataFrame(events)[["timestamp", "status", "email", "name", "ip", "reason"]]
            st.dataframe(audit_df, hide_index=True, width="stretch")
        else:
            st.caption("No OIDC sign-in events recorded yet in this container session.")
        st.caption(
            "Tip: Set `AUDIT_WEBHOOK_URL` (Discord/Slack) or `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` "
            "in Streamlit Secrets for permanent real-time login alerts."
        )

    if mode == "oidc":
        st.button(
            "Sign out",
            on_click=st.logout,
            icon=":material/logout:",
            width="stretch",
        )
