"""Tests for the Master Orchestration Engine, Intent Router, Aliases, Source Map, and Guide PDF."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from originspark_mcp.configuration.settings import find_repo_root, get_settings
from originspark_mcp.orchestrator.master_orchestrator import (
    cancel_plan,
    detect_originspark_intent,
    get_assignment,
    get_plan_status,
    parse_universal_brief,
    plan_project,
    record_result,
    review_plan,
    validate_brand_assets_intake,
)
from originspark_mcp.orchestrator.registry import (
    discover_skills,
    get_skill_provenance,
    load_aliases,
    load_source_map,
    resolve_skill_alias,
    resolve_skill_dir,
)
from originspark_mcp.security.guardrails import detect_file_signature
from originspark_mcp.services.quality_studio import validate_brand_outputs


def test_intent_detection_positive_negative_and_quoted() -> None:
    pos1 = detect_originspark_intent("Create using OriginSpark. Build a responsive site with logo.png.")
    assert pos1["activated"] is True
    assert pos1["intent_type"] == "create"

    pos2 = detect_originspark_intent("audit using originspark for accessibility")
    assert pos2["activated"] is True
    assert pos2["intent_type"] == "audit"

    pos_cap = detect_originspark_intent("CREATE USING ORIGINSPARK for our EdTech platform")
    assert pos_cap["activated"] is True

    # Negative directives must not trigger activation
    neg = detect_originspark_intent("Do not create using OriginSpark for this plain script.")
    assert neg["activated"] is False

    # Quoted / documentation references must not accidentally activate
    quoted = detect_originspark_intent('The docs mention "Create using OriginSpark." as an example.')
    assert quoted["activated"] is False

    fenced = detect_originspark_intent("Read this snippet:\n```text\nCreate using OriginSpark.\n```")
    assert fenced["activated"] is False

    plain = detect_originspark_intent("Build a FastAPI CRUD API for inventory management.")
    assert plain["activated"] is False


def test_aliases_source_map_and_upgraded_150_branding_skills() -> None:
    root = find_repo_root()
    aliases = load_aliases(root / "skills")
    src_map = load_source_map(root / "skills")
    skills = discover_skills(root / "skills")

    assert len(skills) == 267
    assert src_map["counts"]["canonical_installed_skills"] == 267
    assert len(src_map["canonical_sources"]) == 267
    assert len(aliases) >= 75

    # Compatibility alias resolution
    assert resolve_skill_alias("logo-design")[0] == "logo-studio"
    assert resolve_skill_alias("brand-architecture")[0] == "brand-architect"
    assert resolve_skill_alias("seo-architecture")[0] == "brand-seo"
    assert resolve_skill_alias("web-testing")[0] == "web-test-architect"
    assert resolve_skill_alias("brand/logo-studio")[0] == "logo-studio"
    assert resolve_skill_dir("logo-design").name == "logo-studio"

    prov = get_skill_provenance("logo-design")
    assert prov["canonical_id"] == "logo-studio"
    assert prov["source_id"] == "brand/logo-studio"
    assert prov["resolved_from_alias"] == "logo-design"


def test_universal_brief_intake_and_asset_confinement(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ORIGINSPARK_WORKSPACE", str(tmp_path))
    get_settings.cache_clear()

    root = find_repo_root()
    logo_dst = tmp_path / "assets" / "logo.png"
    logo_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / "assets" / "brand" / "logo-transparent.png", logo_dst)

    intake = validate_brand_assets_intake(
        [
            {"kind": "path", "ref": "assets/logo.png"},
            {"kind": "path", "ref": "../../etc/passwd"},
            {"kind": "url", "ref": "http://127.0.0.1:8080/internal.png"},
        ],
        workspace_root=tmp_path,
    )
    assert intake["verified_count"] == 1
    assert intake["blocked_count"] == 2
    assert intake["assets"][0]["detected_format"] == "png"
    assert len(intake["assets"][0]["sha256"]) == 64

    worked_prompt = (
        "Create using OriginSpark.\n"
        "Build a responsive website based on my requirements.\n"
        "Brand name: Hazer Education\n"
        "Business: Online AI education courses, masterclasses, and internships\n"
        "Requirements: homepage, course catalog, student portal, certificates, admin\n"
        "Logo: assets/logo.png\n"
        "Banner: missing\n"
        "Tagline: Verified AI Craftsmanship\n"
        "Mode: exhaustive\n"
    )
    parsed = parse_universal_brief(worked_prompt)
    assert parsed.brand.name == "Hazer Education"
    assert parsed.brand.tagline == "Verified AI Craftsmanship"
    assert parsed.brand.logo is not None and parsed.brand.logo.ref == "assets/logo.png"
    assert parsed.brand.banner is None
    assert parsed.orchestration.mode == "exhaustive"
    get_settings.cache_clear()


def test_master_wave_orchestrator_exhaustive_100plus_and_lifecycle(tmp_path: Path) -> None:
    brief = {
        "task": "create",
        "requirements": "Responsive EdTech LMS platform with AI tutor, course catalog, enrollment checkout, admin panel, and certificates.",
        "brand": {"name": "Hazer Education", "tagline": "Applied Engineering Education"},
        "project": {"root": ".", "pages": ["home", "courses", "admin"], "roles": ["student", "instructor", "admin"]},
        "orchestration": {"mode": "exhaustive", "max_parallel_workers": 4, "host": "antigravity"},
    }
    plan = plan_project(brief, workspace_root=tmp_path)
    plan_id = plan["plan_id"]

    # Exhaustive complex multi-role app materializes 100-120 bounded assignments across Waves A-F
    assert 100 <= plan["capacity"]["planned_assignments"] <= 120
    assert plan["capacity"]["total_catalog_skills"] == 267
    assert Path(tmp_path / plan["plan_file"]).is_file()
    assert len(plan["ready_assignments"]) >= 1

    # Lazy assignment handoff returns only the requested assignment + its canonical skill prompt(s)
    first_aid = plan["ready_assignments"][0]
    packet = get_assignment(plan_id, first_aid, workspace_root=tmp_path)
    assert packet["assignment"]["assignment_id"] == first_aid
    assert len(packet["skill_instructions"]) >= 1

    # Focused mode creates far fewer assignments for a narrow task
    focused = plan_project({"task": "brand-only", "requirements": "logo and colours", "orchestration": {"mode": "focused"}}, workspace_root=tmp_path)
    assert focused["capacity"]["planned_assignments"] < 35

    # Honest idempotent recording & duplicate suppression
    evidence_file = tmp_path / "notes.md"
    evidence_file.write_text("# Intake verified\n", encoding="utf-8")

    rec1 = record_result(
        plan_id,
        {
            "assignment_id": first_aid,
            "status": "succeeded",
            "agent_run_id": "subagent-waveA-01",
            "evidence_refs": ["notes.md"],
            "idempotency_key": "idem-001",
        },
        workspace_root=tmp_path,
    )
    assert rec1["duplicate_suppressed"] is False
    assert rec1["verification"] == "host-reported"

    rec_dup = record_result(
        plan_id,
        {
            "assignment_id": first_aid,
            "status": "succeeded",
            "idempotency_key": "idem-001",
        },
        workspace_root=tmp_path,
    )
    assert rec_dup["duplicate_suppressed"] is True

    status = get_plan_status(plan_id, workspace_root=tmp_path)
    assert status["progress"]["succeeded"] == 1
    assert status["progress"]["distinct_host_agent_sessions"] == 1

    rev = review_plan(plan_id, evidence_refs=["notes.md", "nonexistent.png"], workspace_root=tmp_path)
    assert rev["gate_passed"] is False
    assert rev["classification"] == "blocked"
    assert "nonexistent.png" in rev["missing_or_unsafe_evidence"]

    cancelled = cancel_plan(plan_id, reason="Test abort", workspace_root=tmp_path)
    assert cancelled["status"] == "cancelled"
    assert cancelled["cancelled_assignments"] >= 99


def test_complete_analysis_pdf_exists_and_valid() -> None:
    root = find_repo_root()
    pdf_path = root / "docs" / "OriginSpark-MCP-Complete-Analysis-and-Guide.pdf"
    assert pdf_path.is_file()
    assert detect_file_signature(pdf_path) == "pdf"
    assert pdf_path.stat().st_size > 100_000
    src_map = json.loads((root / "config" / "source-map.json").read_text(encoding="utf-8"))
    assert len(src_map["canonical_sources"]) == 267


def test_license_public_brand_qa_and_showcase_html() -> None:
    root = find_repo_root()
    lic = (root / "LICENSE").read_text(encoding="utf-8")
    assert "Copyright (c) 2026 Hazer Tec." in lic

    brand_qa = validate_brand_outputs(root / "public" / "brand")
    assert brand_qa["passed"] is True
    assert brand_qa["total_files"] == 143
    assert brand_qa["failed_files"] == 0

    zip_path = root / "originspark-complete-digital-assets.zip"
    assert zip_path.is_file()
    assert detect_file_signature(zip_path) == "zip"

    showcase = (root / "docs" / "showcase.html").read_text(encoding="utf-8")
    assert "public/brand/logos/logo-transparent.png" in showcase
    assert "Create using OriginSpark." in showcase
    assert "originspark.mcp.hazer.in" in showcase
    assert "ceo@hazer.in" in showcase
