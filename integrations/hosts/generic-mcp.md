# Generic MCP Stdio & Streamable HTTP Integration Guide

For any standard MCP client (Codex CLI, Gemini CLI, custom Python/TypeScript hosts, or remote Streamable HTTP connectors):

## Local Stdio Launcher Options
- **npm / npx**: `npx -y origin-spark-mcp@1.0.0 serve`
- **Python CLI**: `originspark-mcp serve --transport stdio`
- **uvx**: `uvx origin-spark-mcp serve --transport stdio`

## Optional Streamable HTTP Launcher (Explicitly Authorized Only)
```bash
originspark-mcp serve --transport streamable-http --host 127.0.0.1 --port 8765 --mcp-path /mcp
```
- Readiness probe: `GET /health`
- MCP endpoint: `/mcp`

## Minimum Capability Smoke Check
1. Call `originspark_info()` -> confirm canonical skill count (`267`), source counts, and declared capabilities.
2. Call `originspark_list_skills(cursor=0, limit=20)` -> confirm paginated browsing.
3. Call `originspark_plan_project(brief, policy)` -> receive persisted `plan_id` and `ready_assignments`.
4. If the client does not support prompt/resource primitives natively, use `originspark_get_skill` and `originspark_get_assignment` directly (all prompt text and briefs are available via tools).
5. If native host subagents are unavailable, execute `ready_assignments` sequentially wave-by-wave and disclose sequential execution honestly.
