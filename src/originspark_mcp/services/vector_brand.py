"""Pure-vector SVG, pattern, certificate, and Lottie/dotLottie generators."""

from __future__ import annotations

import html
import json
import zipfile
from pathlib import Path
from typing import Any

from originspark_mcp.optimization.optimizer import minify_svg
from originspark_mcp.security.guardrails import sanitize_svg
from originspark_mcp.services.analyzer import BrandIdentitySpec
from originspark_mcp.storage.workspace import write_bytes_atomic, write_text_atomic
from originspark_mcp.validation.validators import hex_to_rgb


def _esc(text: str | None) -> str:
    return html.escape(text or "", quote=True)


def _hex_to_lottie_rgba(hex_color: str, alpha: float = 1.0) -> list[float]:
    r, g, b = hex_to_rgb(hex_color)
    return [round(r / 255.0, 4), round(g / 255.0, 4), round(b / 255.0, 4), alpha]


def _brand_monogram(brand_name: str) -> str:
    words = [w for w in brand_name.strip().split() if w]
    if not words:
        return "B"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()


def _symbol_group(
    *,
    fill_attr: str,
    stroke_attr: str | None = None,
    monogram: str = "",
    tx: float = 128.0,
    ty: float = 128.0,
    scale: float = 1.0,
) -> str:
    """Render a precision geometric arc + 4-point spark emblem (pure vector, zero raster)."""
    stroke_part = (
        f' fill="none" stroke="{stroke_attr}" stroke-width="5" stroke-linejoin="round"'
        if stroke_attr
        else f' fill="{fill_attr}"'
    )
    mono_el = ""
    if monogram and not stroke_attr:
        mono_el = (
            f'<text x="0" y="14" text-anchor="middle" '
            f'font-family="Space Grotesk, Inter, sans-serif" font-size="22" '
            f'font-weight="700" fill="{fill_attr}" opacity="0.92">{_esc(monogram)}</text>'
        )
    return (
        f'<g transform="translate({tx},{ty}) scale({scale})">'
        f'<path d="M 34 -42 A 66 66 0 1 0 64 14 L 38 8 A 38 38 0 1 1 18 -26 Z"{stroke_part} />'
        f'<path d="M 36 -82 Q 40 -48 76 -42 Q 40 -36 36 -2 Q 32 -36 -4 -42 Q 32 -48 36 -82 Z"{stroke_part} />'
        f"{mono_el}</g>"
    )


def build_logo_svg_variants(spec: BrandIdentitySpec) -> dict[str, str]:
    """Generate all 15 pure-vector logo SVG variants strictly derived from ``spec``."""
    p = spec.palette
    brand = _esc(spec.brand_name)
    parent = _esc(spec.developer_or_parent or spec.brand_name)
    tagline = _esc(spec.tagline or "")
    monogram = _brand_monogram(spec.brand_name)
    font_display = _esc(spec.typography.display_family)

    grad_def = (
        f'<defs><linearGradient id="osGrad" x1="10%" y1="90%" x2="90%" y2="10%">'
        f'<stop offset="0%" stop-color="{p.primary}" />'
        f'<stop offset="55%" stop-color="{p.secondary}" />'
        f'<stop offset="100%" stop-color="{p.accent}" />'
        f"</linearGradient></defs>"
    )

    def wrap(width: int, height: int, body: str, *, label: str, opacity: str = "1") -> str:
        raw = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" opacity="{opacity}" role="img" '
            f'aria-label="{label}">{body}</svg>'
        )
        return minify_svg(sanitize_svg(raw))

    def horizontal_lockup(text_fill: str, accent_fill: str, *, bg_rect: str = "", opacity: str = "1") -> str:
        sym = _symbol_group(fill_attr=accent_fill, tx=108, ty=116, scale=0.82)
        sub_text = (
            f'<text x="206" y="172" font-family="{font_display}" font-size="22" '
            f'font-weight="600" letter-spacing="1.2" fill="{accent_fill}">{tagline}</text>'
            if tagline
            else ""
        )
        body = (
            f"{grad_def}{bg_rect}{sym}"
            f'<text x="204" y="128" font-family="{font_display}" font-size="68" '
            f'font-weight="800" fill="{text_fill}">{brand}</text>{sub_text}'
        )
        return wrap(880, 232, body, label=brand, opacity=opacity)

    variants: dict[str, str] = {}
    variants["logo-primary.svg"] = horizontal_lockup(p.text_light, "url(#osGrad)")
    variants["logo-horizontal.svg"] = horizontal_lockup(p.text_light, "url(#osGrad)")
    variants["logo-light.svg"] = horizontal_lockup(
        p.text_light,
        "url(#osGrad)",
        bg_rect=f'<rect width="880" height="232" rx="16" fill="{p.surface_light}" />',
    )
    variants["logo-dark.svg"] = horizontal_lockup(
        p.text_dark,
        "url(#osGrad)",
        bg_rect=f'<rect width="880" height="232" rx="16" fill="{p.surface_dark}" />',
    )
    variants["logo-white.svg"] = horizontal_lockup("#FFFFFF", "#FFFFFF")
    variants["logo-black.svg"] = horizontal_lockup("#111111", "#111111")
    variants["logo-watermark.svg"] = horizontal_lockup(p.text_light, p.dark_neutral, opacity="0.24")

    # Outline variant
    outline_sym = _symbol_group(fill_attr="none", stroke_attr=p.primary, tx=108, ty=116, scale=0.82)
    variants["logo-outline.svg"] = wrap(
        880,
        232,
        f"{outline_sym}<text x=\"204\" y=\"128\" font-family=\"{font_display}\" font-size=\"68\" "
        f"font-weight=\"800\" fill=\"none\" stroke=\"{p.primary}\" stroke-width=\"2.2\">{brand}</text>",
        label=f"{brand} outline",
    )

    # Symbol only
    variants["logo-symbol.svg"] = wrap(
        256,
        256,
        f"{grad_def}{_symbol_group(fill_attr='url(#osGrad)', tx=128, ty=128, scale=1.05)}",
        label=f"{brand} symbol",
    )

    # Wordmark only
    variants["logo-wordmark.svg"] = wrap(
        680,
        140,
        f'{grad_def}<text x="24" y="92" font-family="{font_display}" font-size="68" '
        f'font-weight="800" fill="{p.text_light}">{brand}</text>'
        f'<rect x="24" y="108" width="160" height="6" rx="3" fill="url(#osGrad)" />',
        label=f"{brand} wordmark",
    )

    # Stacked lockup
    variants["logo-stacked.svg"] = wrap(
        420,
        320,
        f"{grad_def}{_symbol_group(fill_attr='url(#osGrad)', tx=210, ty=108, scale=0.88)}"
        f'<text x="210" y="238" text-anchor="middle" font-family="{font_display}" '
        f'font-size="44" font-weight="800" fill="{p.text_light}">{brand}</text>'
        + (
            f'<text x="210" y="276" text-anchor="middle" font-family="{font_display}" '
            f'font-size="18" font-weight="600" fill="{p.primary}">{tagline}</text>'
            if tagline
            else ""
        ),
        label=f"{brand} stacked",
    )

    # Compact / Footer / Admin / Parent-company
    variants["logo-compact.svg"] = wrap(
        360,
        96,
        f"{grad_def}{_symbol_group(fill_attr='url(#osGrad)', tx=48, ty=48, scale=0.38)}"
        f'<text x="96" y="60" font-family="{font_display}" font-size="34" font-weight="800" fill="{p.text_light}">{brand}</text>',
        label=f"{brand} compact",
    )
    variants["logo-footer.svg"] = wrap(
        360,
        96,
        f"{grad_def}{_symbol_group(fill_attr='url(#osGrad)', tx=48, ty=48, scale=0.36)}"
        f'<text x="94" y="58" font-family="{font_display}" font-size="30" font-weight="700" fill="{p.text_dark}">{brand}</text>',
        label=f"{brand} footer",
    )
    variants["logo-admin.svg"] = wrap(
        420,
        104,
        f'{grad_def}<rect width="420" height="104" rx="14" fill="{p.surface_dark}" />'
        f"{_symbol_group(fill_attr='url(#osGrad)', tx=54, ty=52, scale=0.38)}"
        f'<text x="102" y="62" font-family="{font_display}" font-size="30" font-weight="800" fill="{p.text_dark}">{brand}</text>'
        f'<rect x="316" y="34" width="84" height="34" rx="8" fill="{p.accent}" />'
        f'<text x="358" y="57" text-anchor="middle" font-family="{font_display}" font-size="14" font-weight="700" fill="#FFFFFF">ADMIN</text>',
        label=f"{brand} admin",
    )
    variants["logo-parent-company.svg"] = wrap(
        480,
        120,
        f'{grad_def}<rect x="16" y="22" width="76" height="76" rx="18" fill="{p.surface_dark}" />'
        f'<text x="54" y="70" text-anchor="middle" font-family="{font_display}" font-size="28" font-weight="800" fill="#FFFFFF">{_esc(_brand_monogram(parent))}</text>'
        f'<text x="114" y="66" font-family="{font_display}" font-size="34" font-weight="800" fill="{p.text_light}">{parent}</text>'
        f'<text x="116" y="92" font-family="{font_display}" font-size="14" font-weight="600" letter-spacing="1.5" fill="{p.primary}">BRAND ARCHITECTURE</text>',
        label=parent,
    )

    # Extra icons/adaptive SVGs
    variants["favicon.svg"] = wrap(
        64,
        64,
        f'{grad_def}<rect width="64" height="64" rx="14" fill="{p.surface_dark}" />'
        f"{_symbol_group(fill_attr='url(#osGrad)', tx=32, ty=32, scale=0.28)}",
        label=f"{brand} favicon",
    )
    variants["android-adaptive-bg.svg"] = wrap(
        108,
        108,
        f'<rect width="108" height="108" fill="{p.surface_dark}" />'
        f'<circle cx="54" cy="54" r="46" fill="{p.primary}" opacity="0.18" />',
        label=f"{brand} adaptive background",
    )
    variants["android-adaptive-fg.svg"] = wrap(
        108,
        108,
        f"{grad_def}{_symbol_group(fill_attr='url(#osGrad)', tx=54, ty=54, scale=0.38)}",
        label=f"{brand} adaptive foreground",
    )
    # Also attach subtle monogram reference inside a data-less symbol variant if needed
    _ = monogram
    return variants


def build_svg_patterns(spec: BrandIdentitySpec) -> dict[str, str]:
    """Generate 4 pure-vector geometric/brand SVG patterns."""
    p = spec.palette
    brand = _esc(spec.brand_name)

    def wrap(w: int, h: int, body: str, label: str) -> str:
        raw = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" role="img" aria-label="{label}">{body}</svg>'
        )
        return minify_svg(sanitize_svg(raw))

    return {
        "pattern-grid.svg": wrap(
            240,
            240,
            f'<defs><pattern id="g" width="40" height="40" patternUnits="userSpaceOnUse">'
            f'<path d="M 40 0 L 0 0 0 40" fill="none" stroke="{p.primary}" stroke-width="1" opacity="0.18" />'
            f'<circle cx="40" cy="40" r="2" fill="{p.accent}" opacity="0.4" />'
            f'</pattern></defs><rect width="240" height="240" fill="{p.surface_light}" />'
            f'<rect width="240" height="240" fill="url(#g)" />',
            f"{brand} grid pattern",
        ),
        "pattern-geometric.svg": wrap(
            240,
            240,
            f'<defs><pattern id="sg" width="80" height="80" patternUnits="userSpaceOnUse">'
            f'<path d="M40 16 Q43 37 64 40 Q43 43 40 64 Q37 43 16 40 Q37 37 40 16 Z" fill="{p.primary}" opacity="0.16" />'
            f'<circle cx="40" cy="40" r="26" fill="none" stroke="{p.secondary}" stroke-width="1" opacity="0.15" />'
            f'</pattern></defs><rect width="240" height="240" fill="{p.surface_light}" />'
            f'<rect width="240" height="240" fill="url(#sg)" />',
            f"{brand} geometric pattern",
        ),
        "pattern-diagonal.svg": wrap(
            240,
            240,
            f'<defs><pattern id="dg" width="24" height="24" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<line x1="0" y1="0" x2="0" y2="24" stroke="{p.secondary}" stroke-width="2" opacity="0.16" />'
            f'</pattern></defs><rect width="240" height="240" fill="{p.surface_dark}" />'
            f'<rect width="240" height="240" fill="url(#dg)" />',
            f"{brand} diagonal pattern",
        ),
        "pattern-certificate-guilloche.svg": wrap(
            320,
            320,
            f'<defs><pattern id="cg" width="64" height="64" patternUnits="userSpaceOnUse">'
            f'<circle cx="32" cy="32" r="28" fill="none" stroke="{p.primary}" stroke-width="0.9" opacity="0.14" />'
            f'<circle cx="32" cy="32" r="18" fill="none" stroke="{p.accent}" stroke-width="0.9" opacity="0.14" />'
            f'</pattern></defs><rect width="320" height="320" fill="{p.surface_light}" />'
            f'<rect width="320" height="320" fill="url(#cg)" />',
            f"{brand} certificate guilloche pattern",
        ),
    }


def build_certificates_and_seals(spec: BrandIdentitySpec) -> dict[str, str]:
    """Generate printable vector certificates and brand verification seals."""
    p = spec.palette
    brand = _esc(spec.brand_name)
    parent = _esc(spec.developer_or_parent or spec.brand_name)
    font_display = _esc(spec.typography.display_family)

    cert_raw = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 792" width="1120" height="792" '
        f'role="img" aria-label="{brand} Brand Authenticity Certificate">'
        f'<rect width="1120" height="792" fill="{p.surface_light}" />'
        f'<rect x="28" y="28" width="1064" height="736" rx="12" fill="none" stroke="{p.primary}" stroke-width="4" />'
        f'<rect x="44" y="44" width="1032" height="704" rx="8" fill="none" stroke="{p.accent}" stroke-width="1.5" opacity="0.7" />'
        f"{_symbol_group(fill_attr=p.primary, tx=560, ty=152, scale=0.85)}"
        f'<text x="560" y="268" text-anchor="middle" font-family="{font_display}" font-size="18" '
        f'font-weight="700" letter-spacing="4" fill="{p.primary}">BRAND IDENTITY SPECIFICATION CERTIFICATE</text>'
        f'<text x="560" y="346" text-anchor="middle" font-family="{font_display}" font-size="56" '
        f'font-weight="800" fill="{p.text_light}">{brand}</text>'
        f'<line x1="280" y1="382" x2="840" y2="382" stroke="{p.border_light}" stroke-width="2" />'
        f'<text x="560" y="432" text-anchor="middle" font-family="{font_display}" font-size="22" '
        f'fill="{p.text_light}">Verified Asset Suite — Primary {p.primary} | Secondary {p.secondary} | Accent {p.accent}</text>'
        f'<text x="560" y="478" text-anchor="middle" font-family="{font_display}" font-size="18" '
        f'fill="{p.dark_neutral}">Steward: {parent}</text>'
        f'<g transform="translate(860,570)">'
        f'<circle cx="72" cy="72" r="64" fill="{p.surface_dark}" stroke="{p.accent}" stroke-width="4" />'
        f'<circle cx="72" cy="72" r="52" fill="none" stroke="#FFFFFF" stroke-width="1.5" stroke-dasharray="4 4" />'
        f'<text x="72" y="68" text-anchor="middle" font-family="{font_display}" font-size="14" font-weight="700" fill="#FFFFFF">VERIFIED</text>'
        f'<text x="72" y="88" text-anchor="middle" font-family="{font_display}" font-size="12" font-weight="600" fill="{p.accent}">BRAND QA</text>'
        f"</g></svg>"
    )

    seal_raw = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" '
        f'role="img" aria-label="{brand} Verification Seal">'
        f'<circle cx="128" cy="128" r="118" fill="{p.surface_dark}" stroke="{p.primary}" stroke-width="6" />'
        f'<circle cx="128" cy="128" r="102" fill="none" stroke="{p.accent}" stroke-width="2" stroke-dasharray="6 4" />'
        f"{_symbol_group(fill_attr='#FFFFFF', tx=128, ty=106, scale=0.52)}"
        f'<text x="128" y="182" text-anchor="middle" font-family="{font_display}" font-size="18" '
        f'font-weight="800" fill="#FFFFFF">{brand}</text>'
        f'<text x="128" y="206" text-anchor="middle" font-family="{font_display}" font-size="12" '
        f'font-weight="700" letter-spacing="2" fill="{p.accent}">VERIFIED MARK</text></svg>'
    )

    return {
        "brand-authenticity-certificate.svg": minify_svg(sanitize_svg(cert_raw)),
        "brand-verification-seal.svg": minify_svg(sanitize_svg(seal_raw)),
    }


def build_animated_loading_svg(spec: BrandIdentitySpec) -> str:
    """Create a pure-vector SMIL/CSS loading SVG derived from the brand mark."""
    p = spec.palette
    brand = _esc(spec.brand_name)
    raw = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" '
        f'role="img" aria-label="{brand} loading animation">'
        f'<defs><linearGradient id="osSpinGrad" x1="10%" y1="90%" x2="90%" y2="10%">'
        f'<stop offset="0%" stop-color="{p.primary}" />'
        f'<stop offset="100%" stop-color="{p.accent}" />'
        f"</linearGradient></defs>"
        f'<g transform="translate(128,128)">'
        f'<g><animateTransform attributeName="transform" type="rotate" from="0 0 0" to="360 0 0" dur="1.4s" repeatCount="indefinite" />'
        f'<path d="M 34 -42 A 66 66 0 1 0 64 14 L 38 8 A 38 38 0 1 1 18 -26 Z" fill="url(#osSpinGrad)" />'
        f'<path d="M 36 -82 Q 40 -48 76 -42 Q 40 -36 36 -2 Q 32 -36 -4 -42 Q 32 -48 36 -82 Z" fill="{p.accent}" />'
        f"</g></g></svg>"
    )
    return minify_svg(sanitize_svg(raw))


def _lottie_template(spec: BrandIdentitySpec, name_suffix: str, *, op: int, rotate_end: int, scale_start: int) -> dict[str, Any]:
    p = spec.palette
    fg_color = _hex_to_lottie_rgba(p.accent)
    ring_color = _hex_to_lottie_rgba(p.primary)
    return {
        "v": "5.9.0",
        "fr": 60,
        "ip": 0,
        "op": op,
        "w": 512,
        "h": 512,
        "nm": f"{spec.brand_name}-{name_suffix}",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "BrandSparkSymbol",
                "sr": 1,
                "ks": {
                    "o": {"a": 1, "k": [{"t": 0, "s": [100], "e": [100]}, {"t": 20, "s": [100]}]},
                    "r": {"a": 1, "k": [{"t": 0, "s": [0], "e": [rotate_end]}, {"t": op, "s": [rotate_end]}]},
                    "p": {"a": 0, "k": [256, 256, 0]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {
                        "a": 1,
                        "k": [
                            {"t": 0, "s": [scale_start, scale_start, 100], "e": [100, 100, 100]},
                            {"t": max(12, op // 2), "s": [106, 106, 100], "e": [100, 100, 100]},
                            {"t": op, "s": [100, 100, 100]},
                        ],
                    },
                },
                "ao": 0,
                "shapes": [
                    {
                        "ty": "gr",
                        "nm": "SparkStar",
                        "it": [
                            {
                                "ty": "sr",
                                "sy": 1,
                                "d": 1,
                                "pt": {"a": 0, "k": 4},
                                "p": {"a": 0, "k": [0, 0]},
                                "r": {"a": 0, "k": 0},
                                "ir": {"a": 0, "k": 38},
                                "is": {"a": 0, "k": 0},
                                "or": {"a": 0, "k": 116},
                                "os": {"a": 0, "k": 0},
                            },
                            {"ty": "fl", "c": {"a": 0, "k": fg_color}, "o": {"a": 0, "k": 100}},
                            {
                                "ty": "tr",
                                "p": {"a": 0, "k": [0, 0]},
                                "a": {"a": 0, "k": [0, 0]},
                                "s": {"a": 0, "k": [100, 100]},
                                "r": {"a": 0, "k": 0},
                                "o": {"a": 0, "k": 100},
                            },
                        ],
                    },
                    {
                        "ty": "gr",
                        "nm": "PrecisionRing",
                        "it": [
                            {"ty": "el", "d": 1, "s": {"a": 0, "k": [300, 300]}, "p": {"a": 0, "k": [0, 0]}},
                            {"ty": "st", "c": {"a": 0, "k": ring_color}, "o": {"a": 0, "k": 100}, "w": {"a": 0, "k": 24}},
                            {
                                "ty": "tr",
                                "p": {"a": 0, "k": [0, 0]},
                                "a": {"a": 0, "k": [0, 0]},
                                "s": {"a": 0, "k": [100, 100]},
                                "r": {"a": 0, "k": 0},
                                "o": {"a": 0, "k": 100},
                            },
                        ],
                    },
                ],
                "ip": 0,
                "op": op,
                "st": 0,
            }
        ],
    }


def write_lottie_and_dotlottie_assets(
    spec: BrandIdentitySpec,
    public_anim_dir: Path,
    source_anim_dir: Path,
) -> dict[str, Any]:
    """Write Lottie JSON, dotLottie (.lottie) archives, animated SVG, and honest disclosures."""
    public_anim_dir.mkdir(parents=True, exist_ok=True)
    source_anim_dir.mkdir(parents=True, exist_ok=True)

    specs = {
        "logo-loading": _lottie_template(spec, "logo-loading", op=72, rotate_end=360, scale_start=84),
        "logo-reveal": _lottie_template(spec, "logo-reveal", op=90, rotate_end=90, scale_start=60),
        "logo-morph": _lottie_template(spec, "logo-morph", op=72, rotate_end=180, scale_start=76),
        "logo-transition": _lottie_template(spec, "logo-transition", op=48, rotate_end=120, scale_start=90),
    }

    written: list[str] = []
    for key, payload in specs.items():
        json_text = json.dumps(payload, indent=2) + "\n"
        src_json = source_anim_dir / f"{key}.lottie.json"
        write_text_atomic(src_json, json_text)
        written.append(str(src_json))

        pub_json = public_anim_dir / f"{key}.json"
        write_text_atomic(pub_json, json_text)
        written.append(str(pub_json))

        if key in ("logo-loading", "logo-reveal"):
            dot_path = public_anim_dir / f"{key}.lottie"
            manifest = {
                "version": "1.0",
                "generator": "OriginSpark-MCP/1.0.0",
                "animations": [{"id": key, "speed": 1, "themeColor": spec.palette.primary}],
            }
            tmp_zip = public_anim_dir / f".{key}.lottie.tmp"
            with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
                zf.writestr("manifest.json", json.dumps(manifest, separators=(",", ":")))
                zf.writestr(f"animations/{key}.json", json.dumps(payload, separators=(",", ":")))
            write_bytes_atomic(dot_path, tmp_zip.read_bytes())
            tmp_zip.unlink(missing_ok=True)
            written.append(str(dot_path))

    loading_svg = build_animated_loading_svg(spec)
    loading_svg_path = public_anim_dir / "logo-loading.svg"
    write_text_atomic(loading_svg_path, loading_svg)
    written.append(str(loading_svg_path))

    storyboard = (
        f"# {spec.brand_name} Motion Storyboard & Export Disclosure\n\n"
        "Native `.riv` binary files require the Rive Editor CLI/runtime compiler, and "
        "`.webm`/`.mp4` video renders require `ffmpeg`, which are not bundled as native binary "
        "encoders here. Per strict file integrity policy, no fake `.riv`, `.webm`, or `.mp4` files were emitted.\n\n"
        "## Generated Genuine Motion Assets\n"
        "- `logo-loading.svg` (pure vector SMIL animation)\n"
        "- `logo-loading.json` / `logo-loading.lottie` (1.2s @ 60fps loop)\n"
        "- `logo-reveal.json` / `logo-reveal.lottie` (1.5s @ 60fps reveal)\n"
        "- `logo-morph.json` & `logo-transition.json` (vector state specs)\n"
    )
    sb_path = source_anim_dir / "rive-and-video-storyboard.md"
    write_text_atomic(sb_path, storyboard)
    written.append(str(sb_path))

    return {
        "files": written,
        "unsupported_proprietary_exporters": [
            {
                "format": ".riv",
                "reason": "Native Rive binary compiler is not installed; exported Lottie + storyboard instead.",
            },
            {
                "format": ".mp4/.webm",
                "reason": "ffmpeg video encoder is omitted unless installed; exported Lottie/dotLottie + animated SVG.",
            },
        ],
    }
