# OriginSpark-MCP Adapter for Google Antigravity

> Consult your installed Antigravity configuration (`https://antigravity.google/docs/mcp/`, `https://antigravity.google/docs/subagents/`). Antigravity auto-discovers `plugin.json`, `mcp_config.json`, `AGENTS.md`, and `skills/*/SKILL.md` when opened or installed as a plugin.

## 1. Connect OriginSpark-MCP

Add via CLI helper (opt-in backup created automatically):
```bash
originspark-mcp install --client antigravity --launcher uvx
# or using npm/npx launcher:
originspark-mcp install --client antigravity --launcher npx
```

Or copy into your Antigravity `mcp_config.json`:
```json
{
  "mcpServers": {
    "originspark-mcp": {
      "command": "originspark-mcp",
      "type": "stdio",
      "args": ["serve", "--transport", "stdio"]
    }
  }
}
```

## 2. One-Phrase `"Create using OriginSpark."` Host Protocol

When the user writes `"Create using OriginSpark."` alongside their requirements, uploaded logo/banner path, tagline, and brand details:
1. Call `originspark_plan_project` (passing `mode: "exhaustive"` for 100–120 bounded assignments across Waves A–F when explicitly requested on multi-role websites/apps).
2. Validate supplied brand files with `originspark_validate_assets` / `analyze_brand_input` and emit verified brand assets + Brand Guidelines PDF via `generate_brand_assets` when required.
3. Pull ready tasks lazily via `originspark_get_assignment` and launch bounded host subagents (`invoke_subagent`) in Waves A -> B -> C -> D -> E -> F across non-overlapping file scopes (keeping worker concurrency bounded to host limits).
4. Record every real subagent conversation ID and verified output via `originspark_record_result`.
5. Run `validate_brand_outputs_tool`, `audit_plugin_security_tool`, and `originspark_review` before finalizing. Never fake results, test passes, or subagent runs.
