"""Full end-to-end integration test for brand generation and independent QA."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from originspark_mcp.configuration.settings import find_repo_root
from originspark_mcp.security.guardrails import detect_file_signature
from originspark_mcp.services.brand_studio import execute_brand_pipeline
from originspark_mcp.services.quality_studio import audit_plugin_security, validate_brand_outputs


def test_full_brand_pipeline_and_qa(tmp_path: Path) -> None:
    repo = find_repo_root()
    sample_logo = repo / "brand-source" / "original" / "originspark-sample-logo.jpg"
    assert sample_logo.is_file()

    result = execute_brand_pipeline(
        sample_logo,
        output_dir=tmp_path,
        brand_name="OriginSpark",
        developer_or_parent="Hazer Tec.",
        tagline="Universal Brand Identity & Digital Asset Studio",
        industry="AI Developer Tools",
        existing_colors=["#5C056B", "#5903AF", "#F1075D"],
        input_base_dir=repo,
        job_id="integration-job",
        create_zip=True,
    )

    pub = Path(result["public_brand_dir"])
    src = Path(result["brand_source_dir"])

    # Verify required public/brand subdirectories and key assets
    expected_files = [
        pub / "logos" / "logo-primary.svg",
        pub / "logos" / "logo-symbol.svg",
        pub / "logos" / "logo-wordmark.svg",
        pub / "logos" / "logo-horizontal.svg",
        pub / "logos" / "logo-stacked.svg",
        pub / "logos" / "logo-compact.svg",
        pub / "logos" / "logo-light.svg",
        pub / "logos" / "logo-dark.svg",
        pub / "logos" / "logo-white.svg",
        pub / "logos" / "logo-black.svg",
        pub / "logos" / "logo-outline.svg",
        pub / "logos" / "logo-watermark.svg",
        pub / "logos" / "logo-footer.svg",
        pub / "logos" / "logo-admin.svg",
        pub / "logos" / "logo-parent-company.svg",
        pub / "logos" / "logo-primary.png",
        pub / "logos" / "logo-transparent.png",
        pub / "logos" / "logo-primary.webp",
        pub / "logos" / "logo-primary.avif",
        pub / "logos" / "logo-print.pdf",
        pub / "banners" / "hero-banner-desktop.webp",
        pub / "banners" / "hero-banner-mobile.webp",
        pub / "banners" / "og-banner.png",
        pub / "icons" / "favicon.ico",
        pub / "icons" / "favicon.svg",
        pub / "icons" / "apple-touch-icon.png",
        pub / "icons" / "icon-192.png",
        pub / "icons" / "icon-512.png",
        pub / "icons" / "icon-maskable-512.png",
        pub / "app" / "android" / "play-store-icon.png",
        pub / "app" / "android" / "android-adaptive-fg.svg",
        pub / "app" / "ios" / "app-store-icon.png",
        pub / "app" / "desktop" / "app-icon.ico",
        pub / "app" / "desktop" / "app-icon.icns",
        pub / "app" / "splash" / "splash-portrait.png",
        pub / "app" / "store" / "store-feature-graphic.png",
        pub / "animations" / "logo-loading.svg",
        pub / "animations" / "logo-loading.lottie",
        pub / "animations" / "logo-loading.json",
        pub / "illustrations" / "brand-system-diagram.png",
        pub / "patterns" / "pattern-grid.svg",
        pub / "social" / "linkedin-banner.webp",
        pub / "email" / "email-header.png",
        pub / "certificates" / "brand-authenticity-certificate.svg",
        pub / "certificates" / "brand-verification-seal.svg",
        pub / "licenses" / "ASSET-LICENSE.txt",
        pub / "guidelines" / "brand-guidelines.pdf",
        pub / "guidelines" / "asset-manifest.json",
        pub / "guidelines" / "design-tokens.json",
        pub / "guidelines" / "typography.json",
        pub / "guidelines" / "colours.json",
        src / "original" / "originspark-sample-logo.jpg",
        src / "cutouts" / "logo-transparent-cutout.png",
        src / "previews" / "logos-and-icons-contact-sheet.png",
        src / "previews" / "banners-contact-sheet.png",
        src / "print-source" / "logo-print.pdf",
        src / "editable" / "brand-identity-spec.json",
    ]
    for fpath in expected_files:
        assert fpath.is_file(), f"Missing expected generated file: {fpath}"

    # Verify magic bytes on key binaries
    assert detect_file_signature(pub / "icons" / "favicon.ico") == "ico"
    assert detect_file_signature(pub / "app" / "desktop" / "app-icon.icns") == "icns"
    assert detect_file_signature(pub / "logos" / "logo-primary.avif") == "avif"
    assert detect_file_signature(pub / "guidelines" / "brand-guidelines.pdf") == "pdf"

    # Independent Brand QA gate
    qa = validate_brand_outputs(pub)
    assert qa["passed"] is True, f"QA failed: {qa['issues']}"
    assert qa["failed_files"] == 0
    assert qa["total_files"] >= 60
    assert all(b["passed"] for b in qa["budget_checks"])
    assert all(c["passed"] for c in qa["contrast_checks"])

    # Verify ZIP archive integrity
    zip_info = result["zip_archive"]
    assert zip_info is not None
    zip_path = Path(zip_info["zip_path"])
    assert zip_path.is_file()
    assert detect_file_signature(zip_path) == "zip"
    with zipfile.ZipFile(zip_path, "r") as zf:
        assert "public/brand/guidelines/brand-guidelines.pdf" in zf.namelist()
        assert "brand-source/editable/brand-identity-spec.json" in zf.namelist()

    # Verify asset-manifest JSON parses cleanly
    manifest = json.loads((pub / "guidelines" / "asset-manifest.json").read_text(encoding="utf-8"))
    assert manifest["totalPublicFiles"] == len(manifest["files"])

    # Plugin security audit
    audit = audit_plugin_security(repo)
    assert audit["passed"] is True, f"Security audit findings: {audit['findings']}"
