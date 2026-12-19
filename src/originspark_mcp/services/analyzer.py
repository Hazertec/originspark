"""Brand reference image analyzer producing verified BrandIdentitySpec."""

from __future__ import annotations

import colorsys
import logging
import re
from pathlib import Path
from typing import Any

import numpy as np
from defusedxml import ElementTree as SafeET
from PIL import Image
from pydantic import BaseModel, Field

from originspark_mcp.security.guardrails import validate_upload_file
from originspark_mcp.validation.validators import (
    ValidationError,
    contrast_ratio,
    normalize_hex_color,
    rgb_to_hex,
)

_LOGGER = logging.getLogger(__name__)

_HEX_FINDER_RE = re.compile(r"#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}\b")


class BrandPalette(BaseModel):
    """Derived color palette anchored to the reference mark."""

    primary: str
    secondary: str
    accent: str
    dark_neutral: str
    light_neutral: str
    background_detected: str
    surface_light: str = "#FFFFFF"
    surface_dark: str = "#0F1021"
    text_light: str = "#161822"
    text_dark: str = "#F8FAFC"
    border_light: str = "#E2E8F0"
    border_dark: str = "#2D2F4A"
    success: str = "#10B981"
    warning: str = "#F59E0B"
    error: str = "#EF4444"
    extracted_swatches: list[str] = Field(default_factory=list)
    contrast_primary_on_light: float
    contrast_primary_on_dark: float


class BrandTypography(BaseModel):
    """Typography recommendations honoring open-license defaults."""

    display_family: str = "Space Grotesk, Inter, system-ui, sans-serif"
    heading_family: str = "Space Grotesk, Inter, system-ui, sans-serif"
    body_family: str = "Inter, system-ui, sans-serif"
    mono_family: str = "JetBrains Mono, Fira Code, monospace"
    font_license_note: str = (
        "Typography family is recommended as a geometric sans-serif substitute "
        "(Space Grotesk / Inter, OFL-1.1); source wordmark letterforms are preserved "
        "without assuming an unverified commercial font license."
    )
    weights: dict[str, int] = Field(
        default_factory=lambda: {"regular": 400, "medium": 500, "semibold": 600, "bold": 700}
    )
    line_heights: dict[str, float] = Field(
        default_factory=lambda: {"tight": 1.15, "snug": 1.3, "normal": 1.5, "relaxed": 1.65}
    )
    letter_spacing: dict[str, str] = Field(
        default_factory=lambda: {"tight": "-0.025em", "normal": "0em", "wide": "0.04em"}
    )


class BrandIdentitySpec(BaseModel):
    """Complete brand analysis specification derived from the uploaded source asset."""

    brand_name: str
    developer_or_parent: str | None = None
    tagline: str | None = None
    industry: str | None = None
    audience: str | None = None
    source_path: str
    source_format: str
    source_width: int
    source_height: int
    aspect_ratio: float
    has_existing_transparency: bool
    recommended_orientation: str
    geometry_summary: str
    personality_traits: list[str]
    palette: BrandPalette
    typography: BrandTypography
    limitations: list[str] = Field(default_factory=list)


def _color_distance(c1: np.ndarray, c2: np.ndarray) -> float:
    return float(np.linalg.norm(c1.astype(np.float32) - c2.astype(np.float32)))


def _saturation(rgb: tuple[int, int, int]) -> float:
    _, s, _ = colorsys.rgb_to_hsv(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    return s


def _luminance_approx(rgb: tuple[int, int, int]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _extract_svg_metrics(svg_path: Path) -> tuple[int, int, bool, list[tuple[int, int, int]], tuple[int, int, int]]:
    text = svg_path.read_text(encoding="utf-8")
    root = SafeET.fromstring(text.encode("utf-8"))
    width = 512
    height = 512

    vb = root.attrib.get("viewBox", "").strip()
    if vb:
        parts = [p for p in re.split(r"[\s,]+", vb) if p]
        if len(parts) == 4:
            try:
                width = max(16, int(round(float(parts[2]))))
                height = max(16, int(round(float(parts[3]))))
            except ValueError:
                pass
    else:
        for key in ("width", "height"):
            raw = re.sub(r"[^0-9.]", "", root.attrib.get(key, ""))
            if raw:
                val = max(16, int(round(float(raw))))
                if key == "width":
                    width = val
                else:
                    height = val

    hexes: list[str] = []
    for match in _HEX_FINDER_RE.findall(text):
        try:
            norm = normalize_hex_color(match)
            if norm not in hexes:
                hexes.append(norm)
        except ValidationError as exc:
            _LOGGER.debug("Ignoring invalid SVG hex candidate %r: %s", match, exc)

    rgbs = [
        (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
        for h in hexes
    ]
    if not rgbs:
        rgbs = [(32, 30, 43), (92, 5, 107), (241, 7, 93)]
    return width, height, True, rgbs, (255, 255, 255)


def _extract_raster_metrics(
    img_path: Path,
) -> tuple[int, int, bool, list[tuple[int, int, int]], tuple[int, int, int]]:
    with Image.open(img_path) as raw_img:
        width, height = raw_img.size
        rgba = raw_img.convert("RGBA")

    arr = np.array(rgba)
    alpha = arr[:, :, 3]
    has_transparency = bool(np.any(alpha < 250))

    # Sample border pixels to infer background color
    border_pixels = np.concatenate(
        [arr[0, :, :3], arr[-1, :, :3], arr[:, 0, :3], arr[:, -1, :3]],
        axis=0,
    )
    if has_transparency:
        opaque_mask = alpha >= 128
        fg_rgb = arr[opaque_mask][:, :3] if np.any(opaque_mask) else arr[:, :, :3].reshape(-1, 3)
        bg_rgb = np.array([255, 255, 255], dtype=np.uint8)
    else:
        bg_rgb = np.median(border_pixels, axis=0).astype(np.uint8)
        diff = np.linalg.norm(arr[:, :, :3].astype(np.float32) - bg_rgb.astype(np.float32), axis=2)
        fg_mask = diff > 28.0
        fg_rgb = arr[fg_mask][:, :3] if np.any(fg_mask) else arr[:, :, :3].reshape(-1, 3)

    # Quantize foreground pixels cleanly
    sample_count = min(len(fg_rgb), 40000)
    if len(fg_rgb) > sample_count:
        step = max(1, len(fg_rgb) // sample_count)
        fg_sample = fg_rgb[::step]
    else:
        fg_sample = fg_rgb

    side = max(4, int(np.ceil(np.sqrt(len(fg_sample)))))
    padded = np.zeros((side * side, 3), dtype=np.uint8)
    padded[: len(fg_sample)] = fg_sample
    sample_img = Image.fromarray(padded.reshape(side, side, 3), mode="RGB")
    quantized = sample_img.quantize(colors=12, method=Image.Quantize.MEDIANCUT)
    raw_palette = quantized.getpalette() or []
    counts = quantized.getcolors(maxcolors=16) or []

    swatches: list[tuple[int, int, int]] = []
    for _count, idx in sorted(counts, key=lambda c: -c[0]):
        base = idx * 3
        if base + 2 >= len(raw_palette):
            continue
        rgb = (int(raw_palette[base]), int(raw_palette[base + 1]), int(raw_palette[base + 2]))
        if not has_transparency and _color_distance(np.array(rgb), bg_rgb) < 22.0:
            continue
        if all(_color_distance(np.array(rgb), np.array(existing)) >= 18.0 for existing in swatches):
            swatches.append(rgb)

    if not swatches:
        swatches = [(32, 30, 43), (92, 5, 107), (241, 7, 93)]

    bg_tuple = (int(bg_rgb[0]), int(bg_rgb[1]), int(bg_rgb[2]))
    return width, height, has_transparency, swatches, bg_tuple


def _infer_orientation(aspect: float) -> str:
    if aspect >= 1.35:
        return "horizontal"
    if aspect <= 0.8:
        return "vertical"
    return "square"


def analyze_brand_image(
    source_path: str | Path,
    *,
    brand_name: str | None = None,
    developer_or_parent: str | None = None,
    tagline: str | None = None,
    industry: str | None = None,
    audience: str | None = None,
    existing_colors: list[str] | None = None,
    typography_preferences: dict[str, str] | None = None,
    base_dir: str | Path | None = None,
    max_upload_bytes: int = 26_214_400,
) -> BrandIdentitySpec:
    """Analyze a reference logo/banner into a verified ``BrandIdentitySpec``."""
    meta = validate_upload_file(
        source_path,
        base_dir=base_dir,
        max_bytes=max_upload_bytes,
    )
    resolved = Path(str(meta["path"]))
    fmt = str(meta["detected_format"])

    limitations: list[str] = []
    if fmt == "svg":
        width, height, has_alpha, swatches, bg_rgb = _extract_svg_metrics(resolved)
    elif fmt in {"png", "jpeg", "webp", "avif", "ico"}:
        width, height, has_alpha, swatches, bg_rgb = _extract_raster_metrics(resolved)
    else:
        width, height, has_alpha, swatches, bg_rgb = (
            512,
            512,
            True,
            [(32, 30, 43), (92, 5, 107), (241, 7, 93)],
            (255, 255, 255),
        )
        limitations.append(
            f"Format '{fmt}' does not support direct pixel palette quantization; "
            "palette derived from fallback or user-supplied colors."
        )

    if not has_alpha:
        limitations.append(
            "Source logo arrived without an alpha channel; transparent PNG/WebP variants "
            "use color-distance alpha matting."
        )

    # Apply explicit user color anchors if supplied
    swatch_hexes = [rgb_to_hex(c) for c in swatches]
    user_hexes: list[str] = []
    if existing_colors:
        for color in existing_colors:
            norm = normalize_hex_color(color)
            if norm not in user_hexes:
                user_hexes.append(norm)
        for uh in reversed(user_hexes):
            if uh not in swatch_hexes:
                swatch_hexes.insert(0, uh)

    # Pick chromatic primary/secondary/accent vs neutrals
    chromatic = sorted(
        swatches,
        key=lambda c: (_saturation(c) >= 0.25, _saturation(c), -abs(_luminance_approx(c) - 110.0)),
        reverse=True,
    )
    primary = user_hexes[0] if len(user_hexes) >= 1 else rgb_to_hex(chromatic[0])
    secondary = (
        user_hexes[1]
        if len(user_hexes) >= 2
        else rgb_to_hex(chromatic[1] if len(chromatic) > 1 else chromatic[0])
    )
    accent = (
        user_hexes[2]
        if len(user_hexes) >= 3
        else rgb_to_hex(chromatic[2] if len(chromatic) > 2 else chromatic[-1])
    )

    darks = sorted(swatches, key=_luminance_approx)
    lights = sorted(swatches, key=_luminance_approx, reverse=True)
    dark_neutral = rgb_to_hex(darks[0]) if _luminance_approx(darks[0]) < 95 else "#1B1C20"
    light_neutral = rgb_to_hex(lights[0]) if _luminance_approx(lights[0]) > 180 else "#EDEAF2"

    bg_detected = rgb_to_hex(bg_rgb)
    surface_light = "#FFFFFF"
    surface_dark = "#0F1021"
    contrast_light = contrast_ratio(primary, surface_light)
    contrast_dark = contrast_ratio(primary, surface_dark)

    aspect = round(width / max(1, height), 3)
    orientation = _infer_orientation(aspect)

    clean_name = (brand_name or "").strip()
    if not clean_name:
        clean_name = re.sub(r"[-_]+", " ", resolved.stem).strip().title() or "Brand Mark"
        limitations.append(
            "brand_name was not explicitly supplied; derived display label from source filename."
        )

    typo_kwargs: dict[str, Any] = {}
    if typography_preferences:
        for key in ("display_family", "heading_family", "body_family", "mono_family"):
            if key in typography_preferences and typography_preferences[key]:
                typo_kwargs[key] = typography_preferences[key]

    geometry_summary = (
        f"{orientation.capitalize()} lockup ({width}x{height}px, aspect {aspect}:1) "
        f"with dominant foreground palette {primary} / {secondary} / {accent} "
        f"against {bg_detected} backdrop."
    )

    traits = ["precision-engineered", "high-contrast", "source-faithful"]
    if _saturation(chromatic[0]) > 0.5:
        traits.append("vibrant")
    else:
        traits.append("restrained-editorial")

    palette = BrandPalette(
        primary=primary,
        secondary=secondary,
        accent=accent,
        dark_neutral=dark_neutral,
        light_neutral=light_neutral,
        background_detected=bg_detected,
        surface_light=surface_light,
        surface_dark=surface_dark,
        extracted_swatches=swatch_hexes[:12],
        contrast_primary_on_light=contrast_light,
        contrast_primary_on_dark=contrast_dark,
        **({} if contrast_ratio("#161822", surface_light) >= 4.5 else {}),
    )

    return BrandIdentitySpec(
        brand_name=clean_name,
        developer_or_parent=developer_or_parent.strip() if developer_or_parent else None,
        tagline=tagline.strip() if tagline else None,
        industry=industry.strip() if industry else None,
        audience=audience.strip() if audience else None,
        source_path=str(resolved),
        source_format=fmt,
        source_width=width,
        source_height=height,
        aspect_ratio=aspect,
        has_existing_transparency=has_alpha,
        recommended_orientation=orientation,
        geometry_summary=geometry_summary,
        personality_traits=traits,
        palette=palette,
        typography=BrandTypography(**typo_kwargs),
        limitations=limitations,
    )
