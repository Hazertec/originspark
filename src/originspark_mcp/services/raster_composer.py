"""Pillow + NumPy + ReportLab raster, banner, contact sheet, and PDF generators."""

from __future__ import annotations

import logging
import math
import os
import sys
from collections.abc import Iterable
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas

from originspark_mcp.optimization.optimizer import (
    save_optimized_avif,
    save_optimized_png,
    save_optimized_webp,
)
from originspark_mcp.services.analyzer import BrandIdentitySpec
from originspark_mcp.storage.workspace import write_bytes_atomic
from originspark_mcp.validation.validators import hex_to_rgb

_LOGGER = logging.getLogger(__name__)


def load_truetype_font(size: int, *, bold: bool = True) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Resolve a crisp cross-platform TrueType font across Windows, macOS, and Linux."""
    candidates: list[str] = []
    if sys.platform.startswith("win"):
        win_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        names = (
            ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf", "segoeui.ttf", "arial.ttf"]
            if bold
            else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
        )
        candidates.extend(str(win_fonts / n) for n in names)
    elif sys.platform == "darwin":
        candidates.extend(
            [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "/Library/Fonts/Arial.ttf",
            ]
        )
    else:
        candidates.extend(
            [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            ]
        )

    for font_path in candidates:
        if Path(font_path).is_file():
            try:
                return ImageFont.truetype(font_path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def extract_transparent_cutout(
    source_path: Path,
    *,
    bg_hex: str,
    tolerance: float = 38.0,
) -> Image.Image:
    """Produce a transparent RGBA cutout preserving the uploaded logo mark."""
    if source_path.suffix.lower() == ".svg":
        return render_brand_symbol_bitmap(
            hex_to_rgb(bg_hex),
            (92, 5, 107),
            (241, 7, 93),
            size=512,
        )

    with Image.open(source_path) as raw:
        rgba = raw.convert("RGBA")

    arr = np.array(rgba, dtype=np.float32)
    alpha = arr[:, :, 3]
    if np.any(alpha < 250):
        return rgba

    # Sample border median color for safe alpha matting
    border = np.concatenate([arr[0, :, :3], arr[-1, :, :3], arr[:, 0, :3], arr[:, -1, :3]], axis=0)
    bg_rgb = np.median(border, axis=0)
    dist = np.linalg.norm(arr[:, :, :3] - bg_rgb, axis=2)

    new_alpha = np.clip((dist - (tolerance * 0.55)) / max(1.0, tolerance * 0.65) * 255.0, 0, 255)
    arr[:, :, 3] = new_alpha
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def render_brand_symbol_bitmap(
    primary_rgb: tuple[int, int, int],
    secondary_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    *,
    size: int = 512,
    bg_rgb: tuple[int, int, int] | None = None,
    corner_radius_ratio: float = 0.0,
    padding_ratio: float = 0.14,
) -> Image.Image:
    """Render an anti-aliased supersampled brand symbol bitmap at any target size."""
    ss = max(256, size * 2)
    canvas = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    if bg_rgb is not None:
        rad = int(ss * corner_radius_ratio)
        if rad > 0:
            draw.rounded_rectangle([0, 0, ss - 1, ss - 1], radius=rad, fill=(*bg_rgb, 255))
        else:
            draw.rectangle([0, 0, ss - 1, ss - 1], fill=(*bg_rgb, 255))

    cx = ss / 2.0
    cy = ss / 2.0
    radius = ss * (0.5 - padding_ratio)
    ring_width = max(4, int(radius * 0.28))

    # Draw crisp primary arc (290 degrees leaving spark notch top-right)
    bbox = [cx - radius, cy - radius, cx + radius, cy + radius]
    draw.arc(bbox, start=18, end=308, fill=(*primary_rgb, 255), width=ring_width)

    # Inner secondary arc highlight
    inner_r = radius * 0.78
    draw.arc(
        [cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r],
        start=42,
        end=278,
        fill=(*secondary_rgb, 210),
        width=max(2, ring_width // 3),
    )

    # 4-point precision spark at top-right quadrant
    sx = cx + radius * 0.42
    sy = cy - radius * 0.42
    sr_outer = radius * 0.44
    sr_inner = radius * 0.13
    pts: list[tuple[float, float]] = []
    for i in range(8):
        angle = (i * math.pi) / 4.0 - (math.pi / 2.0)
        r = sr_outer if i % 2 == 0 else sr_inner
        pts.append((sx + r * math.cos(angle), sy + r * math.sin(angle)))
    draw.polygon(pts, fill=(*accent_rgb, 255))

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def compose_aspect_banner(
    spec: BrandIdentitySpec,
    cutout_logo: Image.Image,
    *,
    width: int,
    height: int,
    dark_theme: bool = True,
) -> Image.Image:
    """Compose an aspect-ratio-native banner with intentional negative space and clean framing."""
    p = spec.palette
    bg_hex = p.surface_dark if dark_theme else p.surface_light
    fg_hex = p.text_dark if dark_theme else p.text_light
    primary_rgb = hex_to_rgb(p.primary)
    secondary_rgb = hex_to_rgb(p.secondary)
    accent_rgb = hex_to_rgb(p.accent)
    bg_rgb = hex_to_rgb(bg_hex)
    fg_rgb = hex_to_rgb(fg_hex)

    banner = Image.new("RGBA", (width, height), (*bg_rgb, 255))
    draw = ImageDraw.Draw(banner)

    # Subtle architectural grid lines (strictly structured, never random blobs)
    step = max(48, min(width, height) // 10)
    grid_alpha = 26 if dark_theme else 20
    for gx in range(0, width, step):
        draw.line([(gx, 0), (gx, height)], fill=(*primary_rgb, grid_alpha), width=1)
    for gy in range(0, height, step):
        draw.line([(0, gy), (width, gy)], fill=(*primary_rgb, grid_alpha), width=1)

    # Top accent hairline rule
    bar_h = max(4, height // 90)
    draw.rectangle([0, 0, int(width * 0.65), bar_h], fill=(*primary_rgb, 255))
    draw.rectangle([int(width * 0.65), 0, width, bar_h], fill=(*accent_rgb, 255))

    is_portrait = height > width
    margin_x = int(width * 0.08)
    margin_y = int(height * 0.12)

    # Symbol mark placement
    sym_size = int(min(width, height) * (0.28 if is_portrait else 0.34))
    symbol = render_brand_symbol_bitmap(
        primary_rgb,
        secondary_rgb,
        accent_rgb,
        size=sym_size,
    )

    title_size = max(24, int(min(width, height) * (0.075 if is_portrait else 0.095)))
    sub_size = max(14, int(title_size * 0.42))
    title_font = load_truetype_font(title_size, bold=True)
    sub_font = load_truetype_font(sub_size, bold=False)

    if is_portrait:
        # Mobile-native stacked framing with intentional negative space
        sym_x = (width - sym_size) // 2
        sym_y = int(height * 0.18)
        banner.alpha_composite(symbol, (sym_x, sym_y))

        text_y = sym_y + sym_size + int(height * 0.06)
        draw.text((width // 2, text_y), spec.brand_name, font=title_font, fill=(*fg_rgb, 255), anchor="ma")
        if spec.tagline:
            draw.text(
                (width // 2, text_y + int(title_size * 1.35)),
                spec.tagline,
                font=sub_font,
                fill=(*accent_rgb, 255),
                anchor="ma",
            )
    else:
        # Landscape left-aligned identity + right-side proportional source mark preview
        banner.alpha_composite(symbol, (margin_x, margin_y))
        text_y = margin_y + sym_size + int(height * 0.06)
        draw.text((margin_x, text_y), spec.brand_name, font=title_font, fill=(*fg_rgb, 255))
        if spec.tagline:
            draw.text(
                (margin_x, text_y + int(title_size * 1.25)),
                spec.tagline,
                font=sub_font,
                fill=(*accent_rgb, 255),
            )

        # Place scaled source cutout cleanly in right-hand safe frame if aspect permits
        if cutout_logo.width > 0 and cutout_logo.height > 0:
            max_logo_w = int(width * 0.36)
            max_logo_h = int(height * 0.44)
            ratio = min(max_logo_w / cutout_logo.width, max_logo_h / cutout_logo.height)
            lw = max(32, int(cutout_logo.width * ratio))
            lh = max(32, int(cutout_logo.height * ratio))
            resized_cutout = cutout_logo.resize((lw, lh), Image.Resampling.LANCZOS)
            card_pad = 24
            cx0 = width - margin_x - lw - card_pad
            cy0 = (height - lh) // 2 - (card_pad // 2)
            card_bg = (255, 255, 255, 245) if dark_theme else (*hex_to_rgb(p.light_neutral), 220)
            draw.rounded_rectangle(
                [cx0, cy0, cx0 + lw + card_pad * 2, cy0 + lh + card_pad * 2],
                radius=18,
                fill=card_bg,
            )
            banner.alpha_composite(resized_cutout, (cx0 + card_pad, cy0 + card_pad))

    return banner.convert("RGB")


def compose_geometric_illustration(spec: BrandIdentitySpec, *, width: int = 1200, height: int = 800) -> Image.Image:
    """Create a clean geometric brand system illustration anchored to the brand palette."""
    p = spec.palette
    img = Image.new("RGBA", (width, height), (*hex_to_rgb(p.surface_dark), 255))
    draw = ImageDraw.Draw(img)
    pr = hex_to_rgb(p.primary)
    sr = hex_to_rgb(p.secondary)
    ar = hex_to_rgb(p.accent)

    # Concentric modular orbital rings + spark
    cx, cy = width // 2, height // 2
    for idx, radius in enumerate((120, 200, 280, 360)):
        col = pr if idx % 2 == 0 else sr
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=(*col, 110), width=2)

    sym = render_brand_symbol_bitmap(pr, sr, ar, size=240)
    img.alpha_composite(sym, (cx - 120, cy - 120))
    return img.convert("RGB")


def build_contact_sheet(
    items: Iterable[tuple[str, Path]],
    output_path: Path,
    *,
    title: str,
    bg_hex: str = "#F8FAFC",
    cols: int = 4,
    tile_w: int = 320,
    tile_h: int = 240,
) -> Path:
    """Assemble labeled multi-tile QA contact sheet PNG."""
    entries = [(label, p) for label, p in items if p.is_file() and p.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}]
    rows = max(1, math.ceil(len(entries) / cols))
    header_h = 64
    pad = 20
    canvas_w = cols * tile_w + (cols + 1) * pad
    canvas_h = header_h + rows * tile_h + (rows + 1) * pad

    sheet = Image.new("RGB", (canvas_w, canvas_h), hex_to_rgb(bg_hex))
    draw = ImageDraw.Draw(sheet)
    title_font = load_truetype_font(24, bold=True)
    label_font = load_truetype_font(14, bold=False)

    draw.text((pad, 20), title, font=title_font, fill=(22, 24, 34))

    for idx, (label, path) in enumerate(entries):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + pad)
        draw.rounded_rectangle([x0, y0, x0 + tile_w, y0 + tile_h], radius=10, fill=(255, 255, 255), outline=(210, 216, 226), width=2)

        try:
            with Image.open(path) as thumb_src:
                rgba = thumb_src.convert("RGBA")
                max_w = tile_w - 28
                max_h = tile_h - 48
                scale = min(max_w / max(1, rgba.width), max_h / max(1, rgba.height))
                tw = max(8, int(rgba.width * scale))
                th = max(8, int(rgba.height * scale))
                thumb = rgba.resize((tw, th), Image.Resampling.LANCZOS)
                sheet.paste(thumb, (x0 + (tile_w - tw) // 2, y0 + 12 + (max_h - th) // 2), thumb)
        except (OSError, ValueError) as exc:
            _LOGGER.warning("Skipping thumbnail for %s on contact sheet: %s", path, exc)

        draw.text((x0 + 12, y0 + tile_h - 24), label[:36], font=label_font, fill=(45, 50, 64))

    return save_optimized_png(sheet, output_path)


def generate_print_logo_pdf(spec: BrandIdentitySpec, logo_png_path: Path, output_paths: list[Path]) -> None:
    """Generate a vector/high-DPI print-ready PDF containing brand lockup and color specs."""
    p = spec.palette
    width, height = landscape(A4)

    for target in output_paths:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_pdf = target.with_suffix(".tmp.pdf")
        c = rl_canvas.Canvas(str(tmp_pdf), pagesize=landscape(A4))
        c.setTitle(f"{spec.brand_name} Print Master")
        c.setAuthor(spec.developer_or_parent or spec.brand_name)

        c.setFillColor(rl_colors.HexColor(p.surface_light))
        c.rect(0, 0, width, height, fill=1, stroke=0)

        c.setStrokeColor(rl_colors.HexColor(p.primary))
        c.setLineWidth(2)
        c.rect(18 * mm, 18 * mm, width - 36 * mm, height - 36 * mm, fill=0, stroke=1)

        if logo_png_path.is_file():
            img = ImageReader(str(logo_png_path))
            iw, ih = img.getSize()
            max_w = width - 80 * mm
            max_h = height - 105 * mm
            scale = min(max_w / max(1, iw), max_h / max(1, ih))
            dw, dh = iw * scale, ih * scale
            c.drawImage(img, (width - dw) / 2.0, (height - dh) / 2.0 + 12 * mm, width=dw, height=dh, mask="auto")

        c.setFillColor(rl_colors.HexColor(p.text_light))
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(width / 2.0, 32 * mm, f"{spec.brand_name} — Print Reference Sheet")
        c.setFont("Helvetica", 10)
        c.drawCentredString(
            width / 2.0,
            24 * mm,
            f"Primary: {p.primary}   Secondary: {p.secondary}   Accent: {p.accent}   Dark: {p.dark_neutral}",
        )
        c.showPage()
        c.save()
        write_bytes_atomic(target, tmp_pdf.read_bytes())
        tmp_pdf.unlink(missing_ok=True)


def generate_brand_guidelines_pdf(
    spec: BrandIdentitySpec,
    logo_png_path: Path,
    banner_webp_path: Path,
    output_path: Path,
) -> Path:
    """Generate a multi-page Brand Guidelines PDF using ReportLab."""
    p = spec.palette
    w, h = A4
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_pdf = output_path.with_suffix(".tmp.pdf")
    c = rl_canvas.Canvas(str(tmp_pdf), pagesize=A4)
    c.setTitle(f"{spec.brand_name} Brand Identity Guidelines")
    c.setAuthor(spec.developer_or_parent or spec.brand_name)

    # Page 1: Cover
    c.setFillColor(rl_colors.HexColor(p.surface_dark))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setFillColor(rl_colors.HexColor(p.accent))
    c.rect(0, h - 10 * mm, w, 10 * mm, fill=1, stroke=0)

    c.setFillColor(rl_colors.white)
    c.setFont("Helvetica-Bold", 32)
    c.drawString(24 * mm, h - 46 * mm, spec.brand_name)
    c.setFont("Helvetica", 14)
    c.setFillColor(rl_colors.HexColor(p.light_neutral))
    c.drawString(24 * mm, h - 58 * mm, "Brand Identity & Digital Asset Guidelines")
    if spec.tagline:
        c.setFont("Helvetica-Oblique", 12)
        c.setFillColor(rl_colors.HexColor(p.accent))
        c.drawString(24 * mm, h - 68 * mm, spec.tagline)

    if logo_png_path.is_file():
        c.setFillColor(rl_colors.white)
        c.roundRect(24 * mm, h - 165 * mm, w - 48 * mm, 76 * mm, 6 * mm, fill=1, stroke=0)
        img = ImageReader(str(logo_png_path))
        iw, ih = img.getSize()
        scale = min((w - 72 * mm) / max(1, iw), 56 * mm / max(1, ih))
        dw, dh = iw * scale, ih * scale
        c.drawImage(img, (w - dw) / 2.0, h - 127 * mm - dh / 2.0, width=dw, height=dh, mask="auto")

    c.setFont("Helvetica", 10)
    c.setFillColor(rl_colors.HexColor(p.light_neutral))
    steward = spec.developer_or_parent or spec.brand_name
    c.drawString(24 * mm, 24 * mm, f"Brand Steward: {steward}  |  Generated by OriginSpark-MCP")
    c.showPage()

    # Page 2: Color System & WCAG Contrast
    c.setFillColor(rl_colors.HexColor(p.surface_light))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setFillColor(rl_colors.HexColor(p.text_light))
    c.setFont("Helvetica-Bold", 22)
    c.drawString(22 * mm, h - 28 * mm, "01. Color System & Accessibility")
    c.setFont("Helvetica", 11)
    c.drawString(22 * mm, h - 38 * mm, spec.geometry_summary[:96])

    swatches = [
        ("Primary", p.primary),
        ("Secondary", p.secondary),
        ("Accent", p.accent),
        ("Dark Neutral", p.dark_neutral),
        ("Light Neutral", p.light_neutral),
        ("Dark Surface", p.surface_dark),
    ]
    y_cursor = h - 75 * mm
    for idx, (label, hex_code) in enumerate(swatches):
        col = idx % 2
        row = idx // 2
        x = 22 * mm + col * 86 * mm
        y = y_cursor - row * 38 * mm
        c.setFillColor(rl_colors.HexColor(hex_code))
        c.roundRect(x, y, 76 * mm, 22 * mm, 3 * mm, fill=1, stroke=1)
        c.setFillColor(rl_colors.HexColor(p.text_light))
        c.setFont("Helvetica-Bold", 11)
        c.drawString(x, y - 6 * mm, f"{label}: {hex_code}")

    c.setFont("Helvetica", 10)
    c.drawString(
        22 * mm,
        62 * mm,
        f"WCAG Contrast — Primary on Light: {p.contrast_primary_on_light}:1  |  Primary on Dark: {p.contrast_primary_on_dark}:1",
    )
    c.drawString(22 * mm, 52 * mm, f"Display Font: {spec.typography.display_family}")
    c.drawString(22 * mm, 44 * mm, f"Body Font: {spec.typography.body_family}")
    c.showPage()

    # Page 3: Applications & Governance
    c.setFillColor(rl_colors.HexColor(p.surface_light))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setFillColor(rl_colors.HexColor(p.text_light))
    c.setFont("Helvetica-Bold", 22)
    c.drawString(22 * mm, h - 28 * mm, "02. Digital Applications & Policy")
    c.setFont("Helvetica", 10)
    c.drawString(22 * mm, h - 38 * mm, spec.typography.font_license_note[:102])

    if banner_webp_path.is_file():
        with Image.open(banner_webp_path) as b_img:
            tmp_png = output_path.with_suffix(".banner.tmp.png")
            b_img.convert("RGB").save(tmp_png, format="PNG")
        reader = ImageReader(str(tmp_png))
        iw, ih = reader.getSize()
        scale = min((w - 44 * mm) / max(1, iw), 92 * mm / max(1, ih))
        dw, dh = iw * scale, ih * scale
        c.drawImage(reader, 22 * mm, h - 140 * mm, width=dw, height=dh)
        tmp_png.unlink(missing_ok=True)

    c.setFont("Helvetica-Bold", 12)
    c.drawString(22 * mm, 76 * mm, "Brand Integrity & QA Guardrails")
    c.setFont("Helvetica", 10)
    notes = [
        "- Preserve original mark geometry; never substitute generic blobs or gradients.",
        "- Verify SVG purity (zero embedded rasters, zero active scripts or external URIs).",
        "- Enforce byte budgets and WCAG 2.2 AA contrast thresholds across surfaces.",
    ]
    for i, line in enumerate(notes):
        c.drawString(22 * mm, 64 * mm - i * 8 * mm, line)

    c.showPage()
    c.save()
    write_bytes_atomic(output_path, tmp_pdf.read_bytes())
    tmp_pdf.unlink(missing_ok=True)
    return output_path


def save_icon_formats(
    symbol_master: Image.Image,
    *,
    ico_path: Path,
    icns_path: Path | None = None,
) -> None:
    """Save multi-resolution ICO (and optional ICNS) icons."""
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    rgba = symbol_master.convert("RGBA")
    rgba.save(ico_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    if icns_path is not None:
        icns_path.parent.mkdir(parents=True, exist_ok=True)
        rgba.resize((512, 512), Image.Resampling.LANCZOS).save(icns_path, format="ICNS")


__all__ = [
    "build_contact_sheet",
    "compose_aspect_banner",
    "compose_geometric_illustration",
    "extract_transparent_cutout",
    "generate_brand_guidelines_pdf",
    "generate_print_logo_pdf",
    "load_truetype_font",
    "render_brand_symbol_bitmap",
    "save_icon_formats",
    "save_optimized_avif",
    "save_optimized_png",
    "save_optimized_webp",
]
