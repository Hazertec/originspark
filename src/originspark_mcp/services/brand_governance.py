"""Brand identity validation, manifest generation, consistency auditing, and quality gates."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PIL import Image

from originspark_mcp.configuration.settings import BudgetSettings, find_repo_root, get_settings
from originspark_mcp.orchestrator.brand_context import BrandContext
from originspark_mcp.security.guardrails import detect_file_signature
from originspark_mcp.services.quality_studio import audit_plugin_security, validate_brand_outputs
from originspark_mcp.storage.workspace import sha256_file, write_json_atomic
from originspark_mcp.validation.validators import (
    ValidationError,
    contrast_ratio,
    normalize_hex_color,
)

_GENERIC_PHRASE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bunlock your potential\b", re.IGNORECASE),
    re.compile(r"\brevolutionize your experience\b", re.IGNORECASE),
    re.compile(r"\bin today's fast-paced digital world\b", re.IGNORECASE),
    re.compile(r"\bseamlessly transform\b", re.IGNORECASE),
    re.compile(r"\bembark on a journey\b", re.IGNORECASE),
    re.compile(r"\bcutting-edge solutions\b", re.IGNORECASE),
    re.compile(r"\bgame-changing innovation\b", re.IGNORECASE),
    re.compile(r"\belevate your experience\b", re.IGNORECASE),
]

_HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")


def generate_verified_asset_manifest(
    brand_dir: str | Path,
    *,
    brand_name: str | None = None,
    write_manifest: bool = True,
) -> dict[str, Any]:
    """Scan a generated brand output directory and build a SHA-256 verified manifest."""
    root = Path(brand_dir).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Brand directory does not exist: {root}")

    entries: list[dict[str, Any]] = []
    for fpath in sorted(root.rglob("*")):
        if not fpath.is_file():
            continue
        rel = fpath.relative_to(root).as_posix()
        ext = fpath.suffix.lower()
        sig = detect_file_signature(fpath) if ext in {".png", ".jpg", ".jpeg", ".webp", ".avif", ".ico", ".icns", ".pdf", ".svg", ".json", ".zip", ".lottie"} else ext.lstrip(".")
        width: int | None = None
        height: int | None = None
        if ext in {".png", ".jpg", ".jpeg", ".webp", ".avif", ".ico", ".icns"}:
            try:
                with Image.open(fpath) as im:
                    width, height = im.size
            except OSError:
                width, height = None, None

        entries.append(
            {
                "path": rel,
                "category": rel.split("/")[0] if "/" in rel else "root",
                "detected_format": sig,
                "size_bytes": fpath.stat().st_size,
                "width": width,
                "height": height,
                "sha256": sha256_file(fpath),
            }
        )

    manifest = {
        "schemaVersion": "1.0.0",
        "brand": brand_name or "Verified Brand Suite",
        "generatedAt": datetime.now(UTC).isoformat(),
        "generator": "OriginSpark-MCP/1.0.0",
        "totalFiles": len(entries),
        "files": entries,
    }

    manifest_path: str | None = None
    if write_manifest:
        target = root / "guidelines" / "asset-manifest.json"
        if not (root / "guidelines").is_dir():
            target = root / "asset-manifest.json"
        write_json_atomic(target, manifest)
        manifest_path = str(target)

    return {"manifest_path": manifest_path, **manifest}


def validate_brand_identity_context(context_data: dict[str, Any] | BrandContext) -> dict[str, Any]:
    """Validate a BrandContext / BrandBrief for completeness, hex validity, and anti-generic copy."""
    issues: list[str] = []
    warnings: list[str] = []

    try:
        ctx = context_data if isinstance(context_data, BrandContext) else BrandContext(**context_data)
    except Exception as exc:
        return {"valid": False, "issues": [f"Invalid brand context schema: {exc}"], "warnings": []}

    if not ctx.brand_name.strip():
        issues.append("brand_name cannot be blank.")

    for pat in _GENERIC_PHRASE_PATTERNS:
        for text_field in (ctx.tagline or "", ctx.market_positioning or "", " ".join(ctx.business_objectives)):
            if pat.search(text_field):
                issues.append(f"Generic AI promotional phrase detected: '{pat.pattern}'.")

    normalized_colors: list[str] = []
    for raw_c in ctx.colour_identity:
        try:
            normalized_colors.append(normalize_hex_color(raw_c))
        except ValidationError as exc:
            issues.append(str(exc))

    contrast_pairs: list[dict[str, Any]] = []
    for color_hex in normalized_colors:
        c_light = contrast_ratio(color_hex, "#FFFFFF")
        c_dark = contrast_ratio(color_hex, "#0F1021")
        contrast_pairs.append({"color": color_hex, "on_white": c_light, "on_dark": c_dark})
        if c_light < 3.0 and c_dark < 3.0:
            warnings.append(f"Color {color_hex} has low contrast (<3.0:1) on both #FFFFFF and #0F1021.")

    if not ctx.target_audience:
        warnings.append("target_audience is empty; audience segmentation will remain general.")
    if not ctx.industry:
        warnings.append("industry is empty; industry-specific branding rules will default to general startup.")

    return {
        "valid": len(issues) == 0,
        "brand_name": ctx.brand_name,
        "normalized_colors": normalized_colors,
        "contrast_summary": contrast_pairs,
        "issues": issues,
        "warnings": warnings,
    }


def audit_brand_consistency_outputs(brand_dir: str | Path) -> dict[str, Any]:
    """Audit cross-asset consistency across colours.json, design-tokens.json, typography.json, and SVGs."""
    root = Path(brand_dir).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Brand directory does not exist: {root}")

    issues: list[str] = []
    warnings: list[str] = []

    colours_path = next(root.rglob("colours.json"), None)
    tokens_path = next(root.rglob("design-tokens.json"), None)
    typo_path = next(root.rglob("typography.json"), None)
    manifest_path = next(root.rglob("asset-manifest.json"), None)

    palette_hexes: set[str] = {"#FFFFFF", "#111111"}
    if colours_path is None:
        warnings.append("colours.json not found; skipping palette token cross-check.")
    else:
        palette_data = json.loads(colours_path.read_text(encoding="utf-8"))
        for key in (
            "primary",
            "secondary",
            "accent",
            "dark_neutral",
            "light_neutral",
            "surface_light",
            "surface_dark",
            "text_light",
            "text_dark",
            "border_light",
            "border_dark",
        ):
            val = palette_data.get(key)
            if isinstance(val, str):
                palette_hexes.add(normalize_hex_color(val))

        if tokens_path is not None:
            tokens_data = json.loads(tokens_path.read_text(encoding="utf-8"))
            token_primary = tokens_data.get("color", {}).get("primary", {}).get("$value")
            if token_primary and normalize_hex_color(token_primary) != normalize_hex_color(palette_data["primary"]):
                issues.append(
                    f"Primary color mismatch between colours.json ({palette_data['primary']}) "
                    f"and design-tokens.json ({token_primary})."
                )

    if typo_path is not None and tokens_path is not None:
        typo_data = json.loads(typo_path.read_text(encoding="utf-8"))
        tokens_data = json.loads(tokens_path.read_text(encoding="utf-8"))
        t_disp = tokens_data.get("typography", {}).get("display", {}).get("$value")
        if t_disp and typo_data.get("display_family") and t_disp != typo_data["display_family"]:
            issues.append("Display font family mismatch between typography.json and design-tokens.json.")

    # Verify SVG logo colors belong to the approved brand palette when colours.json exists
    svg_files = sorted(root.rglob("*.svg"))
    if colours_path is not None:
        for svg in svg_files:
            svg_text = svg.read_text(encoding="utf-8", errors="replace")
            found_hexes = {normalize_hex_color(h) for h in _HEX_RE.findall(svg_text)}
            unapproved = sorted(found_hexes - palette_hexes)
            if unapproved:
                warnings.append(
                    f"SVG {svg.relative_to(root).as_posix()} uses extra hex colors outside core tokens: {unapproved}"
                )

    # Verify manifest entries actually exist on disk
    if manifest_path is not None:
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest_data.get("files", []):
            rel = entry.get("path")
            if rel and not (root / rel).is_file():
                issues.append(f"Manifest references missing file: {rel}")

    return {
        "brand_dir": str(root),
        "consistent": len(issues) == 0,
        "svg_count": len(svg_files),
        "issues": issues,
        "warnings": warnings,
    }


def evaluate_brand_quality_gate(
    brand_dir: str | Path,
    *,
    context_data: dict[str, Any] | BrandContext | None = None,
    budgets: BudgetSettings | None = None,
    repo_root: str | Path | None = None,
) -> dict[str, Any]:
    """Run independent end-to-end brand quality verification without fabricated scores."""
    settings = get_settings()
    asset_qa = validate_brand_outputs(
        brand_dir,
        budgets=budgets or settings.budgets,
        wcag_min_aa=settings.quality.wcagMinimumContrastAA,
    )
    consistency = audit_brand_consistency_outputs(brand_dir)
    security_audit = audit_plugin_security(repo_root or find_repo_root())
    identity_check = (
        validate_brand_identity_context(context_data)
        if context_data is not None
        else None
    )

    overall_passed = (
        bool(asset_qa["passed"])
        and bool(consistency["consistent"])
        and bool(security_audit["passed"])
        and (identity_check["valid"] if identity_check is not None else True)
    )

    return {
        "passed": overall_passed,
        "brand_dir": str(Path(brand_dir).resolve()),
        "acceptance_criteria": {
            "asset_integrity_and_budgets": asset_qa["passed"],
            "cross_asset_consistency": consistency["consistent"],
            "plugin_security_clean": security_audit["passed"],
            "brand_identity_context_valid": identity_check["valid"] if identity_check else None,
        },
        "asset_qa": asset_qa,
        "consistency_audit": consistency,
        "identity_validation": identity_check,
        "security_audit": {
            "passed": security_audit["passed"],
            "scanned_files": security_audit["scanned_files"],
            "finding_count": len(security_audit["findings"]),
        },
    }
