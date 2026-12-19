"""Verification tests for the 115 web specialist skills and selective web orchestration."""

from __future__ import annotations

from originspark_mcp.orchestrator.registry import (
    discover_skills,
    get_skill_instructions,
    list_skill_categories,
    search_skills,
    validate_skill,
)
from originspark_mcp.orchestrator.web_context import (
    WebProjectContext,
    plan_web_workflow,
    recommend_web_specialists,
)

EXPECTED_WEB_COUNTS = {
    "web-architecture": 10,
    "frontend-uiux": 10,
    "backend-api": 10,
    "website-features": 10,
    "ai-web": 10,
    "motion-visual": 10,
    "web-performance": 10,
    "web-security": 10,
    "web-testing": 10,
    "deployment-maintenance": 10,
    "specialized-web": 15,
}


def test_all_115_web_skills_valid_and_unique() -> None:
    web_skills = discover_skills(category="web")
    assert len(web_skills) == 115

    counts: dict[str, int] = {}
    protocols: set[str] = set()
    for skill in web_skills:
        cat = str(skill["category"])
        counts[cat] = counts.get(cat, 0) + 1
        report = validate_skill(skill["id"])
        assert report["valid"] is True, f"Invalid web skill {skill['id']}: {report['errors']}"
        prompt = get_skill_instructions(skill["id"])
        assert "## Specialist Execution Protocol" in prompt
        proto = prompt.split("## Specialist Execution Protocol", 1)[1].split("## Deliverables", 1)[0].strip()
        protocols.add(proto)

    assert counts == EXPECTED_WEB_COUNTS
    assert len(protocols) == 115

    web_cats = {c["category"]: c["count"] for c in list_skill_categories() if c["domain"] == "web"}
    assert web_cats == EXPECTED_WEB_COUNTS


def test_web_search_and_selective_orchestration() -> None:
    hits = search_skills("Core Web Vitals", category="web", limit=5)
    assert any(h["id"] == "core-web-vitals" for h in hits)

    ctx = WebProjectContext(
        project_name="OriginSpark Portal",
        business_outcomes=["Fast accessible SaaS docs and brand kit portal"],
        current_stack=["Python", "Starlette", "React"],
        required_capabilities=["core web vitals", "svg", "mcp", "docker"],
    )
    rec = recommend_web_specialists(ctx, request_summary="optimize Core Web Vitals, SVG delivery, and Docker deployment")
    ids = {s["id"] for s in rec["specialists"]}
    assert "core-web-vitals" in ids
    assert "svg-engineer" in ids
    assert "docker-engineer" in ids
    assert "production-readiness" in ids

    workflow = plan_web_workflow(ctx, request_summary="core web vitals and docker")
    assert workflow["total_stages"] >= 4
    assert workflow["activated_skill_count"] < 35
