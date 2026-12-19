"""Adaptive brand context intelligence and selective 16-stage specialist orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from originspark_mcp.orchestrator.registry import discover_skills
from originspark_mcp.validation.validators import normalize_hex_color


class BrandContext(BaseModel):
    """Shared brand context preserving client specifics across specialist workflows."""

    brand_name: str
    industry: str | None = None
    business_objectives: list[str] = Field(default_factory=list)
    offerings: list[str] = Field(default_factory=list)
    target_audience: str | None = None
    audience_age_groups: list[str] = Field(default_factory=list)
    regional_cultural_preferences: list[str] = Field(default_factory=list)
    existing_visual_assets: list[str] = Field(default_factory=list)
    brand_personality: list[str] = Field(default_factory=list)
    market_positioning: str | None = None
    competitor_references: list[str] = Field(default_factory=list)
    existing_website: str | None = None
    brand_tone: list[str] = Field(default_factory=list)
    typography: dict[str, str] = Field(default_factory=dict)
    colour_identity: list[str] = Field(default_factory=list)
    budget_constraints: str | None = None
    accessibility_requirements: str = "WCAG 2.2 AA"
    required_deliverables: list[str] = Field(default_factory=list)
    developer_or_parent: str | None = None
    tagline: str | None = None
    limitations: list[str] = Field(default_factory=list)

    def model_post_init(self, __context: Any) -> None:
        if self.colour_identity:
            self.colour_identity = [normalize_hex_color(c) for c in self.colour_identity]


_INDUSTRY_SKILL_MAP: dict[str, str] = {
    "edtech": "edtech-branding",
    "education": "edtech-branding",
    "learning": "edtech-branding",
    "ai": "ai-product-branding",
    "ml": "ai-product-branding",
    "llm": "ai-product-branding",
    "saas": "saas-branding",
    "software": "technology-branding",
    "tech": "technology-branding",
    "developer": "open-source-branding",
    "open-source": "open-source-branding",
    "mcp": "open-source-branding",
    "startup": "startup-branding",
    "enterprise": "enterprise-branding",
    "health": "healthcare-branding",
    "medical": "healthcare-branding",
    "game": "gaming-branding",
    "gaming": "gaming-branding",
    "luxury": "luxury-branding",
    "personal": "personal-branding",
    "creator": "creator-branding",
}

_STAGE_BLUEPRINTS: list[tuple[int, str, str, list[str]]] = [
    (1, "Brand Research", "strategy", ["brand-research", "brand-competitor"]),
    (2, "Business & Audience Analysis", "strategy", ["audience-architect", "brand-psychology"]),
    (3, "Brand Positioning", "strategy", ["brand-positioning", "brand-differentiation", "brand-purpose"]),
    (4, "Naming & Verbal Identity", "naming-identity", ["brand-naming", "tagline-studio", "verbal-identity"]),
    (5, "Creative Direction", "logo-graphic-design", ["creative-direction", "brand-personality", "brand-archetype"]),
    (6, "Logo Development", "logo-graphic-design", ["logo-studio", "logo-architect", "logo-system", "logo-vectorization"]),
    (7, "Colour & Typography", "design-systems", ["colour-architect", "colour-accessibility", "typography-studio"]),
    (8, "Design System", "design-systems", ["design-language", "design-tokens", "theme-studio", "visual-hierarchy"]),
    (9, "Website & App Branding", "web-app-branding", ["web-branding", "app-branding", "responsive-branding", "design-originality"]),
    (10, "Brand Content", "content-communication", ["brand-voice", "brand-messaging", "brand-copywriting", "human-content-studio"]),
    (11, "Motion & Interactive", "motion-3d", ["motion-branding", "logo-animation", "lottie-studio", "motion-optimization"]),
    (12, "Asset Production", "asset-production", ["brand-asset-engine", "favicon-studio", "banner-studio", "brand-guidelines"]),
    (13, "SEO, AEO & GEO", "brand-discovery", ["brand-seo", "brand-aeo", "brand-geo", "brand-schema", "brand-entity"]),
    (14, "Organic Growth", "digital-marketing", ["social-branding", "linkedin-branding", "organic-brand-growth"]),
    (15, "Consistency Auditing", "quality-governance", ["brand-auditor", "brand-consistency", "brand-originality"]),
    (16, "Quality Verification", "quality-governance", ["brand-accessibility", "brand-performance", "brand-quality-control"]),
]


def create_brand_brief(
    brand_name: str,
    *,
    industry: str | None = None,
    business_objectives: list[str] | None = None,
    offerings: list[str] | None = None,
    target_audience: str | None = None,
    audience_age_groups: list[str] | None = None,
    regional_cultural_preferences: list[str] | None = None,
    existing_visual_assets: list[str] | None = None,
    brand_personality: list[str] | None = None,
    market_positioning: str | None = None,
    competitor_references: list[str] | None = None,
    existing_website: str | None = None,
    brand_tone: list[str] | None = None,
    typography: dict[str, str] | None = None,
    colour_identity: list[str] | None = None,
    budget_constraints: str | None = None,
    accessibility_requirements: str = "WCAG 2.2 AA",
    required_deliverables: list[str] | None = None,
    developer_or_parent: str | None = None,
    tagline: str | None = None,
) -> BrandContext:
    """Construct a structured, validated ``BrandContext`` brief."""
    return BrandContext(
        brand_name=brand_name.strip(),
        industry=industry,
        business_objectives=business_objectives or [],
        offerings=offerings or [],
        target_audience=target_audience,
        audience_age_groups=audience_age_groups or [],
        regional_cultural_preferences=regional_cultural_preferences or [],
        existing_visual_assets=existing_visual_assets or [],
        brand_personality=brand_personality or [],
        market_positioning=market_positioning,
        competitor_references=competitor_references or [],
        existing_website=existing_website,
        brand_tone=brand_tone or [],
        typography=typography or {},
        colour_identity=colour_identity or [],
        budget_constraints=budget_constraints,
        accessibility_requirements=accessibility_requirements,
        required_deliverables=required_deliverables or [],
        developer_or_parent=developer_or_parent,
        tagline=tagline,
    )


def _select_industry_skill(industry: str | None) -> str | None:
    if not industry:
        return None
    low = industry.lower()
    for key, skill_id in _INDUSTRY_SKILL_MAP.items():
        if key in low:
            return skill_id
    return "startup-branding"


def _requested_scope_tags(context: BrandContext, request_summary: str) -> set[str]:
    joined = " ".join(
        [
            request_summary,
            " ".join(context.required_deliverables),
            " ".join(context.business_objectives),
            context.industry or "",
        ]
    ).lower()

    if any(k in joined for k in ("full", "complete", "end-to-end", "all", "ecosystem")):
        return {
            "strategy",
            "naming",
            "logo",
            "design",
            "web",
            "content",
            "motion",
            "assets",
            "discovery",
            "social",
            "qa",
        }

    tags: set[str] = {"qa"}
    if any(k in joined for k in ("strategy", "position", "competitor", "audience", "research")):
        tags.add("strategy")
    if any(k in joined for k in ("name", "naming", "tagline", "slogan", "domain")):
        tags.add("naming")
    if any(k in joined for k in ("logo", "mark", "symbol", "monogram", "icon", "svg")):
        tags.update({"logo", "assets"})
    if any(k in joined for k in ("color", "colour", "palette", "font", "typography", "token")):
        tags.add("design")
    if any(k in joined for k in ("web", "site", "app", "dashboard", "saas", "ui", "ux")):
        tags.add("web")
    if any(k in joined for k in ("copy", "voice", "story", "content", "editorial")):
        tags.add("content")
    if any(k in joined for k in ("motion", "lottie", "animation", "3d", "rive", "video")):
        tags.add("motion")
    if any(k in joined for k in ("asset", "banner", "favicon", "pdf", "guidelines", "print", "zip")):
        tags.add("assets")
    if any(k in joined for k in ("seo", "aeo", "geo", "search", "schema", "llms")):
        tags.add("discovery")
    if any(k in joined for k in ("social", "linkedin", "instagram", "youtube", "email", "growth")):
        tags.add("social")

    if tags == {"qa"}:
        tags.update({"strategy", "logo", "design", "assets"})
    return tags


def recommend_strategy(
    context: BrandContext,
    *,
    request_summary: str = "",
    skills_dir: Path | None = None,
) -> dict[str, Any]:
    """Recommend positioning guardrails, specialist routing, and executable tools for ``context``."""
    available = {s["id"]: s for s in discover_skills(skills_dir)}
    tags = _requested_scope_tags(context, request_summary)
    industry_skill = _select_industry_skill(context.industry)

    selected_skills: list[str] = []
    if "strategy" in tags:
        selected_skills.extend(["brand-architect", "brand-positioning", "audience-architect", "brand-differentiation"])
    if "naming" in tags and not context.brand_name:
        selected_skills.extend(["brand-naming", "naming-auditor", "tagline-studio"])
    elif "naming" in tags:
        selected_skills.extend(["verbal-identity", "tagline-studio"])
    if "logo" in tags:
        selected_skills.extend(["logo-studio", "logo-architect", "logo-system", "logo-vectorization"])
    if "design" in tags:
        selected_skills.extend(["colour-architect", "colour-accessibility", "typography-studio", "design-tokens"])
    if "web" in tags:
        selected_skills.extend(["web-branding", "responsive-branding", "design-originality"])
    if "content" in tags:
        selected_skills.extend(["brand-voice", "brand-messaging", "human-content-studio"])
    if "motion" in tags:
        selected_skills.extend(["motion-branding", "lottie-studio", "motion-optimization"])
    if "assets" in tags:
        selected_skills.extend(["brand-asset-engine", "banner-studio", "favicon-studio", "brand-guidelines"])
    if "discovery" in tags:
        selected_skills.extend(["brand-seo", "brand-aeo", "brand-geo", "brand-schema"])
    if "social" in tags:
        selected_skills.extend(["social-branding", "linkedin-branding", "organic-brand-growth"])
    if industry_skill:
        selected_skills.append(industry_skill)
    selected_skills.extend(["brand-consistency", "brand-quality-control"])

    # Preserve order and filter to real discovered skills
    deduped: list[dict[str, str]] = []
    seen: set[str] = set()
    for sid in selected_skills:
        if sid in available and sid not in seen:
            seen.add(sid)
            deduped.append(
                {
                    "id": sid,
                    "category": str(available[sid]["category"]),
                    "execution_mode": str(available[sid]["execution_mode"]),
                    "summary": str(available[sid]["summary"]),
                }
            )

    executable_tools = ["validate_brand_identity", "evaluate_brand_quality"]
    if context.existing_visual_assets:
        executable_tools.insert(0, "analyze_brand_assets")
    if tags & {"logo", "design", "assets"} and context.existing_visual_assets:
        executable_tools.append("generate_brand_assets")
        executable_tools.append("audit_brand_consistency")

    return {
        "brand_name": context.brand_name,
        "industry_specialist": industry_skill,
        "scope_tags": sorted(tags),
        "recommended_specialists": deduped,
        "executable_mcp_tools": executable_tools,
        "anti_generic_guardrails": [
            "Preserve approved visual assets as source of truth; do not swap for generic blobs or gradients.",
            f"Enforce {context.accessibility_requirements} contrast across light and dark surfaces.",
            "Distinguish instruction-based specialist skills from executable asset tools honestly.",
        ],
    }


def plan_brand_workflow(
    context: BrandContext,
    *,
    request_summary: str = "",
    skills_dir: Path | None = None,
) -> dict[str, Any]:
    """Build a selective multi-stage brand workflow activating only relevant specialists."""
    available = {s["id"]: s for s in discover_skills(skills_dir)}
    tags = _requested_scope_tags(context, request_summary)
    industry_skill = _select_industry_skill(context.industry)

    category_to_tag = {
        "strategy": "strategy",
        "naming-identity": "naming",
        "logo-graphic-design": "logo",
        "design-systems": "design",
        "web-app-branding": "web",
        "content-communication": "content",
        "motion-3d": "motion",
        "asset-production": "assets",
        "brand-discovery": "discovery",
        "digital-marketing": "social",
        "quality-governance": "qa",
    }

    stages: list[dict[str, Any]] = []
    activated_ids: set[str] = set()
    for stage_num, stage_name, cat, candidate_ids in _STAGE_BLUEPRINTS:
        required_tag = category_to_tag.get(cat, "qa")
        if required_tag not in tags:
            continue
        stage_skills = [sid for sid in candidate_ids if sid in available]
        if stage_num == 3 and industry_skill and industry_skill in available:
            stage_skills.append(industry_skill)
        if not stage_skills:
            continue
        activated_ids.update(stage_skills)
        stages.append(
            {
                "stage": stage_num,
                "name": stage_name,
                "category": cat,
                "skills": stage_skills,
                "instruction_uris": [f"originspark://skills/{sid}/instructions" for sid in stage_skills],
            }
        )

    return {
        "brand_name": context.brand_name,
        "total_stages": len(stages),
        "activated_skill_count": len(activated_ids),
        "stages": stages,
        "brand_context": context.model_dump(),
    }
