
"""Strict color, WCAG 2.2 AA contrast, image, Lottie, and budget validators."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image

_HEX_RE = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


class ValidationError(ValueError):
    """Raised when color, image, JSON, Lottie, or budget validation fails."""


def normalize_hex_color(value: str) -> str:
    """Validate and normalize a 3- or 6-digit hex color to ``#RRGGBB``."""
    if not isinstance(value, str):
        raise ValidationError(f"Color must be a string, got {type(value).__name__}.")
    raw = value.strip()
    if not _HEX_RE.match(raw):
        raise ValidationError(f"Invalid hex color '{value}'. Expected 3 or 6 hex digits.")
    digits = raw.lstrip("#").upper()
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return f"#{digits}"


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    """Convert a strict 3- or 6-digit hex color into an ``(R, G, B)`` integer tuple."""
    normalized = normalize_hex_color(value)
    return (
        int(normalized[1:3], 16),
        int(normalized[3:5], 16),
        int(normalized[5:7], 16),
    )


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    """Convert an ``(R, G, B)`` tuple into ``#RRGGBB``."""
    r, g, b = (max(0, min(255, int(c))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def _linearize_channel(c_8bit: int) -> float:
    srgb = c_8bit / 255.0
    if srgb <= 0.04045:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[int, int, int] | str) -> float:
    """Compute WCAG 2.2 relative luminance for an RGB tuple or hex string."""
    r, g, b = hex_to_rgb(rgb) if isinstance(rgb, str) else rgb
    return (
        0.2126 * _linearize_channel(r)
        + 0.7152 * _linearize_channel(g)
        + 0.0722 * _linearize_channel(b)
    )


def contrast_ratio(fg: str | tuple[int, int, int], bg: str | tuple[int, int, int]) -> float:
    """Compute WCAG 2.2 contrast ratio between foreground and background colors."""
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def meets_wcag_aa(
    fg: str | tuple[int, int, int],
    bg: str | tuple[int, int, int],
    *,
    large_text: bool = False,
) -> bool:
    """Check whether foreground/background pair meets WCAG 2.2 AA threshold."""
    threshold = 3.0 if large_text else 4.5
    return contrast_ratio(fg, bg) >= threshold


def verify_raster_image(path: str | Path) -> dict[str, Any]:
    """Open and verify raster image integrity and dimensions via Pillow."""
    p = Path(path)
    if not p.is_file():
        raise ValidationError(f"Raster image does not exist: {p}")
    with Image.open(p) as img:
        img.verify()
    with Image.open(p) as img:
        return {
            "path": str(p),
            "format": (img.format or "").lower(),
            "width": img.width,
            "height": img.height,
            "mode": img.mode,
            "size_bytes": p.stat().st_size,
        }


def verify_json_file(path: str | Path) -> Any:
    """Verify a file parses cleanly as UTF-8 JSON."""
    p = Path(path)
    if not p.is_file():
        raise ValidationError(f"JSON file does not exist: {p}")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in {p}: {exc}") from exc


def verify_lottie_data(data: Any) -> dict[str, Any]:
    """Verify core Lottie JSON structure."""
    if not isinstance(data, dict):
        raise ValidationError("Lottie payload must be a JSON object.")
    required = ("v", "fr", "ip", "op", "w", "h", "layers")
    missing = [k for k in required if k not in data]
    if missing:
        raise ValidationError(f"Lottie JSON missing required keys: {missing}")
    if not isinstance(data["layers"], list) or len(data["layers"]) == 0:
        raise ValidationError("Lottie JSON must contain at least one layer.")
    if float(data["w"]) <= 0 or float(data["h"]) <= 0 or float(data["fr"]) <= 0:
        raise ValidationError("Lottie dimensions and frame rate must be positive.")
    return {
        "version": str(data["v"]),
        "width": int(data["w"]),
        "height": int(data["h"]),
        "fps": float(data["fr"]),
        "layers": len(data["layers"]),
    }


def verify_dotlottie(path: str | Path) -> dict[str, Any]:
    """Verify a ``.lottie`` archive contains a valid manifest and Lottie animation JSON."""
    p = Path(path)
    if not p.is_file():
        raise ValidationError(f"dotLottie file does not exist: {p}")
    if not zipfile.is_zipfile(p):
        raise ValidationError(f"Not a valid ZIP/dotLottie archive: {p}")
    with zipfile.ZipFile(p, "r") as zf:
        names = set(zf.namelist())
        if "manifest.json" not in names:
            raise ValidationError(f"dotLottie archive missing manifest.json: {p}")
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        anim_entries = [n for n in names if n.startswith("animations/") and n.endswith(".json")]
        if not anim_entries:
            raise ValidationError(f"dotLottie archive missing animations/*.json: {p}")
        first_anim = json.loads(zf.read(anim_entries[0]).decode("utf-8"))
        lottie_meta = verify_lottie_data(first_anim)
    return {
        "manifest": manifest,
        "animations": anim_entries,
        "lottie": lottie_meta,
        "size_bytes": p.stat().st_size,
    }


def check_byte_budget(path: str | Path, max_bytes: int) -> tuple[bool, int]:
    """Check whether file size is within the configured byte budget."""
    p = Path(path)
    if not p.is_file():
        raise ValidationError(f"Cannot check byte budget for missing file: {p}")
    size = p.stat().st_size
    return size <= max_bytes, size


_GENERIC_AI_CLICHE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bunlock your potential\b", re.IGNORECASE),
    re.compile(r"\brevolutionize your experience\b", re.IGNORECASE),
    re.compile(r"\bin today's fast-paced digital world\b", re.IGNORECASE),
    re.compile(r"\bseamlessly transform\b", re.IGNORECASE),
    re.compile(r"\bembark on a journey\b", re.IGNORECASE),
    re.compile(r"\bcutting-edge solutions\b", re.IGNORECASE),
    re.compile(r"\bgame-changing innovation\b", re.IGNORECASE),
    re.compile(r"\belevate your experience\b", re.IGNORECASE),
)


def contains_generic_ai_cliches(text: str) -> list[str]:
    """Return any generic AI marketing clichés detected in supplied copy."""
    if not text:
        return []
    return [
        f"Avoid generic AI phrasing: '{m.group(0)}'"
        for pat in _GENERIC_AI_CLICHE_PATTERNS
        if (m := pat.search(text))
    ]
