"""Register the 12 core tools + 13 branding ecosystem MCP tools (25 total)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from originspark_mcp import __version__
from originspark_mcp.configuration.settings import get_settings
from originspark_mcp.orchestrator.brand_context import (
    create_brand_brief as create_brand_brief_impl,
)
from originspark_mcp.orchestrator.brand_context import (
    plan_brand_workflow,
    recommend_strategy,
)
from originspark_mcp.orchestrator.master_orchestrator import (
    cancel_plan,
    get_assignment,
    get_plan_status,
    plan_project,
    record_result,
    review_plan,
    validate_brand_assets_intake,
)
from originspark_mcp.orchestrator.registry import (
    JobManager,
    discover_skills,
    get_skill_details,
    get_skill_instructions,
    get_skill_provenance,
    list_skill_categories,
    load_aliases,
    load_source_map,
    resolve_skill_alias,
    search_skills,
)
from originspark_mcp.orchestrator.registry import (
    validate_skill as validate_skill_impl,
)
from originspark_mcp.orchestrator.web_context import (
    WebProjectContext,
    plan_web_workflow,
    recommend_web_specialists,
)
from originspark_mcp.security.guardrails import SecurityError, ensure_safe_path
from originspark_mcp.services.analyzer import analyze_brand_image
from originspark_mcp.services.brand_governance import (
    audit_brand_consistency_outputs,
    evaluate_brand_quality_gate,
    generate_verified_asset_manifest,
    validate_brand_identity_context,
)
from originspark_mcp.services.brand_studio import (
    execute_brand_pipeline,
    package_brand_deliverables,
)
from originspark_mcp.services.quality_studio import (
    audit_plugin_security,
    validate_brand_outputs,
)


def _confined_input(raw_path: str) -> Path:
    """Confine read input paths to workspace_root (or repo_root for built-in samples)."""
    settings = get_settings()
    ws = settings.workspace_root
    repo = settings.repo_root
    try:
        return ensure_safe_path(raw_path, ws, allow_equal=False)
    except SecurityError:
        try:
            return ensure_safe_path(raw_path, repo, allow_equal=False)
        except SecurityError as exc:
            raise ToolError(str(exc)) from exc


def _confined_output(raw_path: str | None, *, default_subdir: str = ".originspark/jobs") -> Path:
    """Confine all write/output paths strictly inside workspace_root."""
    settings = get_settings()
    ws = settings.workspace_root
    try:
        if not raw_path or not raw_path.strip():
            return ensure_safe_path(default_subdir, ws, allow_equal=True)
        return ensure_safe_path(raw_path, ws, allow_equal=True)
    except SecurityError as exc:
        raise ToolError(str(exc)) from exc


def register_tools(server: MCPServer, job_manager: JobManager) -> None:
    """Register all 25 OriginSpark MCP tools on ``server``."""

    # --- Core Skill & Job Tools (7) ---

    @server.tool(name="list_skills")
    def list_skills(category: str | None = None) -> dict[str, Any]:
        """List canonical skills in OriginSpark-MCP, optionally filtered by category or domain."""
        settings = get_settings()
        skills = discover_skills(settings.skills_dir, category=category)
        return {"count": len(skills), "category": category, "skills": skills}

    @server.tool(name="search_skills_tool")
    def search_skills_tool(
        query: str,
        category: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Search OriginSpark brand and QA skills by keyword, category, or trigger."""
        settings = get_settings()
        matches = search_skills(query, settings.skills_dir, category=category, limit=limit)
        return {"query": query, "category": category, "count": len(matches), "skills": matches}

    @server.tool(name="get_skill")
    def get_skill(skill_id: str) -> dict[str, Any]:
        """Return full metadata, file inventory, and instructions length for a skill."""
        settings = get_settings()
        return get_skill_details(skill_id, settings.skills_dir)

    @server.tool(name="get_skill_prompt")
    def get_skill_prompt(skill_id: str) -> dict[str, Any]:
        """Return the canonical SKILL.md specialist instructions for a skill."""
        settings = get_settings()
        content = get_skill_instructions(skill_id, settings.skills_dir)
        return {"skill_id": skill_id, "instructions": content}

    @server.tool(name="validate_skill")
    def validate_skill(skill_id: str) -> dict[str, Any]:
        """Validate a skill directory, metadata.json schema, and structure."""
        settings = get_settings()
        return validate_skill_impl(skill_id, settings.skills_dir)

    @server.tool(name="get_job_status")
    def get_job_status(job_id: str) -> dict[str, Any]:
        """Return execution status and output metadata for a tracked brand job."""
        rec = job_manager.get_job(job_id)
        if rec is None:
            return {"found": False, "job_id": job_id, "error": "Job not found."}
        return {"found": True, **rec.model_dump()}

    @server.tool(name="cancel_job")
    def cancel_job(job_id: str) -> dict[str, Any]:
        """Cancel a pending or running brand generation job."""
        rec = job_manager.cancel_job(job_id)
        if rec is None:
            return {"cancelled": False, "job_id": job_id, "error": "Job not found."}
        return {"cancelled": rec.status == "cancelled", **rec.model_dump()}

    # --- Core Brand & Quality Execution Tools (5) ---

    @server.tool(name="analyze_brand_input")
    def analyze_brand_input(
        source_path: str,
        brand_name: str | None = None,
        developer_or_parent: str | None = None,
        tagline: str | None = None,
        industry: str | None = None,
        audience: str | None = None,
        existing_colors: list[str] | None = None,
        typography_preferences: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Analyze an uploaded reference logo/banner into a verified BrandIdentitySpec."""
        confined = _confined_input(source_path)
        settings = get_settings()
        spec = analyze_brand_image(
            confined,
            brand_name=brand_name,
            developer_or_parent=developer_or_parent,
            tagline=tagline,
            industry=industry,
            audience=audience,
            existing_colors=existing_colors,
            typography_preferences=typography_preferences,
            max_upload_bytes=settings.effective_max_upload_bytes,
        )
        return spec.model_dump()

    @server.tool(name="generate_brand_assets")
    def generate_brand_assets(
        source_path: str,
        output_dir: str | None = None,
        brand_name: str | None = None,
        developer_or_parent: str | None = None,
        tagline: str | None = None,
        industry: str | None = None,
        audience: str | None = None,
        existing_colors: list[str] | None = None,
        typography_preferences: dict[str, str] | None = None,
        create_zip: bool = True,
    ) -> dict[str, Any]:
        """Generate the complete verified public/brand + brand-source asset suite and Guidelines PDF."""
        confined_in = _confined_input(source_path)
        confined_out = _confined_output(output_dir)
        job = job_manager.create_job("generate_brand_assets", workspace=str(confined_out))
        try:
            result = execute_brand_pipeline(
                confined_in,
                output_dir=confined_out,
                brand_name=brand_name,
                developer_or_parent=developer_or_parent,
                tagline=tagline,
                industry=industry,
                audience=audience,
                existing_colors=existing_colors,
                typography_preferences=typography_preferences,
                job_id=job.job_id,
                create_zip=create_zip,
            )
            job_manager.complete_job(job.job_id, result)
            return result
        except Exception as exc:
            job_manager.fail_job(job.job_id, str(exc))
            raise

    @server.tool(name="package_brand_assets")
    def package_brand_assets(
        workspace_dir: str,
        zip_path: str,
    ) -> dict[str, Any]:
        """Package a generated brand workspace into a zip-slip-safe ZIP archive with SHA-256 manifest."""
        confined_ws = _confined_output(workspace_dir)
        confined_zip = _confined_output(zip_path)
        return package_brand_deliverables(confined_ws, confined_zip)

    @server.tool(name="validate_brand_outputs_tool")
    def validate_brand_outputs_tool(
        brand_dir: str,
        wcag_min_aa: float = 4.5,
    ) -> dict[str, Any]:
        """Verify generated brand assets for magic bytes, dimensions, SVG purity, budgets, and WCAG AA."""
        confined = _confined_input(brand_dir)
        settings = get_settings()
        return validate_brand_outputs(confined, budgets=settings.budgets, wcag_min_aa=wcag_min_aa)

    @server.tool(name="audit_plugin_security_tool")
    def audit_plugin_security_tool(target_root: str | None = None) -> dict[str, Any]:
        """Audit plugin source, configuration, and skills for secrets, unsafe SVGs, and invalid JSON."""
        settings = get_settings()
        root = _confined_input(target_root) if target_root else settings.repo_root
        return audit_plugin_security(root)

    # --- 150-Skill Branding Ecosystem Tools (13) ---

    @server.tool(name="list_brand_skills")
    def list_brand_skills(category: str | None = None) -> dict[str, Any]:
        """List branding specialist skills and category summaries across the 13 branding domains."""
        settings = get_settings()
        target_cat = category or "branding"
        skills = discover_skills(settings.skills_dir, category=target_cat)
        categories = list_skill_categories(settings.skills_dir)
        return {
            "count": len(skills),
            "category": target_cat,
            "categories": categories,
            "skills": skills,
        }

    @server.tool(name="search_brand_skills")
    def search_brand_skills(
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        """Search branding specialist skills by capability, category, industry, or trigger."""
        settings = get_settings()
        matches = search_skills(
            query,
            settings.skills_dir,
            category=category or "branding",
            limit=limit,
        )
        return {"query": query, "category": category, "count": len(matches), "skills": matches}

    @server.tool(name="get_brand_skill")
    def get_brand_skill(skill_id: str) -> dict[str, Any]:
        """Return metadata, domain, execution mode, and inventory for a branding skill."""
        settings = get_settings()
        return get_skill_details(skill_id, settings.skills_dir)

    @server.tool(name="get_brand_prompt")
    def get_brand_prompt(skill_id: str) -> dict[str, Any]:
        """Return the specialist SKILL.md instruction document for a branding skill."""
        settings = get_settings()
        return {
            "skill_id": skill_id,
            "instructions": get_skill_instructions(skill_id, settings.skills_dir),
        }

    @server.tool(name="analyze_brand_assets")
    def analyze_brand_assets(
        source_path: str,
        brand_name: str | None = None,
        industry: str | None = None,
        target_audience: str | None = None,
        existing_colors: list[str] | None = None,
    ) -> dict[str, Any]:
        """Analyze an existing brand visual asset and return verified BrandIdentitySpec + limitations."""
        confined = _confined_input(source_path)
        settings = get_settings()
        spec = analyze_brand_image(
            confined,
            brand_name=brand_name,
            industry=industry,
            audience=target_audience,
            existing_colors=existing_colors,
            max_upload_bytes=settings.effective_max_upload_bytes,
        )
        return spec.model_dump()

    @server.tool(name="create_brand_brief")
    def create_brand_brief(
        brand_name: str,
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
    ) -> dict[str, Any]:
        """Create and validate a shared BrandContext brief for specialist orchestration."""
        brief = create_brand_brief_impl(
            brand_name,
            industry=industry,
            business_objectives=business_objectives,
            offerings=offerings,
            target_audience=target_audience,
            audience_age_groups=audience_age_groups,
            regional_cultural_preferences=regional_cultural_preferences,
            existing_visual_assets=existing_visual_assets,
            brand_personality=brand_personality,
            market_positioning=market_positioning,
            competitor_references=competitor_references,
            existing_website=existing_website,
            brand_tone=brand_tone,
            typography=typography,
            colour_identity=colour_identity,
            budget_constraints=budget_constraints,
            accessibility_requirements=accessibility_requirements,
            required_deliverables=required_deliverables,
            developer_or_parent=developer_or_parent,
            tagline=tagline,
        )
        return brief.model_dump()

    @server.tool(name="recommend_brand_strategy")
    def recommend_brand_strategy(
        brand_context: dict[str, Any],
        request_summary: str = "",
    ) -> dict[str, Any]:
        """Recommend relevant branding specialists and executable MCP tools for a BrandContext."""
        settings = get_settings()
        ctx = create_brand_brief_impl(**brand_context)
        return recommend_strategy(ctx, request_summary=request_summary, skills_dir=settings.skills_dir)

    @server.tool(name="create_brand_workflow")
    def create_brand_workflow(
        brand_context: dict[str, Any],
        request_summary: str = "",
    ) -> dict[str, Any]:
        """Build a selective multi-stage brand workflow activating only needed specialists."""
        settings = get_settings()
        ctx = create_brand_brief_impl(**brand_context)
        return plan_brand_workflow(ctx, request_summary=request_summary, skills_dir=settings.skills_dir)

    @server.tool(name="generate_asset_manifest")
    def generate_asset_manifest(
        brand_dir: str,
        brand_name: str | None = None,
        write_manifest: bool = True,
    ) -> dict[str, Any]:
        """Inspect a brand output folder and generate a SHA-256 verified asset-manifest.json."""
        confined = _confined_output(brand_dir) if write_manifest else _confined_input(brand_dir)
        return generate_verified_asset_manifest(confined, brand_name=brand_name, write_manifest=write_manifest)

    @server.tool(name="validate_brand_identity")
    def validate_brand_identity(brand_context: dict[str, Any]) -> dict[str, Any]:
        """Validate BrandContext completeness, hex colors, WCAG contrast, and anti-generic copy rules."""
        return validate_brand_identity_context(brand_context)

    @server.tool(name="audit_brand_consistency")
    def audit_brand_consistency(brand_dir: str) -> dict[str, Any]:
        """Audit cross-asset consistency across colours, design tokens, typography, SVGs, and manifest."""
        confined = _confined_input(brand_dir)
        return audit_brand_consistency_outputs(confined)

    @server.tool(name="validate_brand_assets")
    def validate_brand_assets(
        brand_dir: str,
        wcag_min_aa: float = 4.5,
    ) -> dict[str, Any]:
        """Validate generated brand assets for magic bytes, dimensions, SVG purity, and byte budgets."""
        confined = _confined_input(brand_dir)
        settings = get_settings()
        return validate_brand_outputs(confined, budgets=settings.budgets, wcag_min_aa=wcag_min_aa)

    @server.tool(name="evaluate_brand_quality")
    def evaluate_brand_quality(
        brand_dir: str,
        brand_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run complete quality gate combining asset QA, consistency audit, context check, and security."""
        confined = _confined_input(brand_dir)
        settings = get_settings()
        return evaluate_brand_quality_gate(
            confined,
            context_data=brand_context,
            budgets=settings.budgets,
            repo_root=settings.repo_root,
        )

    # --- 115-Skill Web Development Specialist Tools (5) ---

    @server.tool(name="list_web_skills")
    def list_web_skills(category: str | None = None) -> dict[str, Any]:
        """List web development specialist skills across all 11 capability areas."""
        settings = get_settings()
        target_cat = category or "web"
        skills = discover_skills(settings.skills_dir, category=target_cat)
        web_cats = [c for c in list_skill_categories(settings.skills_dir) if c["domain"] == "web"]
        return {"count": len(skills), "category": target_cat, "categories": web_cats, "skills": skills}

    @server.tool(name="search_web_skills")
    def search_web_skills(
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        """Search the 115 web development specialist skills by capability, term, or category."""
        settings = get_settings()
        matches = search_skills(
            query,
            settings.skills_dir,
            category=category or "web",
            limit=limit,
        )
        return {"query": query, "category": category, "count": len(matches), "skills": matches}

    @server.tool(name="get_web_prompt")
    def get_web_prompt(skill_id: str) -> dict[str, Any]:
        """Return the optimized specialist SKILL.md prompt and metadata for a web engineering skill."""
        settings = get_settings()
        details = get_skill_details(skill_id, settings.skills_dir)
        return {
            "skill_id": skill_id,
            "metadata": details["metadata"],
            "instructions": get_skill_instructions(skill_id, settings.skills_dir),
        }

    @server.tool(name="recommend_web_strategy")
    def recommend_web_strategy(
        project_context: dict[str, Any],
        request_summary: str = "",
    ) -> dict[str, Any]:
        """Recommend relevant web development specialists for a given WebProjectContext."""
        settings = get_settings()
        ctx = WebProjectContext(**project_context)
        return recommend_web_specialists(ctx, request_summary=request_summary, skills_dir=settings.skills_dir)

    @server.tool(name="create_web_workflow")
    def create_web_workflow(
        project_context: dict[str, Any],
        request_summary: str = "",
    ) -> dict[str, Any]:
        """Build a staged web engineering workflow activating only needed capability specialists."""
        settings = get_settings()
        ctx = WebProjectContext(**project_context)
        return plan_web_workflow(ctx, request_summary=request_summary, skills_dir=settings.skills_dir)

    # --- 10 Master OriginSpark Orchestration & Contract Tools (total 40 tools) ---

    @server.tool(name="originspark_info")
    def originspark_info() -> dict[str, Any]:
        """Return verified build metadata, canonical/source counts, and declared server capabilities."""
        settings = get_settings()
        skills = discover_skills(settings.skills_dir)
        src_map = load_source_map(settings.skills_dir)
        aliases = load_aliases(settings.skills_dir)
        domains: dict[str, int] = {}
        for s in skills:
            d = str(s.get("domain", "studio"))
            domains[d] = domains.get(d, 0) + 1
        return {
            "service": "origin-spark-mcp",
            "version": __version__,
            "vendor": "Hazer Tec.",
            "author": "Akash DV",
            "website": "https://originspark.hazer.in",
            "counts": {
                "canonical_skills": len(skills),
                "domains": domains,
                "aliases": len(aliases),
                "source_provenance": src_map.get("counts", {}),
                "max_orchestration_slots": 120,
            },
            "capabilities": {
                "transports": ["stdio", "streamable-http"],
                "orchestration_modes": ["focused", "full", "exhaustive"],
                "native_subagents_delegated_to_host": True,
                "asset_generation": ["SVG", "PNG", "WebP", "AVIF", "ICO", "ICNS", "PDF", "Lottie", "dotLottie"],
                "proprietary_disclosures": ["Rive (.riv)", "Adobe (.ai/.psd)", "MP4/WebM video require external native runtimes"],
            },
        }

    @server.tool(name="originspark_list_skills")
    def originspark_list_skills(
        category: str | None = None,
        domain: str | None = None,
        query: str | None = None,
        cursor: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Return paginated canonical skill summaries without dumping full prompt bodies."""
        settings = get_settings()
        safe_limit = max(1, min(100, int(limit)))
        safe_cursor = max(0, int(cursor))
        if query:
            items = search_skills(query, settings.skills_dir, category=category)
        else:
            items = discover_skills(settings.skills_dir, category=category)
        if domain:
            d_norm = domain.strip().lower()
            items = [s for s in items if str(s.get("domain", "")).lower() == d_norm]

        total = len(items)
        page = [
            {
                "id": s["id"],
                "name": s["name"],
                "domain": s["domain"],
                "category": s["category"],
                "execution_mode": s["execution_mode"],
                "summary": s["summary"],
            }
            for s in items[safe_cursor : safe_cursor + safe_limit]
        ]
        next_cursor = safe_cursor + len(page) if (safe_cursor + len(page)) < total else None
        return {
            "total": total,
            "cursor": safe_cursor,
            "next_cursor": next_cursor,
            "count": len(page),
            "skills": page,
        }

    @server.tool(name="originspark_get_skill")
    def originspark_get_skill(skill_id: str) -> dict[str, Any]:
        """Resolve a canonical or aliased skill ID and return its prompt, metadata, and provenance."""
        settings = get_settings()
        canonical_id, aliased_from = resolve_skill_alias(skill_id, settings.skills_dir)
        details = get_skill_details(canonical_id, settings.skills_dir)
        prompt = get_skill_instructions(canonical_id, settings.skills_dir)
        provenance = get_skill_provenance(canonical_id, settings.skills_dir)
        return {
            "requested_id": skill_id,
            "canonical_id": canonical_id,
            "resolved_from_alias": aliased_from,
            "metadata": details["metadata"],
            "provenance": provenance,
            "prompt": prompt,
        }

    @server.tool(name="originspark_plan_project")
    def originspark_plan_project(
        brief: str | dict[str, Any],
        policy: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create a persisted Wave A-F execution plan (up to 120 slots in exhaustive mode) from brief & assets."""
        try:
            settings = get_settings()
            return plan_project(brief, policy=policy, workspace_root=settings.workspace_root)
        except (SecurityError, ValueError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="originspark_get_assignment")
    def originspark_get_assignment(
        plan_id: str,
        assignment_id: str,
        include_skill_prompts: bool = True,
    ) -> dict[str, Any]:
        """Fetch a single bounded assignment handoff packet with lazy-loaded specialist instructions."""
        try:
            settings = get_settings()
            return get_assignment(
                plan_id,
                assignment_id,
                include_skill_prompts=include_skill_prompts,
                workspace_root=settings.workspace_root,
            )
        except (SecurityError, FileNotFoundError, KeyError, ValueError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="originspark_validate_assets")
    def originspark_validate_assets(
        allowed_refs: list[dict[str, str] | str],
        policy: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Validate supplied logo/banner paths or approved URLs for traversal, magic bytes, size & SHA-256."""
        try:
            settings = get_settings()
            return validate_brand_assets_intake(
                allowed_refs,
                policy=policy,
                workspace_root=settings.workspace_root,
            )
        except (SecurityError, ValueError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="originspark_record_result")
    def originspark_record_result(
        plan_id: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        """Record a host execution receipt idempotently (honest enums, distinct host-reported state)."""
        try:
            settings = get_settings()
            return record_result(plan_id, result, workspace_root=settings.workspace_root)
        except (SecurityError, FileNotFoundError, KeyError, ValueError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="originspark_status")
    def originspark_status(plan_id: str) -> dict[str, Any]:
        """Inspect plan progress, distinct host agent session counts, ready assignments, evidence, and blockers."""
        try:
            settings = get_settings()
            return get_plan_status(plan_id, workspace_root=settings.workspace_root)
        except (SecurityError, FileNotFoundError, ValueError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="originspark_review")
    def originspark_review(
        plan_id: str,
        evidence_refs: list[str] | None = None,
    ) -> dict[str, Any]:
        """Run independent quality gate verification across plan state and evidence artifacts."""
        try:
            settings = get_settings()
            return review_plan(
                plan_id,
                evidence_refs=evidence_refs,
                workspace_root=settings.workspace_root,
            )
        except (SecurityError, FileNotFoundError, ValueError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="originspark_cancel")
    def originspark_cancel(
        plan_id: str,
        reason: str = "Cancelled by caller.",
    ) -> dict[str, Any]:
        """Cancel pending, ready, or running assignments in a persisted OriginSpark plan."""
        try:
            settings = get_settings()
            return cancel_plan(plan_id, reason=reason, workspace_root=settings.workspace_root)
        except (SecurityError, FileNotFoundError, ValueError) as exc:
            raise ToolError(str(exc)) from exc
