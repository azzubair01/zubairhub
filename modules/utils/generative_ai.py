import hashlib
import io
import json
import os
from typing import Any

import google.genai
from google.genai import types
from dotenv import load_dotenv
from PIL import Image
import streamlit as st

# Load environment variables from local .env when present
load_dotenv()

CACHE_DIR = "modules/cache"
os.makedirs(CACHE_DIR, exist_ok=True)

DEFAULT_MODEL = "gemini-2.5-flash"

AVAILABLE_MODELS: dict[str, str] = {
    "Gemini 2.5 Flash": "gemini-2.5-flash",
    "Gemini 2.5 Flash Lite": "gemini-2.5-flash-lite",
    "Gemini 2.0 Flash": "gemini-2.0-flash",
}

# Model Quotas (Free Tier estimates)
MODEL_QUOTAS: dict[str, dict[str, int]] = {
    "gemini-2.5-flash": {"RPM": 10, "RPD": 250},
    "gemini-2.5-flash-lite": {"RPM": 15, "RPD": 1000},
    "gemini-2.0-flash": {"RPM": 15, "RPD": 1500},
}

_client: google.genai.Client | None = None
_client_key: str = ""


def get_api_key() -> str:
    """Resolve GEMINI_API_KEY from environment variables or Streamlit Cloud secrets."""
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


def _get_client() -> google.genai.Client | None:
    """Lazily initialize and cache the Gemini API client."""
    global _client, _client_key
    key = get_api_key()
    if not key:
        return None
    if _client is None or _client_key != key:
        try:
            _client = google.genai.Client(api_key=key)
            _client_key = key
        except Exception:
            _client = None
            _client_key = ""
    return _client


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


def update_quota(model_name: str) -> None:
    """Decrement local session quota estimate for the selected model."""
    initialise_quotas()
    if model_name in st.session_state.quota_usage:
        if st.session_state.quota_usage[model_name]["RPD_left"] > 0:
            st.session_state.quota_usage[model_name]["RPD_left"] -= 1
        if st.session_state.quota_usage[model_name]["RPM_left"] > 0:
            st.session_state.quota_usage[model_name]["RPM_left"] -= 1


def get_cache_filename(
    prompt_text: str,
    images_data: list[bytes] | None = None,
    model_name: str = DEFAULT_MODEL,
) -> str:
    """Generate a unique filename for caching based on prompt, images, and model."""
    hasher = hashlib.sha256()
    hasher.update(f"{prompt_text}_{model_name}".encode("utf-8"))
    if images_data:
        for img_data in images_data:
            hasher.update(img_data)
    return os.path.join(CACHE_DIR, f"{hasher.hexdigest()[:32]}.json")


def load_cache(
    prompt_text: str,
    images_data: list[bytes] | None = None,
    model_name: str = DEFAULT_MODEL,
) -> dict[str, Any] | None:
    """Load cached response if available."""
    cache_file = get_cache_filename(prompt_text, images_data, model_name)
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return None
    return None


def save_cache(
    prompt_text: str,
    response_text: str,
    images_data: list[bytes] | None = None,
    model_name: str = DEFAULT_MODEL,
) -> None:
    """Save response in disk cache."""
    cache_file = get_cache_filename(prompt_text, images_data, model_name)
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump({"response": response_text}, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


def encode_image(image: Image.Image) -> bytes:
    """Convert a PIL image to PNG bytes."""
    with io.BytesIO() as buffer:
        image.save(buffer, format="PNG")
        return buffer.getvalue()


def generate_response(
    prompt_text: str,
    images: list[Image.Image] | Image.Image | None = None,
    model_name: str | None = None,
    use_cache: bool = True,
) -> str:
    """Generate AI response using Gemini with optional image inputs and model selection."""
    initialise_quotas()

    if not model_name:
        model_name = DEFAULT_MODEL

    if images is None:
        images_list: list[Image.Image] = []
    elif isinstance(images, list):
        images_list = images
    else:
        images_list = [images]

    images_data = [encode_image(img) for img in images_list] if images_list else None

    cache_key_prompt = prompt_text
    if images_list:
        cache_key_prompt += f"\n\n(Note: {len(images_list)} image(s) attached.)"

    if use_cache:
        cached_response = load_cache(cache_key_prompt, images_data, model_name)
        if cached_response and "response" in cached_response:
            return cached_response["response"]

    client = _get_client()
    if client is None:
        return (
            "Error: `GEMINI_API_KEY` is not configured. "
            "Add it to your `.env` file locally or to Streamlit Cloud **App Settings → Secrets**."
        )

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
            save_cache(cache_key_prompt, response_text, images_data, model_name)

        return response_text

    except Exception as e:
        return f"Error: {str(e)}"