# OriginSpark-MCP Adapter for Cursor & Compatible Editors

> Verify your installed Cursor MCP schema and rule/subagent features against current in-product Cursor documentation before enabling workspace rules. Do not assume another host's JSON shape or subagent behavior without running a working smoke test.

## 1. Connect OriginSpark-MCP (`.cursor/mcp.json`)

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
*(Or use `"command": "originspark-mcp", "args": ["serve", "--transport", "stdio"]` when installed via Python.)*

## 2. Workflow Expectations

When invoked with `"Create using OriginSpark."`:
1. Call `originspark_plan_project` with the user's requirements, logo/banner paths, tagline, and brand details.
2. Fetch one assignment at a time via `originspark_get_assignment`.
3. Execute ready tasks across Waves A–F using whatever delegation or single-agent tools your verified Cursor environment provides, logging progress with `originspark_record_result`.
4. Verify outputs using `validate_brand_outputs_tool` and `originspark_review`. Never fabricate execution evidence or skip security/contrast verification.
