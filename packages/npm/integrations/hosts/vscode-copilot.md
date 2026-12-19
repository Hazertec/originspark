# OriginSpark-MCP Adapter for VS Code & GitHub Copilot

> Verify server trust prompts and agent subagent support in your installed VS Code version (`https://code.visualstudio.com/docs/agent-customization/mcp-servers`, `https://code.visualstudio.com/docs/agents/run/subagents`).

## 1. Connect OriginSpark-MCP (`.vscode/mcp.json`)

```json
{
  "servers": {
    "originspark-mcp": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "origin-spark-mcp@1.0.0", "serve"]
    }
  }
}
```
*(Replace `"command": "npx"` with `"command": "originspark-mcp", "args": ["serve", "--transport", "stdio"]` for Python wheel / `pipx` / `uvx` installs.)*

## 2. Copilot Custom Instructions Integration

Copy or link `.github/copilot-instructions.md` into your workspace (`originspark-mcp install --client vscode --with-rules`):
- On explicit `"Create using OriginSpark."` prompts, invoke `originspark_plan_project` first.
- Validate uploaded artwork via `originspark_validate_assets`.
- Fetch individual ready assignments with `originspark_get_assignment` and execute in bounded waves (native Copilot subagents if enabled, else sequential role steps).
- Report only real file hashes, test outputs, and observed tool receipts via `originspark_record_result` and `originspark_review`.
