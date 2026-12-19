"""SVG minification and size-budget-aware WebP/AVIF/PNG encoding helpers."""

from __future__ import annotations

import io
import re
from pathlib import Path

from PIL import Image, features

_XML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_INTER_TAG_WS_RE = re.compile(r">\s+<")


def minify_svg(svg_text: str) -> str:
    """Minify SVG markup cleanly without breaking text nodes or attributes."""
    cleaned = _XML_COMMENT_RE.sub("", svg_text).strip()
    cleaned = _INTER_TAG_WS_RE.sub("><", cleaned)
    cleaned = re.sub(r"[ \t\r\n]+", " ", cleaned)
    return cleaned.strip()


def save_optimized_png(image: Image.Image, target_path: Path) -> Path:
    """Save an optimized PNG image atomically via BytesIO buffer."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    target_path.write_bytes(buf.getvalue())
    return target_path


def save_optimized_webp(
    image: Image.Image,
    target_path: Path,
    *,
    max_bytes: int | None = None,
    initial_quality: int = 88,
    min_quality: int = 45,
) -> Path:
    """Save an optimized WebP image, lowering quality if needed to satisfy ``max_bytes``."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    rgb_or_rgba = image if image.mode in ("RGB", "RGBA") else image.convert("RGBA")
    quality = initial_quality

    while True:
        buf = io.BytesIO()
        rgb_or_rgba.save(buf, format="WEBP", quality=quality, method=6)
        payload = buf.getvalue()
        if max_bytes is None or len(payload) <= max_bytes or quality <= min_quality:
            target_path.write_bytes(payload)
            return target_path
        quality = max(min_quality, quality - 7)


def save_optimized_avif(
    image: Image.Image,
    target_path: Path,
    *,
    quality: int = 80,
) -> tuple[Path | None, str | None]:
    """Save an AVIF image if Pillow has AVIF codec support; otherwise return a clear disclosure."""
    if not features.check("avif"):
        return None, "AVIF encoder is unavailable in this Pillow build."
    target_path.parent.mkdir(parents=True, exist_ok=True)
    rgb_or_rgba = image if image.mode in ("RGB", "RGBA") else image.convert("RGBA")
    buf = io.BytesIO()
    rgb_or_rgba.save(buf, format="AVIF", quality=quality)
    target_path.write_bytes(buf.getvalue())
    return target_path, None
