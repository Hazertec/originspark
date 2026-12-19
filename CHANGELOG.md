# Changelog

## 1.0.0 (2026-12-19)

- Initial production release of **OriginSpark-MCP** (`origin-spark-mcp` v1.0.0) by **Hazer Tec.** (Akash DV).
- Implemented **267 canonical skills**:
  - **2 core studio engines**: `brand-studio`, `quality-studio`
  - **150 unique branding specialist skills** across 13 categories (`strategy`, `naming-identity`, `logo-graphic-design`, `design-systems`, `web-app-branding`, `motion-3d`, `content-communication`, `brand-discovery`, `digital-marketing`, `industry-branding`, `asset-production`, `growth-reputation`, `quality-governance`)
  - **115 optimized web development specialist skills** across 11 capability areas (`web-architecture`, `frontend-uiux`, `backend-api`, `website-features`, `ai-web`, `motion-visual`, `web-performance`, `web-security`, `web-testing`, `deployment-maintenance`, `specialized-web`)
- Upgraded all **150 branding skills** with full 13-point Branding PDF instructions, targeted key terms, negative triggers, execution mechanisms, and structured output schemas.
- Added `config/source-map.json` (provenance ledger across all `267` canonical skills) and `config/aliases.json` (`94` legacy/short compatibility aliases integrated into `resolve_skill_dir`).
- Implemented the **Master Wave Orchestration Engine** (`master_orchestrator.py`) supporting one-phrase `"Create using OriginSpark."` routing, `UniversalProjectBrief` asset intake, and `focused`/`full`/`exhaustive` modes (up to `120` assignments across Waves A–F under `.originspark/plans/`).
- Exposed **40 scoped MCP tools** (+10 `originspark_*` orchestrator tools), **7 resources/templates** (`catalog/summary`, `catalog/source-map`), **3 prompts** (`create_using_originspark`), and host-native `MCPServer.instructions` across both Python and standalone Node.js servers.
- Added verified brand deliverables in `public/brand/` (`143/143` QA checks passed), `originspark-complete-digital-assets.zip`, and the interactive web explorer [`docs/showcase.html`](docs/showcase.html) (`267` embedded skills, client configs, and brand JSON payloads).
- Added host instruction adapters under `integrations/hosts/`, root `AGENTS.md`, `.github/copilot-instructions.md`, CLI `--launcher npx|pip|uvx|source` + `--with-rules` backups, [`docs/deployment-and-release-guide.md`](docs/deployment-and-release-guide.md), and [`docs/OriginSpark-MCP-Complete-Analysis-and-Guide.pdf`](docs/OriginSpark-MCP-Complete-Analysis-and-Guide.pdf).
- Implemented shared `BrandContext` and `WebProjectContext` orchestrators, `defusedxml` SVG sanitization, magic-byte file verification, WCAG 2.2 AA contrast validation, atomic file writes, zip-slip-safe ZIP archival, 13-command CLI, Python wheel/sdist, and zero-dependency Node.js CLI + Stdio MCP package (`packages/npm/`).
