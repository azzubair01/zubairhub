import re
from typing import Any

import pandas as pd
from PIL import Image

# Guard against Pillow decompression bombs on memory-constrained containers
Image.MAX_IMAGE_PIXELS = 40_000_000

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")
_NUMERIC_RE = re.compile(r"^[+-]?\d+(\.\d+)?$")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def validate_hex_color(value: Any, fallback: str = "#0F766E") -> str:
    """Return value if it is a strict #RRGGBB hex color, otherwise fallback."""
    if isinstance(value, str) and _HEX_COLOR_RE.match(value.strip()):
        return value.strip()
    return fallback


def sanitize_filename(name: str, default: str = "export", max_length: int = 80) -> str:
    """Strip path separators and unsafe characters to produce a safe download filename stem."""
    cleaned = str(name or "").replace("/", "_").replace("\\", "_").replace("\x00", "")
    cleaned = _SAFE_FILENAME_RE.sub("_", cleaned).strip(" ._")
    if not cleaned:
        return default
    return cleaned[:max_length]


def _sanitize_cell(value: Any) -> Any:
    """Neutralize CSV/Excel formula injection while preserving plain numeric strings."""
    if not isinstance(value, str) or not value:
        return value
    stripped = value.lstrip()
    if stripped and stripped[0] in _FORMULA_PREFIXES:
        if stripped[0] in ("+", "-") and _NUMERIC_RE.match(stripped):
            return value
        return "'" + value
    return value


def sanitize_spreadsheet_df(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with string/object cells neutralized against spreadsheet formula injection."""
    safe_df = df.copy()
    for col in safe_df.columns:
        if pd.api.types.is_object_dtype(safe_df[col]) or pd.api.types.is_string_dtype(safe_df[col]):
            safe_df[col] = safe_df[col].map(_sanitize_cell)
    return safe_df


def safe_load_image(source: Any, max_dim: int = 2048) -> Image.Image:
    """
    Safely open an image, detach it from its underlying file stream, and
    downscale oversized images to protect container memory.
    """
    with Image.open(source) as raw:
        img = raw.convert("RGB")
    if max_dim > 0 and max(img.width, img.height) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    return img
