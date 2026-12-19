"""Web project context and selective multi-stage web specialist orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from originspark_mcp.orchestrator.registry import discover_skills


class WebProjectContext(BaseModel):
    """Structured project context preserving real constraints across web specialists."""

    project_name: str
    business_outcomes: list[str] = Field(default_factory=list)
    current_stack: list[str] = Field(default_factory=list)
    route_inventory: list[str] = Field(default_factory=list)
    target_users: str | None = None
    brand_manifest_path: str | None = None
    deployment_target: str | None = None
    accessibility_target: str = "WCAG 2.2 AA"
    security_scope: str = "standard-web"
    required_capabilities: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


_WEB_CAPABILITY_STAGES: list[tuple[int, str, str, tuple[str, ...], list[str]]] = [
    (1, "Web Architecture & Stack", "web-architecture", ("architecture", "system", "stack", "monorepo", "refactor", "legacy", "dependency"), ["web-architect", "solution-architect", "stack-strategist", "project-architect"]),
    (2, "Frontend & UI/UX", "frontend-uiux", ("frontend", "ui", "ux", "responsive", "mobile", "component", "layout", "a11y", "navigation"), ["frontend-engineer", "ui-architect", "ux-architect", "responsive-engineer", "accessibility-engineer"]),
    (3, "Backend & APIs", "backend-api", ("backend", "api", "database", "auth", "realtime", "serverless", "webhook", "queue", "fullstack"), ["backend-engineer", "api-architect", "database-architect", "authentication-engineer", "authorization-engineer"]),
    (4, "Website Features & Business Systems", "website-features", ("admin", "dashboard", "cms", "ecommerce", "payment", "subscription", "notification", "upload", "search", "analytics"), ["admin-panel-engineer", "dashboard-engineer", "cms-engineer", "ecommerce-engineer", "payment-engineer", "search-engineer"]),
    (5, "AI-Powered Web", "ai-web", ("ai", "llm", "agent", "chatbot", "rag", "recommendation", "automation", "semantic", "multimodal", "mcp"), ["ai-web-engineer", "agent-integration", "rag-engineer", "mcp-integration"]),
    (6, "Motion & Visual Engineering", "motion-visual", ("motion", "gsap", "scroll", "microinteraction", "lottie", "rive", "webgl", "three", "svg"), ["motion-engineer", "lottie-integration", "svg-engineer", "visual-performance"]),
    (7, "Performance & Optimization", "web-performance", ("performance", "vitals", "lcp", "inp", "cls", "bundle", "image", "font", "cache", "latency"), ["performance-architect", "core-web-vitals", "bundle-optimizer", "image-optimizer", "cache-architect"]),
    (8, "Security & Privacy", "web-security", ("security", "privacy", "secrets", "session", "csrf", "xss", "input", "payment", "dependency", "rate"), ["security-architect", "security-auditor", "privacy-engineer", "secrets-manager", "input-security"]),
    (9, "Testing & Remediation", "web-testing", ("test", "qa", "browser", "playwright", "regression", "load", "root cause", "bug", "a11y"), ["web-test-architect", "functional-testing", "api-testing", "accessibility-testing", "issue-resolution"]),
    (10, "Deployment & Maintenance", "deployment-maintenance", ("deploy", "cloud", "docker", "ci", "cd", "domain", "dns", "cdn", "observability", "backup", "scale"), ["deployment-engineer", "docker-engineer", "cicd-engineer", "observability-engineer"]),
    (11, "Specialized & Release Gate", "specialized-web", ("pwa", "offline", "i18n", "multilingual", "edtech", "lms", "certificate", "workspace", "form", "flag", "stream", "design-to-code", "readiness"), ["design-to-code", "web-originality-audit", "production-readiness"]),
]


def _match_web_stages(context: WebProjectContext, request_summary: str) -> set[str]:
    joined = " ".join(
        [
            request_summary,
            " ".join(context.required_capabilities),
            " ".join(context.business_outcomes),
            " ".join(context.current_stack),
        ]
    ).lower()

    if any(k in joined for k in ("full", "complete", "end-to-end", "all", "platform")):
        return {cat for _, _, cat, _, _ in _WEB_CAPABILITY_STAGES}

    matched: set[str] = {"web-security", "web-testing", "specialized-web"}
    for _, _, cat, keywords, _ in _WEB_CAPABILITY_STAGES:
        if any(kw in joined for kw in keywords):
            matched.add(cat)
    if len(matched) == 3:
        matched.update({"web-architecture", "frontend-uiux", "backend-api", "web-performance"})
    return matched


def recommend_web_specialists(
    context: WebProjectContext,
    *,
    request_summary: str = "",
    skills_dir: Path | None = None,
) -> dict[str, Any]:
    """Select relevant web specialists from the 115-skill web library for ``context``."""
    available = {s["id"]: s for s in discover_skills(skills_dir, category="web")}
    matched_cats = _match_web_stages(context, request_summary)
    joined = f"{request_summary} {' '.join(context.required_capabilities)}".lower()

    recommended: list[dict[str, Any]] = []
    seen: set[str] = set()
    for _, _, cat, _, defaults in _WEB_CAPABILITY_STAGES:
        if cat not in matched_cats:
            continue
        # Prioritize exact keyword/trigger matches inside the matched category
        cat_skills = [s for s in available.values() if s["category"] == cat]
        specific = [
            s
            for s in cat_skills
            if any(tok in joined for tok in [s["id"].replace("-", " "), *(str(t).lower() for t in s.get("triggers", []))])
        ]
        chosen = specific or [available[d] for d in defaults if d in available]
        for s in chosen:
            if s["id"] not in seen:
                seen.add(s["id"])
                recommended.append(
                    {
                        "id": s["id"],
                        "category": s["category"],
                        "summary": s["summary"],
                        "instruction_uri": f"originspark://skills/{s['id']}/instructions",
                    }
                )

    return {
        "project_name": context.project_name,
        "matched_categories": sorted(matched_cats),
        "recommended_count": len(recommended),
        "specialists": recommended,
        "guardrails": [
            "Use only available and authorized tools; verify changing framework behavior in official docs.",
            f"Preserve approved brand assets ({context.brand_manifest_path or 'when provided'}) and {context.accessibility_target} accessibility.",
            "Report actual observed results, commands executed, limitations, and untested work.",
        ],
    }


def plan_web_workflow(
    context: WebProjectContext,
    *,
    request_summary: str = "",
    skills_dir: Path | None = None,
) -> dict[str, Any]:
    """Assemble an ordered multi-stage web engineering workflow without activating unrelated specialists."""
    rec = recommend_web_specialists(context, request_summary=request_summary, skills_dir=skills_dir)
    by_cat: dict[str, list[str]] = {}
    for item in rec["specialists"]:
        by_cat.setdefault(item["category"], []).append(item["id"])

    stages: list[dict[str, Any]] = []
    for stage_num, stage_name, cat, _, _ in _WEB_CAPABILITY_STAGES:
        ids = by_cat.get(cat, [])
        if not ids:
            continue
        stages.append(
            {
                "stage": stage_num,
                "name": stage_name,
                "category": cat,
                "skills": ids,
                "instruction_uris": [f"originspark://skills/{sid}/instructions" for sid in ids],
            }
        )

    return {
        "project_name": context.project_name,
        "total_stages": len(stages),
        "activated_skill_count": rec["recommended_count"],
        "stages": stages,
        "project_context": context.model_dump(),
    }
