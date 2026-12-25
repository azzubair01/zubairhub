from collections import OrderedDict, deque
import hashlib
import io
import logging
import os
import threading
import time
from typing import Any

from dotenv import load_dotenv
import google.genai
from google.genai import types
from PIL import Image
import streamlit as st

logger = logging.getLogger(__name__)

# Load environment variables from local .env when present
load_dotenv()

DEFAULT_MODEL = "gemini-2.5-flash"

AVAILABLE_MODELS: dict[str, str] = {
    "Gemini 2.5 Flash": "gemini-2.5-flash",
    "Gemini 2.5 Flash Lite": "gemini-2.5-flash-lite",
    "Gemini 2.0 Flash": "gemini-2.0-flash",
}

# Model Quotas (Free Tier / shared-key protective caps)
MODEL_QUOTAS: dict[str, dict[str, int]] = {
    "gemini-2.5-flash": {"RPM": 10, "RPD": 250},
    "gemini-2.5-flash-lite": {"RPM": 15, "RPD": 1000},
    "gemini-2.0-flash": {"RPM": 15, "RPD": 1500},
}

# Safety & resource limits
MAX_PROMPT_CHARS = 12_000
MAX_IMAGES_PER_REQUEST = 15
SESSION_MAX_REQUESTS = 30
MEMORY_CACHE_MAX_ITEMS = 32
MEMORY_CACHE_TTL_SECONDS = 900  # 15 minutes


class _GlobalRateLimiter:
    """Process-wide, thread-safe RPM/RPD limiter for the shared server API key."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._minute_hits: dict[str, deque[float]] = {}
        self._daily_counts: dict[str, int] = {}
        self._day_bucket: int = int(time.time() // 86400)

    def _maybe_reset_day(self, now: float) -> None:
        current_day = int(now // 86400)
        if current_day != self._day_bucket:
            self._day_bucket = current_day
            self._daily_counts.clear()

    def check_and_consume(self, model_name: str) -> tuple[bool, str]:
        limits = MODEL_QUOTAS.get(model_name, {"RPM": 10, "RPD": 250})
        now = time.time()
        with self._lock:
            self._maybe_reset_day(now)
            hits = self._minute_hits.setdefault(model_name, deque())
            while hits and now - hits[0] > 60.0:
                hits.popleft()

            used_today = self._daily_counts.get(model_name, 0)
            if used_today >= limits["RPD"]:
                return (
                    False,
                    "Daily shared API limit reached for this model. "
                    "Switch models or add your own Gemini API key in the sidebar.",
                )
            if len(hits) >= limits["RPM"]:
                return (
                    False,
                    "Rate limit reached (requests/minute). "
                    "Please wait a few seconds before trying again.",
                )

            hits.append(now)
            self._daily_counts[model_name] = used_today + 1
            return True, ""

    def get_remaining(self, model_name: str) -> tuple[int, int]:
        limits = MODEL_QUOTAS.get(model_name, {"RPM": 10, "RPD": 250})
        now = time.time()
        with self._lock:
            self._maybe_reset_day(now)
            used = self._daily_counts.get(model_name, 0)
            return max(0, limits["RPD"] - used), limits["RPD"]


class _BoundedTTLCache:
    """Bounded in-memory cache with TTL so sensitive data never persists to disk."""

    def __init__(self, max_items: int = MEMORY_CACHE_MAX_ITEMS, ttl_seconds: int = MEMORY_CACHE_TTL_SECONDS):
        self._lock = threading.Lock()
        self._max_items = max_items
        self._ttl = ttl_seconds
        self._store: OrderedDict[str, tuple[float, str]] = OrderedDict()

    def get(self, key: str) -> str | None:
        now = time.time()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, val = entry
            if now > expires_at:
                self._store.pop(key, None)
                return None
            self._store.move_to_end(key)
            return val

    def set(self, key: str, value: str) -> None:
        expires_at = time.time() + self._ttl
        with self._lock:
            self._store[key] = (expires_at, value)
            self._store.move_to_end(key)
            while len(self._store) > self._max_items:
                self._store.popitem(last=False)


@st.cache_resource
def _get_rate_limiter() -> _GlobalRateLimiter:
    return _GlobalRateLimiter()


@st.cache_resource
def _get_memory_cache() -> _BoundedTTLCache:
    return _BoundedTTLCache()


def _get_session_user_key() -> str:
    """Return optional visitor-supplied Gemini API key (session-only, never shared)."""
    try:
        return str(st.session_state.get("user_gemini_api_key", "")).strip()
    except Exception:
        return ""


def using_custom_api_key() -> bool:
    """Return True if the current visitor supplied their own Gemini API key."""
    return bool(_get_session_user_key())


def get_api_key() -> str:
    """Resolve GEMINI_API_KEY from visitor session key, environment, or Streamlit Cloud secrets."""
    user_key = _get_session_user_key()
    if user_key:
        return user_key

    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        return key
    try:
        secret_key = st.secrets.get("GEMINI_API_KEY", "")
        if secret_key:
            return str(secret_key).strip()
    except Exception:
        pass
    return ""


def is_api_key_configured() -> bool:
    """Return True if a Gemini API key is available."""
    return bool(get_api_key())


def _build_client(api_key: str) -> google.genai.Client | None:
    """Create a Gemini client for the resolved API key without cross-session key leakage."""
    if not api_key:
        return None
    try:
        return google.genai.Client(api_key=api_key)
    except Exception:
        logger.exception("Failed to initialize google.genai.Client")
        return None


def initialise_quotas() -> None:
    """Initialize quota tracking in session state if not present."""
    if "quota_usage" not in st.session_state:
        st.session_state.quota_usage = {
            model: {
                "RPM_left": info["RPM"],
                "RPD_left": info["RPD"],
                "RPD_total": info["RPD"],
                "last_reset": st.session_state.get("start_time", 0),
            }
            for model, info in MODEL_QUOTAS.items()
        }
    else:
        for model, info in MODEL_QUOTAS.items():
            if model not in st.session_state.quota_usage:
                st.session_state.quota_usage[model] = {
                    "RPM_left": info["RPM"],
                    "RPD_left": info["RPD"],
                    "RPD_total": info["RPD"],
                    "last_reset": st.session_state.get("start_time", 0),
                }
    if "session_ai_requests" not in st.session_state:
        st.session_state.session_ai_requests = 0


def get_effective_quota(model_name: str) -> tuple[int, int]:
    """Return (remaining_rpd, total_rpd) reflecting process-wide usage for the shared key."""
    if using_custom_api_key():
        total = MODEL_QUOTAS.get(model_name, {"RPD": 250})["RPD"]
        return total, total
    return _get_rate_limiter().get_remaining(model_name)


def update_quota(model_name: str) -> None:
    """Update session quota display to stay synchronized with effective quota."""
    initialise_quotas()
    st.session_state.session_ai_requests = int(st.session_state.get("session_ai_requests", 0)) + 1
    remaining, total = get_effective_quota(model_name)
    if model_name in st.session_state.quota_usage:
        st.session_state.quota_usage[model_name]["RPD_left"] = remaining
        st.session_state.quota_usage[model_name]["RPD_total"] = total


def _make_cache_key(
    prompt_text: str,
    images_data: list[bytes] | None,
    model_name: str,
) -> str:
    hasher = hashlib.sha256()
    hasher.update(f"{model_name}\x00{prompt_text}".encode("utf-8"))
    if images_data:
        for img_data in images_data:
            hasher.update(img_data)
    return hasher.hexdigest()


def encode_image(image: Image.Image) -> bytes:
    """Convert a PIL image to bounded PNG bytes."""
    img = image.convert("RGB")
    if max(img.width, img.height) > 1800:
        img = img.copy()
        img.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    with io.BytesIO() as buffer:
        img.save(buffer, format="PNG")
        return buffer.getvalue()


def generate_response(
    prompt_text: str,
    images: list[Image.Image] | Image.Image | None = None,
    model_name: str | None = None,
    use_cache: bool = True,
) -> str:
    """
    Generate AI response using Gemini with rate limiting, input bounds,
    memory-only non-sensitive caching, and sanitized error handling.
    """
    initialise_quotas()

    if not model_name or model_name not in MODEL_QUOTAS:
        model_name = DEFAULT_MODEL

    if not prompt_text or not prompt_text.strip():
        return "Error: Prompt cannot be empty."
    if len(prompt_text) > MAX_PROMPT_CHARS:
        return f"Error: Prompt exceeds the maximum length of {MAX_PROMPT_CHARS:,} characters."

    if images is None:
        images_list: list[Image.Image] = []
    elif isinstance(images, list):
        images_list = images
    else:
        images_list = [images]

    if len(images_list) > MAX_IMAGES_PER_REQUEST:
        return f"Error: Too many images attached (maximum {MAX_IMAGES_PER_REQUEST} per request)."

    images_data = [encode_image(img) for img in images_list] if images_list else None

    cache_key = _make_cache_key(prompt_text, images_data, model_name)
    if use_cache:
        cached = _get_memory_cache().get(cache_key)
        if cached is not None:
            return cached

    api_key = get_api_key()
    if not api_key:
        return (
            "Error: `GEMINI_API_KEY` is not configured. "
            "Add it to Streamlit Cloud **App Settings → Secrets**, `.env`, or enter your own key in the sidebar."
        )

    # Enforce per-session and server-wide quotas when using the shared owner API key
    if not using_custom_api_key():
        if int(st.session_state.get("session_ai_requests", 0)) >= SESSION_MAX_REQUESTS:
            return (
                f"Error: Session limit reached ({SESSION_MAX_REQUESTS} requests per session). "
                "Add your own Gemini API key in the sidebar for unlimited testing."
            )
        allowed, limit_msg = _get_rate_limiter().check_and_consume(model_name)
        if not allowed:
            return f"Error: {limit_msg}"

    client = _build_client(api_key)
    if client is None:
        return "Error: Could not initialize the Gemini API client. Please verify your API key."

    try:
        parts: list[Any] = [types.Part.from_text(text=prompt_text)]
        if images_data:
            for img_data in images_data:
                parts.append(types.Part.from_bytes(data=img_data, mime_type="image/png"))

        response = client.models.generate_content(
            model=model_name,
            contents=[types.Content(role="user", parts=parts)],
        )

        response_text = response.text or ""
        update_quota(model_name)

        if use_cache and response_text:
            _get_memory_cache().set(cache_key, response_text)

        return response_text

    except Exception as exc:
        logger.exception("Gemini generate_content failed for model=%s", model_name)
        err_lower = str(exc).lower()
        if "api key" in err_lower or "unauthorized" in err_lower or "401" in err_lower or "403" in err_lower:
            return "Error: Gemini API authentication failed. Please check that your API key is valid."
        if "quota" in err_lower or "rate" in err_lower or "429" in err_lower or "resource_exhausted" in err_lower:
            return "Error: Gemini API rate or quota limit exceeded. Please try again later or switch models."
        return "Error: Failed to generate an AI response. Please try again shortly."