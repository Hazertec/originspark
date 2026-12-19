# OriginSpark-MCP Adapter for Claude Code & Claude Desktop

> Verified against Claude Code plugin/MCP setup docs (`https://code.claude.com/docs/en/mcp`, `https://code.claude.com/docs/en/sub-agents`). Inspect your local host permissions before approving workspace writes or subagent execution.

## 1. Connect OriginSpark-MCP

### Local npm (`npx`) launcher (after `origin-spark-mcp` npm publication or local `npm link`):
```json
{
  "mcpServers": {
    "originspark-mcp": {
      "command": "npx",
      "args": ["-y", "origin-spark-mcp@1.0.0", "serve"]
    }
  }
}
```

### Local Python (`uvx` / `pip` / source `.venv`) launcher:
```json
{
  "mcpServers": {
    "originspark-mcp": {
      "command": "originspark-mcp",
      "args": ["serve", "--transport", "stdio"]
    }
  }
}
```

## 2. One-Phrase `"Create using OriginSpark."` Host Protocol

When a user writes `"Create using OriginSpark."` (or `"build with Origin Spark"` / `"audit using originspark"`) with requirements, logo/banner paths, tagline, or brand details:
1. Call `originspark_plan_project` with the structured or plain-text brief. Use `mode: "exhaustive"` when the user explicitly asks for `100+` native host assignments on a complex build and host policy permits subagents.
2. Validate supplied brand files via `originspark_validate_assets` / `analyze_brand_input`. Generate verified `public/brand/` and `brand-source/` deliverables via `generate_brand_assets` when visual brand assets are needed.
3. For ready slots in Waves A–F, call `originspark_get_assignment(plan_id, assignment_id)` on demand rather than preloading all 267 `SKILL.md` bodies.
4. Delegate disjoint ready slots in bounded batches (recommended worker cap: `4`) using Claude Code's native subagent mechanism, passing only bounded files, tokens, and assignment rubrics. If subagents are unavailable (e.g. basic desktop chat without subagents), execute sequentially and disclose the sequential mode honestly.
5. Record actual subagent session IDs and artifact paths via `originspark_record_result`, validate assets with `validate_brand_outputs_tool`, and complete `originspark_review`.
6. Strictly forbid generic AI filler, unverified metrics, fake asset extensions, or unrequested logo redesigns.
