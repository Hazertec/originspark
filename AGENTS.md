# AGENTS.md — OriginSpark-MCP Host & Specialist Execution Contract

OriginSpark-MCP is a universal brand identity, 150-specialist branding, and 115-specialist web engineering MCP server built by **Hazer Tec.** (`Akash DV`).

## When to Activate OriginSpark Workflows

Activate the full orchestration pipeline ONLY when the user explicitly requests it (e.g. `"Create using OriginSpark."`, `"build with Origin Spark"`, `"audit using originspark"`, or names a canonical `originspark_*` skill/tool). Never misfire on quoted documentation text or explicit negative directives (`"do not use originspark"`).

## Mandatory Execution Sequence for `"Create using OriginSpark."`

1. **Plan First**: Call `originspark_plan_project` with the user's requirements, brand name, tagline, uploaded/workspace logo and banner paths, and `mode` (`focused`, `full`, or `exhaustive` for 100–120 bounded assignments across Waves A–F).
2. **Validate Supplied Brand Assets**: Call `originspark_validate_assets` / `analyze_brand_input` on supplied paths. Preserve approved marks and exact spelling; treat missing fields as unknown, never as permission to invent company claims, metrics, or taglines.
3. **Generate Verified Brand Deliverables**: Run `generate_brand_assets` when a brand kit (`public/brand/`, `brand-source/`, design tokens, Brand Guidelines PDF, ZIP archive) is required, then verify via `validate_brand_outputs_tool`.
4. **Bounded Multi-Subagent Execution (Waves A -> F)**:
   - Fetch assignment packets lazily with `originspark_get_assignment(plan_id, assignment_id)`.
   - Delegate disjoint ready assignments across bounded parallel batches using the host platform's native subagent mechanism when permitted; fall back cleanly to sequential execution and disclose it if subagents are unavailable.
   - Never fabricate agent IDs, file formats, analytics, SEO rankings, or test results.
5. **Independent Quality Gate**: Log real agent receipts via `originspark_record_result`, enforce anti-generic UI/UX and copy standards, and pass `originspark_review` + `audit_plugin_security_tool` before finalizing.
