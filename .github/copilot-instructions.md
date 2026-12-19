# GitHub Copilot Custom Instructions — OriginSpark-MCP

When assisting in workspaces using OriginSpark-MCP:
- Follow `AGENTS.md` and opt-in host adapters under `integrations/hosts/vscode-copilot.md`.
- If a user prompts with `"Create using OriginSpark."` alongside project requirements, logo/banner paths, and brand details:
  1. Call `originspark_plan_project` to build a Wave A–F task graph and catalog coverage ledger.
  2. Call `originspark_validate_assets` and `analyze_brand_input` on any local artwork paths before making design choices.
  3. Retrieve ready assignments via `originspark_get_assignment` rather than dumping all 267 skill files into context.
  4. Delegate disjoint tasks using supported native subagents (or sequentially if unavailable), record real evidence with `originspark_record_result`, and run `validate_brand_outputs_tool` + `originspark_review` before concluding.
- Enforce strict anti-generic standards: derive palettes, typography, layouts, and content directly from verified brand context; reject cliché copy, placeholder routes, fake formats, and unverified metrics.
