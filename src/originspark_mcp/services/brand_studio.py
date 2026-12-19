"""End-to-end brand digital asset generation and verified ZIP packaging."""

from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PIL import Image

from originspark_mcp.configuration.settings import BudgetSettings, get_settings
from originspark_mcp.services.analyzer import BrandIdentitySpec, analyze_brand_image
from originspark_mcp.services.raster_composer import (
    build_contact_sheet,
    compose_aspect_banner,
    compose_geometric_illustration,
    extract_transparent_cutout,
    generate_brand_guidelines_pdf,
    generate_print_logo_pdf,
    render_brand_symbol_bitmap,
    save_icon_formats,
    save_optimized_avif,
    save_optimized_png,
    save_optimized_webp,
)
from originspark_mcp.services.vector_brand import (
    build_certificates_and_seals,
    build_logo_svg_variants,
    build_svg_patterns,
    write_lottie_and_dotlottie_assets,
)
from originspark_mcp.storage.workspace import (
    create_job_workspace,
    create_safe_zip,
    sha256_file,
    write_json_atomic,
    write_text_atomic,
)
from originspark_mcp.validation.validators import hex_to_rgb


def _write_svg_set(svgs: dict[str, str], target_dir: Path, secondary_dir: Path | None = None) -> list[str]:
    paths: list[str] = []
    for filename, content in svgs.items():
        pub = target_dir / filename
        write_text_atomic(pub, content)
        paths.append(str(pub))
        if secondary_dir is not None:
            sec = secondary_dir / filename
            write_text_atomic(sec, content)
            paths.append(str(sec))
    return paths


def _build_design_tokens(spec: BrandIdentitySpec) -> dict[str, Any]:
    p = spec.palette
    t = spec.typography
    return {
        "$schema": "https://design-tokens.org/schema/1.0.0",
        "brand": spec.brand_name,
        "parent": spec.developer_or_parent,
        "color": {
            "primary": {"$value": p.primary, "$type": "color"},
            "secondary": {"$value": p.secondary, "$type": "color"},
            "accent": {"$value": p.accent, "$type": "color"},
            "darkNeutral": {"$value": p.dark_neutral, "$type": "color"},
            "lightNeutral": {"$value": p.light_neutral, "$type": "color"},
            "surfaceLight": {"$value": p.surface_light, "$type": "color"},
            "surfaceDark": {"$value": p.surface_dark, "$type": "color"},
            "textLight": {"$value": p.text_light, "$type": "color"},
            "textDark": {"$value": p.text_dark, "$type": "color"},
            "borderLight": {"$value": p.border_light, "$type": "color"},
            "borderDark": {"$value": p.border_dark, "$type": "color"},
            "semantic": {
                "success": {"$value": p.success, "$type": "color"},
                "warning": {"$value": p.warning, "$type": "color"},
                "error": {"$value": p.error, "$type": "color"},
            },
        },
        "typography": {
            "display": {"$value": t.display_family, "$type": "fontFamily"},
            "heading": {"$value": t.heading_family, "$type": "fontFamily"},
            "body": {"$value": t.body_family, "$type": "fontFamily"},
            "mono": {"$value": t.mono_family, "$type": "fontFamily"},
            "weights": t.weights,
            "lineHeights": t.line_heights,
            "letterSpacing": t.letter_spacing,
        },
        "spacing": {"xs": "4px", "sm": "8px", "md": "16px", "lg": "24px", "xl": "40px", "2xl": "64px"},
        "radius": {"sm": "6px", "md": "12px", "lg": "18px", "pill": "9999px"},
    }


def _copy_if_svg_or_render_png(
    source_path: Path,
    spec: BrandIdentitySpec,
    cutout: Image.Image,
    logos_dir: Path,
    budgets: BudgetSettings,
) -> dict[str, Any]:
    """Generate raster primary/transparent/WebP/AVIF logo assets."""
    disclosures: list[str] = []
    # Primary high-resolution raster logo on light surface
    if source_path.suffix.lower() != ".svg":
        with Image.open(source_path) as raw:
            primary_img = raw.convert("RGB")
    else:
        primary_img = compose_aspect_banner(spec, cutout, width=1200, height=400, dark_theme=False)

    logo_primary_png = save_optimized_png(primary_img, logos_dir / "logo-primary.png")
    logo_transparent_png = save_optimized_png(cutout, logos_dir / "logo-transparent.png")
    logo_primary_webp = save_optimized_webp(primary_img, logos_dir / "logo-primary.webp", max_bytes=budgets.heroBannerWebp)
    avif_path, avif_note = save_optimized_avif(primary_img, logos_dir / "logo-primary.avif")
    if avif_note:
        disclosures.append(avif_note)

    return {
        "logo_primary_png": logo_primary_png,
        "logo_transparent_png": logo_transparent_png,
        "logo_primary_webp": logo_primary_webp,
        "logo_primary_avif": avif_path,
        "disclosures": disclosures,
    }


def execute_brand_pipeline(
    source_path: str | Path,
    *,
    output_dir: str | Path,
    brand_name: str | None = None,
    developer_or_parent: str | None = None,
    tagline: str | None = None,
    industry: str | None = None,
    audience: str | None = None,
    existing_colors: list[str] | None = None,
    typography_preferences: dict[str, str] | None = None,
    input_base_dir: str | Path | None = None,
    job_id: str | None = None,
    create_zip: bool = True,
) -> dict[str, Any]:
    """Run the complete OriginSpark brand generation pipeline into ``output_dir``."""
    settings = get_settings()
    budgets = settings.budgets

    spec = analyze_brand_image(
        source_path,
        brand_name=brand_name,
        developer_or_parent=developer_or_parent,
        tagline=tagline,
        industry=industry,
        audience=audience,
        existing_colors=existing_colors,
        typography_preferences=typography_preferences,
        base_dir=input_base_dir,
        max_upload_bytes=settings.effective_max_upload_bytes,
    )

    ws = create_job_workspace(output_dir, job_id=job_id)
    job_root = ws["job_root"]
    pub = ws["public_brand"]
    src_root = ws["brand_source"]

    # Subdirectories under public/brand/
    dirs = {
        "logos": pub / "logos",
        "banners": pub / "banners",
        "icons": pub / "icons",
        "android": pub / "app" / "android",
        "ios": pub / "app" / "ios",
        "desktop": pub / "app" / "desktop",
        "splash": pub / "app" / "splash",
        "store": pub / "app" / "store",
        "animations": pub / "animations",
        "illustrations": pub / "illustrations",
        "patterns": pub / "patterns",
        "social": pub / "social",
        "email": pub / "email",
        "certificates": pub / "certificates",
        "licenses": pub / "licenses",
        "guidelines": pub / "guidelines",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    # Subdirectories under brand-source/
    src_dirs = {
        "original": src_root / "original",
        "cutouts": src_root / "cutouts",
        "vectors": src_root / "vectors",
        "animation_source": src_root / "animation-source",
        "print_source": src_root / "print-source",
        "editable": src_root / "editable",
        "previews": src_root / "previews",
    }
    for d in src_dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    # Preserve original upload and write brand-identity-spec.json
    resolved_src = Path(spec.source_path)
    shutil.copy2(resolved_src, src_dirs["original"] / resolved_src.name)
    write_json_atomic(src_dirs["editable"] / "brand-identity-spec.json", spec.model_dump())

    # 1. Pure-vector logo SVGs (all 15 variants + favicon + android adaptive)
    all_svgs = build_logo_svg_variants(spec)
    logo_variants = {k: v for k, v in all_svgs.items() if k.startswith("logo-")}
    _write_svg_set(logo_variants, dirs["logos"], secondary_dir=src_dirs["vectors"])
    write_text_atomic(dirs["icons"] / "favicon.svg", all_svgs["favicon.svg"])
    write_text_atomic(dirs["android"] / "android-adaptive-bg.svg", all_svgs["android-adaptive-bg.svg"])
    write_text_atomic(dirs["android"] / "android-adaptive-fg.svg", all_svgs["android-adaptive-fg.svg"])

    # 2. Cutout & raster logos + print PDF
    cutout = extract_transparent_cutout(resolved_src, bg_hex=spec.palette.background_detected)
    save_optimized_png(cutout, src_dirs["cutouts"] / "logo-transparent-cutout.png")
    raster_logos = _copy_if_svg_or_render_png(resolved_src, spec, cutout, dirs["logos"], budgets)
    generate_print_logo_pdf(
        spec,
        raster_logos["logo_primary_png"],
        [dirs["logos"] / "logo-print.pdf", src_dirs["print_source"] / "logo-print.pdf"],
    )

    # 3. Icons (favicon, PWA, Android, iOS, Desktop)
    p = spec.palette
    pr, sr, ar = hex_to_rgb(p.primary), hex_to_rgb(p.secondary), hex_to_rgb(p.accent)
    dark_bg = hex_to_rgb(p.surface_dark)
    symbol_master = render_brand_symbol_bitmap(pr, sr, ar, size=1024, bg_rgb=dark_bg, corner_radius_ratio=0.18)
    maskable_master = render_brand_symbol_bitmap(pr, sr, ar, size=512, bg_rgb=dark_bg, corner_radius_ratio=0.0, padding_ratio=0.22)

    save_icon_formats(
        symbol_master,
        ico_path=dirs["icons"] / "favicon.ico",
        icns_path=dirs["desktop"] / "app-icon.icns",
    )
    save_icon_formats(symbol_master, ico_path=dirs["desktop"] / "app-icon.ico")

    for px in (16, 32, 48):
        save_optimized_png(symbol_master.resize((px, px), Image.Resampling.LANCZOS), dirs["icons"] / f"favicon-{px}.png")
    save_optimized_png(symbol_master.resize((180, 180), Image.Resampling.LANCZOS), dirs["icons"] / "apple-touch-icon.png")
    for px in (72, 96, 128, 144, 152, 192, 384, 512):
        save_optimized_png(symbol_master.resize((px, px), Image.Resampling.LANCZOS), dirs["icons"] / f"icon-{px}.png")
    for px in (192, 512):
        save_optimized_png(maskable_master.resize((px, px), Image.Resampling.LANCZOS), dirs["icons"] / f"icon-maskable-{px}.png")

    for px in (48, 72, 96, 144, 192):
        save_optimized_png(symbol_master.resize((px, px), Image.Resampling.LANCZOS), dirs["android"] / f"ic_launcher-{px}.png")
    save_optimized_png(symbol_master.resize((512, 512), Image.Resampling.LANCZOS), dirs["android"] / "play-store-icon.png")

    for fname, px in (("icon-60@2x.png", 120), ("icon-60@3x.png", 180), ("icon-76@2x.png", 152), ("icon-83.5@2x.png", 167)):
        save_optimized_png(symbol_master.resize((px, px), Image.Resampling.LANCZOS), dirs["ios"] / fname)
    save_optimized_png(
        render_brand_symbol_bitmap(pr, sr, ar, size=1024, bg_rgb=dark_bg, corner_radius_ratio=0.0),
        dirs["ios"] / "app-store-icon.png",
    )

    for px in (256, 512):
        save_optimized_png(symbol_master.resize((px, px), Image.Resampling.LANCZOS), dirs["desktop"] / f"app-icon-{px}.png")

    # 4. Aspect-ratio-native banners, social, email, splash, store
    desktop_banner = compose_aspect_banner(spec, cutout, width=1920, height=1080, dark_theme=True)
    tablet_banner = compose_aspect_banner(spec, cutout, width=1280, height=720, dark_theme=True)
    mobile_banner = compose_aspect_banner(spec, cutout, width=1080, height=1350, dark_theme=True)
    ultrawide_banner = compose_aspect_banner(spec, cutout, width=2560, height=1080, dark_theme=False)
    og_banner = compose_aspect_banner(spec, cutout, width=1200, height=630, dark_theme=True)

    hero_desktop_path = save_optimized_webp(desktop_banner, dirs["banners"] / "hero-banner-desktop.webp", max_bytes=budgets.heroBannerWebp)
    save_optimized_webp(tablet_banner, dirs["banners"] / "hero-banner-tablet.webp", max_bytes=budgets.heroBannerWebp)
    save_optimized_webp(mobile_banner, dirs["banners"] / "hero-banner-mobile.webp", max_bytes=budgets.mobileHeroBannerWebp)
    save_optimized_webp(ultrawide_banner, dirs["banners"] / "hero-banner-ultrawide.webp", max_bytes=budgets.heroBannerWebp)
    save_optimized_png(og_banner, dirs["banners"] / "og-banner.png")

    save_optimized_webp(compose_aspect_banner(spec, cutout, width=1584, height=396, dark_theme=True), dirs["social"] / "linkedin-banner.webp", max_bytes=budgets.heroBannerWebp)
    save_optimized_webp(compose_aspect_banner(spec, cutout, width=1500, height=500, dark_theme=True), dirs["social"] / "twitter-header.webp", max_bytes=budgets.heroBannerWebp)
    save_optimized_webp(compose_aspect_banner(spec, cutout, width=2048, height=1152, dark_theme=True), dirs["social"] / "youtube-banner.webp", max_bytes=budgets.heroBannerWebp)
    save_optimized_png(compose_aspect_banner(spec, cutout, width=1280, height=640, dark_theme=True), dirs["social"] / "github-social-preview.png")
    save_optimized_png(symbol_master.resize((400, 400), Image.Resampling.LANCZOS), dirs["social"] / "profile-avatar.png")

    save_optimized_png(compose_aspect_banner(spec, cutout, width=1200, height=360, dark_theme=False), dirs["email"] / "email-header.png")
    save_optimized_png(cutout.resize((320, max(64, int(320 * cutout.height / max(1, cutout.width)))), Image.Resampling.LANCZOS), dirs["email"] / "email-signature-logo.png")

    save_optimized_png(compose_aspect_banner(spec, cutout, width=1080, height=1920, dark_theme=True), dirs["splash"] / "splash-portrait.png")
    save_optimized_png(compose_aspect_banner(spec, cutout, width=1920, height=1080, dark_theme=True), dirs["splash"] / "splash-landscape.png")
    save_optimized_png(compose_aspect_banner(spec, cutout, width=1024, height=500, dark_theme=True), dirs["store"] / "store-feature-graphic.png")

    # 5. Illustrations, Patterns, Certificates, Animations, Licenses
    illus = compose_geometric_illustration(spec)
    save_optimized_png(illus, dirs["illustrations"] / "brand-system-diagram.png")
    patterns = build_svg_patterns(spec)
    _write_svg_set(patterns, dirs["patterns"])
    write_text_atomic(dirs["illustrations"] / "brand-system-diagram.svg", patterns["pattern-geometric.svg"])
    write_text_atomic(dirs["illustrations"] / "modular-grid-illustration.svg", patterns["pattern-grid.svg"])

    certs = build_certificates_and_seals(spec)
    _write_svg_set(certs, dirs["certificates"])

    anim_info = write_lottie_and_dotlottie_assets(spec, dirs["animations"], src_dirs["animation_source"])

    write_text_atomic(
        dirs["licenses"] / "ASSET-LICENSE.txt",
        f"{spec.brand_name} Digital Brand Assets\n"
        f"Brand Steward: {spec.developer_or_parent or spec.brand_name}\n"
        f"Generated by OriginSpark-MCP v1.0.0 (Hazer Tec.)\n"
        f"Generated At: {datetime.now(UTC).isoformat()}\n",
    )
    write_text_atomic(
        dirs["licenses"] / "FONT-LICENSES.txt",
        f"{spec.typography.font_license_note}\n"
        f"Display: {spec.typography.display_family}\n"
        f"Body: {spec.typography.body_family}\n"
        f"Mono: {spec.typography.mono_family}\n",
    )

    # 6. Design tokens, typography, colours, guidelines PDF, and contact sheets
    design_tokens = _build_design_tokens(spec)
    write_json_atomic(dirs["guidelines"] / "design-tokens.json", design_tokens)
    write_json_atomic(dirs["guidelines"] / "typography.json", spec.typography.model_dump())
    write_json_atomic(dirs["guidelines"] / "colours.json", spec.palette.model_dump())

    guidelines_pdf = generate_brand_guidelines_pdf(
        spec,
        raster_logos["logo_primary_png"],
        hero_desktop_path,
        dirs["guidelines"] / "brand-guidelines.pdf",
    )

    build_contact_sheet(
        [
            ("logo-primary", raster_logos["logo_primary_png"]),
            ("logo-transparent", raster_logos["logo_transparent_png"]),
            ("favicon-48", dirs["icons"] / "favicon-48.png"),
            ("apple-touch", dirs["icons"] / "apple-touch-icon.png"),
            ("icon-192", dirs["icons"] / "icon-192.png"),
            ("icon-maskable", dirs["icons"] / "icon-maskable-192.png"),
            ("play-store", dirs["android"] / "play-store-icon.png"),
            ("app-store", dirs["ios"] / "app-store-icon.png"),
        ],
        src_dirs["previews"] / "logos-and-icons-contact-sheet.png",
        title=f"{spec.brand_name} — Logos & Icons QA Contact Sheet",
    )
    build_contact_sheet(
        [
            ("hero-desktop", dirs["banners"] / "hero-banner-desktop.webp"),
            ("hero-tablet", dirs["banners"] / "hero-banner-tablet.webp"),
            ("hero-mobile", dirs["banners"] / "hero-banner-mobile.webp"),
            ("og-banner", dirs["banners"] / "og-banner.png"),
            ("linkedin", dirs["social"] / "linkedin-banner.webp"),
            ("github-preview", dirs["social"] / "github-social-preview.png"),
            ("email-header", dirs["email"] / "email-header.png"),
            ("store-feature", dirs["store"] / "store-feature-graphic.png"),
        ],
        src_dirs["previews"] / "banners-contact-sheet.png",
        title=f"{spec.brand_name} — Banners & Applications QA Contact Sheet",
        cols=2,
        tile_w=540,
        tile_h=320,
    )

    # 7. Asset manifest
    manifest_entries: list[dict[str, Any]] = []
    for file_path in sorted(pub.rglob("*")):
        if file_path.is_file():
            manifest_entries.append(
                {
                    "path": file_path.relative_to(pub).as_posix(),
                    "size_bytes": file_path.stat().st_size,
                    "sha256": sha256_file(file_path),
                }
            )

    manifest = {
        "schemaVersion": "1.0.0",
        "brand": spec.brand_name,
        "generatedAt": datetime.now(UTC).isoformat(),
        "generator": "OriginSpark-MCP/1.0.0",
        "totalPublicFiles": len(manifest_entries),
        "disclosures": [*spec.limitations, *raster_logos["disclosures"], *anim_info["unsupported_proprietary_exporters"]],
        "files": manifest_entries,
    }
    write_json_atomic(dirs["guidelines"] / "asset-manifest.json", manifest)

    zip_info: dict[str, Any] | None = None
    if create_zip:
        slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in spec.brand_name).strip("-") or "brand"
        zip_path = job_root / f"{slug}-complete-brand-assets.zip"
        zip_info = package_brand_deliverables(job_root, zip_path)

    return {
        "job_id": job_root.name,
        "job_root": str(job_root),
        "public_brand_dir": str(pub),
        "brand_source_dir": str(src_root),
        "guidelines_pdf": str(guidelines_pdf),
        "asset_manifest": str(dirs["guidelines"] / "asset-manifest.json"),
        "total_public_files": len(manifest_entries),
        "spec": spec.model_dump(),
        "zip_archive": zip_info,
        "disclosures": manifest["disclosures"],
    }


def package_brand_deliverables(
    workspace_dir: str | Path,
    zip_path: str | Path,
) -> dict[str, Any]:
    """Package ``public/`` and ``brand-source/`` deliverables into a verified ZIP archive."""
    ws = Path(workspace_dir).resolve()
    sources = [p for p in (ws / "public", ws / "brand-source") if p.exists()]
    if not sources:
        sources = [ws]
    return create_safe_zip(sources, Path(zip_path).resolve(), base_root=ws)
