"""Verification tests for the 150 branding skills, BrandContext, orchestration, and governance."""

from __future__ import annotations

import time
from pathlib import Path

from originspark_mcp.configuration.settings import find_repo_root
from originspark_mcp.orchestrator.brand_context import (
    create_brand_brief,
    plan_brand_workflow,
    recommend_strategy,
)
from originspark_mcp.orchestrator.registry import (
    discover_skills,
    get_skill_instructions,
    list_skill_categories,
    search_skills,
    validate_skill,
)
from originspark_mcp.services.brand_governance import (
    audit_brand_consistency_outputs,
    evaluate_brand_quality_gate,
    generate_verified_asset_manifest,
    validate_brand_identity_context,
)
from originspark_mcp.services.brand_studio import execute_brand_pipeline

EXPECTED_CATEGORY_COUNTS = {
    "strategy": 15,
    "naming-identity": 10,
    "logo-graphic-design": 15,
    "design-systems": 10,
    "web-app-branding": 15,
    "motion-3d": 10,
    "content-communication": 10,
    "brand-discovery": 15,
    "digital-marketing": 10,
    "industry-branding": 10,
    "asset-production": 10,
    "growth-reputation": 10,
    "quality-governance": 10,
}


def test_all_150_branding_skills_valid_and_unique() -> None:
    branding = discover_skills(category="branding")
    assert len(branding) == 150

    counts: dict[str, int] = {}
    methodology_bodies: set[str] = set()
    for skill in branding:
        cat = str(skill["category"])
        counts[cat] = counts.get(cat, 0) + 1
        report = validate_skill(skill["id"])
        assert report["valid"] is True, f"Invalid skill {skill['id']}: {report['errors']}"
        prompt = get_skill_instructions(skill["id"])
        assert "## Specialist Methodology & Decision Criteria" in prompt
        meth_section = prompt.split("## Specialist Methodology & Decision Criteria", 1)[1].split("## Execution Workflow", 1)[0].strip()
        methodology_bodies.add(meth_section)

    assert counts == EXPECTED_CATEGORY_COUNTS
    # Ensure every single one of the 150 skills has its own non-duplicated methodology
    assert len(methodology_bodies) == 150

    cat_summary = {c["category"]: c["count"] for c in list_skill_categories() if c["domain"] == "branding"}
    assert cat_summary == EXPECTED_CATEGORY_COUNTS


def test_brand_context_and_selective_orchestration() -> None:
    ctx = create_brand_brief(
        "EduPulse",
        industry="EdTech",
        target_audience="High school STEM students and educators",
        audience_age_groups=["14-18", "educators"],
        colour_identity=["#1A365D", "#0D9488"],
        required_deliverables=["logo", "design tokens", "brand guidelines"],
    )
    val = validate_brand_identity_context(ctx)
    assert val["valid"] is True

    # Rejects generic AI marketing clichés
    bad_ctx = create_brand_brief(
        "HypeCo",
        tagline="Unlock your potential and revolutionize your experience today",
    )
    bad_val = validate_brand_identity_context(bad_ctx)
    assert bad_val["valid"] is False

    strategy = recommend_strategy(ctx, request_summary="logo and design tokens")
    assert strategy["industry_specialist"] == "edtech-branding"
    spec_ids = {s["id"] for s in strategy["recommended_specialists"]}
    assert "logo-studio" in spec_ids
    assert "colour-architect" in spec_ids
    # Must NOT activate unrelated specialists like gaming-branding or luxury-branding
    assert "gaming-branding" not in spec_ids
    assert "luxury-branding" not in spec_ids

    workflow = plan_brand_workflow(ctx, request_summary="logo and guidelines")
    assert workflow["total_stages"] >= 3
    assert workflow["activated_skill_count"] < 40


def test_governance_manifest_consistency_and_quality_gate(tmp_path: Path) -> None:
    repo = find_repo_root()
    sample = repo / "brand-source" / "original" / "originspark-sample-logo.jpg"
    res = execute_brand_pipeline(
        sample,
        output_dir=tmp_path,
        brand_name="OriginSpark",
        developer_or_parent="Hazer Tec.",
        existing_colors=["#5C056B", "#5903AF", "#F1075D"],
        input_base_dir=repo,
        job_id="gov-test",
        create_zip=False,
    )
    pub = Path(res["public_brand_dir"])

    manifest = generate_verified_asset_manifest(pub, brand_name="OriginSpark", write_manifest=True)
    assert manifest["totalFiles"] >= 60
    assert Path(manifest["manifest_path"]).is_file()

    consistency = audit_brand_consistency_outputs(pub)
    assert consistency["consistent"] is True, f"Consistency issues: {consistency['issues']}"

    ctx = create_brand_brief(
        "OriginSpark",
        industry="AI Developer Tools",
        target_audience="Developers and designers",
        colour_identity=["#5C056B", "#5903AF", "#F1075D"],
    )
    gate = evaluate_brand_quality_gate(pub, context_data=ctx, repo_root=repo)
    assert gate["passed"] is True
    assert all(v is True for v in gate["acceptance_criteria"].values())


def test_discovery_and_search_latency_under_threshold() -> None:
    t0 = time.perf_counter()
    all_skills = discover_skills()
    t_disc = time.perf_counter() - t0
    assert len(all_skills) == 267
    assert t_disc < 2.5

    t1 = time.perf_counter()
    hits = search_skills("wcag contrast", limit=10)
    t_search = time.perf_counter() - t1
    assert len(hits) >= 1
    assert t_search < 1.5
