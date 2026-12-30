"""Register OriginSpark-MCP workflow and engineering prompts."""

from __future__ import annotations

from mcp.server import MCPServer


def register_prompts(server: MCPServer) -> None:
    """Register ``brand_identity_workflow`` and ``quality_gate_review`` prompts."""

    @server.prompt(
        name="brand_identity_workflow",
        description="Multidisciplinary end-to-end brand identity analysis, asset generation, and packaging workflow.",
    )
    def brand_identity_workflow(
        source_path: str,
        brand_name: str = "",
        tagline: str = "",
    ) -> str:
        return (
            "Act as the OriginSpark-MCP multidisciplinary brand identity & digital asset engineering team.\n"
            f"1. Inspect the reference visual source of truth at: {source_path}\n"
            f"2. Brand metadata — brand_name: '{brand_name or '(derive safely from source)'}', tagline: '{tagline or '(none supplied)'}'.\n"
            "3. Call `analyze_brand_input` first to extract verified palette, aspect ratio, alpha transparency status, and WCAG contrast.\n"
            "4. Call `generate_brand_assets` to emit the complete `public/brand/` and `brand-source/` hierarchies, design tokens, Guidelines PDF, and ZIP archive.\n"
            "5. Call `validate_brand_outputs_tool` on the generated `public/brand` directory to verify magic bytes, SVG purity, byte budgets, and WCAG 2.2 AA compliance.\n"
            "6. Strictly preserve the uploaded mark geometry—never replace it with generic blobs, glassmorphism, or unverified text, and disclose any unsupported proprietary formats (.riv, .ai, .psd)."
        )

    @server.prompt(
        name="quality_gate_review",
        description="Independent Brand QA and plugin security audit gate.",
    )
    def quality_gate_review(brand_dir: str) -> str:
        return (
            "Act as the OriginSpark-MCP Brand QA Tester & Security Reviewer.\n"
            f"1. Run `validate_brand_outputs_tool` against `{brand_dir}`.\n"
            "2. Run `audit_plugin_security_tool` to confirm zero hardcoded secrets, valid JSON, and clean SVGs.\n"
            "3. Verify every asset passes magic-byte signature checks, dimension integrity, byte budgets, SVG purity (no embedded rasters or scripts), and WCAG 2.2 AA contrast ratios.\n"
            "4. Report exact file counts, budget margins, and any disclosures without embellishing unverified claims."
        )

    @server.prompt(
        name="create_using_originspark",
        description="One-phrase multi-specialist Wave A-F workflow for brand-aware web and app delivery.",
    )
    def create_using_originspark(
        requirements: str,
        brand_name: str = "",
        logo_path: str = "",
        banner_path: str = "",
        tagline: str = "",
        mode: str = "full",
    ) -> str:
        return (
            "Create using OriginSpark.\n"
            "Execute this request using OriginSpark's specialist ecosystem and strict anti-generic policy:\n"
            f"- Brand name: {brand_name or '(ask or inspect workspace if missing)'}\n"
            f"- Tagline: {tagline or '(do not invent)'}\n"
            f"- Logo: {logo_path or '(none supplied)'}\n"
            f"- Banner: {banner_path or '(none supplied)'}\n"
            f"- Mode: {mode} ('exhaustive' targets 100-120 bounded assignments across Waves A-F via native host subagents when supported)\n"
            f"- Requirements: {requirements}\n\n"
            "Protocol:\n"
            "1. Call `originspark_plan_project` to initialize the Wave A-F DAG and catalog coverage ledger.\n"
            "2. Validate supplied assets (`originspark_validate_assets`) and generate `public/brand/` + `brand-source/` + Brand Guidelines PDF (`generate_brand_assets`) if artwork is required.\n"
            "3. Retrieve ready assignments via `originspark_get_assignment`, execute in bounded host subagent batches or sequentially, record evidence via `originspark_record_result`, and run `originspark_review` + `validate_brand_outputs_tool`."
        )

    @server.prompt(
        name="originspark_engineering_phase",
        description="Get a read-only development packet for OriginSpark phase 1 through 1008.",
    )
    def originspark_engineering_phase(phase: str) -> str:
        from originspark_mcp.configuration.settings import find_repo_root
        from originspark_mcp.prompts.engineering import render_phase

        return render_phase(find_repo_root() / "config", phase)
