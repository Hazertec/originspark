"""Independent brand output QA verification and plugin security auditing."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from originspark_mcp.configuration.settings import BudgetSettings, find_repo_root, get_settings
from originspark_mcp.security.guardrails import (
    detect_file_signature,
    is_svg_pure_and_safe,
)
from originspark_mcp.validation.validators import (
    check_byte_budget,
    contrast_ratio,
    normalize_hex_color,
    verify_dotlottie,
    verify_json_file,
    verify_lottie_data,
    verify_raster_image,
)

_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("GitHub PAT", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key PEM", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

_FORBIDDEN_SCOPE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("claude-mem", re.compile(r"claude[-_ ]mem", re.IGNORECASE)),
    ("jeffallan", re.compile(r"jeffallan", re.IGNORECASE)),
]


def _budget_for_file(rel_posix: str, budgets: BudgetSettings) -> tuple[str, int] | None:
    name = Path(rel_posix).name.lower()
    if name == "logo-symbol.svg":
        return "svgSymbol", budgets.svgSymbol
    if name in {"logo-horizontal.svg", "logo-primary.svg"}:
        return "svgHorizontalLogo", budgets.svgHorizontalLogo
    if name == "favicon.svg":
        return "svgFavicon", budgets.svgFavicon
    if name == "hero-banner-mobile.webp":
        return "mobileHeroBannerWebp", budgets.mobileHeroBannerWebp
    if name.endswith(".webp") and ("banner" in name or "header" in name):
        return "heroBannerWebp", budgets.heroBannerWebp
    if name.endswith(".lottie"):
        return "dotLottie", budgets.dotLottie
    if name.endswith(".json") and "animations/" in rel_posix:
        return "lottieJson", budgets.lottieJson
    if name == "og-banner.png":
        return "ogBannerPng", budgets.ogBannerPng
    if name == "brand-guidelines.pdf":
        return "guidelinesPdf", budgets.guidelinesPdf
    return None


def validate_brand_outputs(
    brand_dir: str | Path,
    *,
    budgets: BudgetSettings | None = None,
    wcag_min_aa: float = 4.5,
) -> dict[str, Any]:
    """Independently verify every generated brand asset for integrity, purity, budgets, and contrast."""
    root = Path(brand_dir).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Brand output directory does not exist: {root}")

    active_budgets = budgets or get_settings().budgets
    files = sorted(p for p in root.rglob("*") if p.is_file())

    issues: list[dict[str, str]] = []
    budget_checks: list[dict[str, Any]] = []
    contrast_checks: list[dict[str, Any]] = []
    passed_files = 0
    failed_files = 0

    for fpath in files:
        rel = fpath.relative_to(root).as_posix()
        ext = fpath.suffix.lower()
        file_failed = False

        # 1. Magic-byte / structural signature verification
        if ext in {".png", ".jpg", ".jpeg", ".webp", ".avif", ".ico", ".icns", ".pdf", ".svg", ".json", ".zip", ".lottie"}:
            sig = detect_file_signature(fpath)
            expected_sig = {
                ".png": "png",
                ".jpg": "jpeg",
                ".jpeg": "jpeg",
                ".webp": "webp",
                ".avif": "avif",
                ".ico": "ico",
                ".icns": "icns",
                ".pdf": "pdf",
                ".svg": "svg",
                ".json": "json",
                ".zip": "zip",
                ".lottie": "zip",
            }[ext]
            if sig != expected_sig:
                issues.append({"file": rel, "check": "signature", "message": f"Expected '{expected_sig}', got '{sig}'."})
                file_failed = True

        # 2. Format-specific deep inspection
        if ext == ".svg":
            svg_text = fpath.read_text(encoding="utf-8", errors="replace")
            pure, svg_issues = is_svg_pure_and_safe(svg_text, allow_raster_image=False)
            if not pure:
                for msg in svg_issues:
                    issues.append({"file": rel, "check": "svg_purity", "message": msg})
                file_failed = True
        elif ext in {".png", ".jpg", ".jpeg", ".webp", ".avif", ".ico", ".icns"}:
            try:
                info = verify_raster_image(fpath)
                if info["width"] <= 0 or info["height"] <= 0:
                    issues.append({"file": rel, "check": "dimensions", "message": "Image has non-positive dimensions."})
                    file_failed = True
            except Exception as exc:
                issues.append({"file": rel, "check": "raster_decode", "message": str(exc)})
                file_failed = True
        elif ext == ".lottie":
            try:
                verify_dotlottie(fpath)
            except Exception as exc:
                issues.append({"file": rel, "check": "dotlottie", "message": str(exc)})
                file_failed = True
        elif ext == ".json":
            try:
                payload = verify_json_file(fpath)
                if "animations/" in rel or rel.endswith(".lottie.json"):
                    verify_lottie_data(payload)
            except Exception as exc:
                issues.append({"file": rel, "check": "json", "message": str(exc)})
                file_failed = True

        # 3. Byte-budget enforcement
        budget_entry = _budget_for_file(rel, active_budgets)
        if budget_entry is not None:
            budget_key, max_bytes = budget_entry
            within, actual_bytes = check_byte_budget(fpath, max_bytes)
            budget_checks.append(
                {
                    "file": rel,
                    "budget": budget_key,
                    "actual_bytes": actual_bytes,
                    "max_bytes": max_bytes,
                    "passed": within,
                }
            )
            if not within:
                issues.append(
                    {
                        "file": rel,
                        "check": "byte_budget",
                        "message": f"{budget_key} exceeded budget ({actual_bytes} > {max_bytes} bytes).",
                    }
                )
                file_failed = True

        if file_failed:
            failed_files += 1
        else:
            passed_files += 1

    # 4. WCAG contrast verification on colours.json if present
    colours_candidates = list(root.rglob("colours.json"))
    for cpath in colours_candidates:
        try:
            palette = json.loads(cpath.read_text(encoding="utf-8"))
            for fg_key, bg_key in (("text_light", "surface_light"), ("text_dark", "surface_dark")):
                if fg_key in palette and bg_key in palette:
                    fg = normalize_hex_color(palette[fg_key])
                    bg = normalize_hex_color(palette[bg_key])
                    ratio = contrast_ratio(fg, bg)
                    ok = ratio >= wcag_min_aa
                    contrast_checks.append(
                        {"pair": f"{fg_key}/{bg_key}", "fg": fg, "bg": bg, "ratio": ratio, "min_aa": wcag_min_aa, "passed": ok}
                    )
                    if not ok:
                        issues.append(
                            {
                                "file": cpath.relative_to(root).as_posix(),
                                "check": "wcag_contrast",
                                "message": f"{fg_key} ({fg}) on {bg_key} ({bg}) ratio {ratio}:1 < {wcag_min_aa}:1.",
                            }
                        )
        except Exception as exc:
            issues.append({"file": cpath.relative_to(root).as_posix(), "check": "colours_json", "message": str(exc)})

    return {
        "brand_dir": str(root),
        "passed": len(issues) == 0 and len(files) > 0,
        "total_files": len(files),
        "passed_files": passed_files,
        "failed_files": failed_files,
        "issues": issues,
        "budget_checks": budget_checks,
        "contrast_checks": contrast_checks,
    }


def audit_plugin_security(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Audit plugin source, config, and skills for secrets, unsafe SVGs, and invalid JSON."""
    root = Path(repo_root).expanduser().resolve() if repo_root else find_repo_root()
    scan_roots = [root / "src", root / "config", root / "skills"]
    findings: list[dict[str, str]] = []
    scanned_files = 0

    for base in scan_roots:
        if not base.exists():
            continue
        for fpath in sorted(base.rglob("*")):
            if not fpath.is_file():
                continue
            if "__pycache__" in fpath.parts or ".pytest_cache" in fpath.parts:
                continue
            scanned_files += 1
            rel = fpath.relative_to(root).as_posix()
            ext = fpath.suffix.lower()

            if ext in {".py", ".json", ".md", ".svg", ".js", ".mjs", ".toml", ".yaml", ".yml"}:
                text = fpath.read_text(encoding="utf-8", errors="replace")
                for label, pattern in _SECRET_PATTERNS:
                    if pattern.search(text):
                        findings.append({"file": rel, "severity": "high", "check": "hardcoded_secret", "message": f"Matched {label}"})

                # Check scope exclusions in config & skills docs
                if base.name in {"config", "skills"} and ext in {".md", ".json"}:
                    for label, pattern in _FORBIDDEN_SCOPE_PATTERNS:
                        if pattern.search(text):
                            findings.append({"file": rel, "severity": "medium", "check": "scope_policy", "message": f"Unexpected reference to {label}"})

            if ext == ".svg":
                svg_text = fpath.read_text(encoding="utf-8", errors="replace")
                safe, svg_issues = is_svg_pure_and_safe(svg_text, allow_raster_image=False)
                if not safe:
                    for msg in svg_issues:
                        findings.append({"file": rel, "severity": "high", "check": "unsafe_svg", "message": msg})

            if ext == ".json":
                try:
                    json.loads(fpath.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    findings.append({"file": rel, "severity": "high", "check": "invalid_json", "message": str(exc)})

    return {
        "repo_root": str(root),
        "passed": len(findings) == 0,
        "scanned_files": scanned_files,
        "findings": findings,
    }
