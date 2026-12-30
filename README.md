<div align="center">

<a href="https://originspark.hazer.in">
  <img src="public/brand/logos/logo-transparent.png" alt="OriginSpark-MCP by Hazer Tec." width="540"/>
</a>

<h1>OriginSpark-MCP</h1>

<p>
  <strong>Universal Brand Identity · 150 Branding Skills · 115 Web Specialist Skills · 2 Core Studios · 40 MCP Tools · 120-Slot Wave Orchestrator</strong><br/>
  Built by <a href="https://hazer.in"><strong>Hazer Tec.</strong></a> (Founded by <a href="https://github.com/theakashdv"><strong>Akash DV</strong></a>) for <strong>Antigravity IDE</strong>, <strong>Claude</strong>, <strong>ChatGPT</strong>, <strong>Gemini CLI</strong>, <strong>GitHub Copilot</strong>, <strong>OpenAI Codex CLI</strong>, <strong>Cursor</strong> &amp; <strong>VS Code</strong>
</p>

<p>
  <a href="https://github.com/Hazertec/originspark"><img src="https://img.shields.io/badge/version-1.0.0-5C056B.svg?style=for-the-badge" alt="Version 1.0.0"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5903AF.svg?style=for-the-badge" alt="MIT License"/></a>
  <a href="https://originspark.hazer.in"><img src="https://img.shields.io/badge/MCP-Stdio%20%26%20Streamable%20HTTP-F1075D.svg?style=for-the-badge" alt="MCP Transports"/></a>
  <a href="https://github.com/Hazertec/originspark/stargazers"><img src="https://img.shields.io/github/stars/Hazertec/originspark?style=for-the-badge&color=F59E0B" alt="GitHub Stars"/></a>
  <a href="https://github.com/Hazertec/originspark/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Hazertec/originspark/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI"/></a>
</p>

<p>
  <a href="#how-to-download--install">Download &amp; Install</a> ·
  <a href="#how-to-connect-claude-codex-antigravity-ide--other-platforms">Connect Platforms</a> ·
  <a href="#one-phrase-create-using-originspark-workflow">Create using OriginSpark</a> ·
  <a href="#architecture--interactive-flow">Architecture &amp; Flows</a> ·
  <a href="#complete-skill-directory-267-canonical-skills">267 Skills</a> ·
  <a href="#mcp-surface-specification-40-tools--7-resources--4-prompts">40 MCP Tools</a> ·
  <a href="docs/OriginSpark-MCP-Complete-Analysis-and-Guide.pdf">Complete PDF Guide</a> ·
  <a href="docs/showcase.html">Interactive Web Explorer</a>
</p>

</div>

---

## Visual Overview & Brand Hero

<div align="center">
  <img src="public/brand/banners/hero-banner.webp" alt="OriginSpark-MCP Hero Banner" width="100%"/>
</div>

> **Official Ecosystem:** [originspark.hazer.in](https://originspark.hazer.in) · **Hosted MCP:** [`originspark.mcp.hazer.in`](https://originspark.mcp.hazer.in/mcp) · **Company:** [hazer.in](https://hazer.in) · **GitHub Org:** [github.com/Hazertec](https://github.com/Hazertec) · **Repository:** [github.com/Hazertec/originspark](https://github.com/Hazertec/originspark) · [**Interactive Explorer**](docs/showcase.html) · [**Complete Analysis & Launch PDF**](docs/OriginSpark-MCP-Complete-Analysis-and-Guide.pdf)

---

## Strict Anti-Generic & File Integrity Policy

OriginSpark-MCP acts as a multidisciplinary specialist engineering and brand identity team (**Senior Brand Identity Designer, Vector Illustrator, Typography & Colour Specialist, Mobile/Desktop Icon Designer, Motion/Lottie Designer, Print Specialist, Image Optimization Engineer, Full-Stack Web Architect, Security Engineer, and Brand QA Tester**):

- **Source-of-Truth Fidelity**: Every uploaded logo or banner is treated as the primary visual source of truth. Approved marks are never replaced with generic AI gradients, glassmorphism, neon glows, random floating blobs, or generic robot mascots.
- **Zero Invented Metadata**: Palettes, proportions, lockups, banners, illustrations, patterns, certificates, animations, and page architectures derive strictly from verified user briefs and analyzed brand imagery—missing inputs remain unknown rather than fabricated.
- **Genuine Formats & Honest Reporting**: Every generated file is verified by magic bytes (`PNG`, `JPEG`, `WebP`, `AVIF`, `ICO`, `ICNS`, `PDF`, `SVG`, `JSON`, `ZIP`/`.lottie`), dimensions, SVG purity (zero embedded bitmaps or scripts), byte budgets, and WCAG 2.2 AA contrast ratios. Proprietary formats requiring external runtimes (`.riv`, `.ai`, `.psd`, `.mp4`/`.webm`) are explicitly disclosed rather than faked.

---

## One-Phrase `"Create using OriginSpark."` Workflow

Once installed and connected to **Claude Code**, **Google Antigravity IDE**, **VS Code Copilot**, **Cursor**, or **Codex CLI** (via `npx`, `pip`/`uvx`, GitHub, or Streamable HTTP), paste this copy-ready request with your requirements, logo/banner paths, tagline, and brand details:

```text
Create using OriginSpark.
Build a responsive website based on my requirements.
Brand name: [my brand]
Business: [what my company provides]
Requirements: [pages, workflows, user roles and features]
Logo: [uploaded logo or accessible file path]
Banner: [uploaded banner or accessible file path]
Tagline: [exact brand tagline, if any]
Brand details: [guidelines, audience, services, language]
Project folder: [authorized workspace]
Mode: full / exhaustive
Use Origin Spark's applicable specialists; use 100+ native
host assignments for major work if supported and justified.
Design original UI/UX, content and maintainable code.
Test, repair and report evidence. Ask before production
deployment, paid actions or access beyond this scope.
```

- **Capability-Aware 120-Slot Orchestration**: Connected hosts call `originspark_plan_project` to initialize a **12-workstream × 10-slot (120-assignment capacity)** DAG across **Waves A–F** persisted under `.originspark/plans/`. Hosts fetch ready tasks lazily with `originspark_get_assignment`, delegate disjoint work in bounded native subagent batches when supported (or run sequentially when host subagents are unavailable), log real agent session IDs via `originspark_record_result`, and run `originspark_review`.

---

## How to Download & Install

### Option 1 · Python Package & Local Source (`pip` / `pipx` / `uvx`)
```bash
# Install from GitHub source checkout:
git clone https://github.com/Hazertec/originspark.git
cd originspark
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -e ".[dev]"

# Verify CLI, 267 skills & security health:
originspark-mcp doctor --json
originspark-mcp validate --json

# Start Stdio or Streamable HTTP MCP Server (/mcp and /health):
originspark-mcp serve --transport stdio
originspark-mcp serve --transport streamable-http --host 127.0.0.1 --port 8765

# Target PyPI / pipx / uvx commands (after PyPI release step — see docs/deployment-and-release-guide.md):
pip install origin-spark-mcp
pipx install origin-spark-mcp
uvx origin-spark-mcp serve --transport stdio
```

### Option 2 · Zero-Dependency Node.js / npm Package (`packages/npm/`)
```bash
# Build, verify, and pack from workspace:
cd packages/npm
npm run build && npm test && npm pack

# Target npm / npx CLI & Stdio JSON-RPC 2.0 MCP server (after npm publish):
npx -y origin-spark-mcp@1.0.0 serve
npm install -g origin-spark-mcp
```

> **Note:** The zero-dependency Node.js CLI supports `--transport stdio` cleanly (handling all 40 MCP tools for discovery, alias resolution, planning, assignment handoffs, and standalone validation) and rejects `--transport streamable-http` with exit code `2` (use the Python server for Pillow/ReportLab raster rendering and Starlette Streamable HTTP + `/health`).

### Option 3 · Generate or Download Verified Brand Deliverables ZIP
- Browse the verified sample deliverables directly in [`public/brand/`](public/brand/) (`143` deliverables) and [`brand-source/`](brand-source/) (`25` masters & QA contact sheets), download release bundles from [GitHub Releases](https://github.com/Hazertec/originspark/releases), or package a fresh verified ZIP archive via the `package_brand_assets` / `generate_brand_assets` MCP tools.

<details>
<summary><strong>Option 4 · Complete 13-Command CLI Reference &amp; Docker</strong></summary>

```bash
originspark-mcp init [path] [--force]                # Initialize .originspark workspace & config
originspark-mcp list [--category branding|web|strategy]   # List all 267 canonical skills
originspark-mcp search <query> [--category C]            # Rank skills by keyword & triggers
originspark-mcp info [skill_id]                          # Show plugin or resolved skill details
originspark-mcp install [skill_or_category] \
  [--client claude|antigravity|cursor|vscode|codex|generic|all] \
  [--launcher auto|npx|pip|uvx|source] [--with-rules] [--target .]
originspark-mcp uninstall [skill_or_category] [--client ...] [--target .]
originspark-mcp update [skill_or_category] [--client ...] [--target .]
originspark-mcp validate [skill_id|branding|web] [--brand-dir D]  # Validate skills or public/brand/
originspark-mcp doctor                               # Check Python, dependencies, skills & security
originspark-mcp serve [--transport stdio|streamable-http] [--host H] [--port P] [--mcp-path /mcp]
originspark-mcp config                               # Print active configuration & byte budgets
originspark-mcp --help | --version | --json

# Docker Streamable HTTP container (non-root user, port 8765, /mcp + /health):
docker build -t origin-spark-mcp .
docker run --rm -p 8765:8765 origin-spark-mcp
```

</details>

---

## How to Connect (Claude, Codex, Antigravity IDE & Other Platforms)

<details open>
<summary><strong>1. Antigravity IDE (Workspace &amp; Global Plugin)</strong></summary>

- **Workspace Discovery**: Automatically loads [`plugin.json`](plugin.json), [`mcp_config.json`](mcp_config.json), [`AGENTS.md`](AGENTS.md), [`integrations/hosts/antigravity.md`](integrations/hosts/antigravity.md), and [`skills/*/SKILL.md`](skills/).
- **Opt-In Installer**:
```bash
originspark-mcp install --client antigravity --launcher uvx --with-rules
# or via npm/npx launcher:
originspark-mcp install --client antigravity --launcher npx --with-rules
```
- **Included [`mcp_config.json`](mcp_config.json)**:
```json
{
  "mcpServers": {
    "originspark": {
      "command": "originspark-mcp",
      "args": ["serve", "--transport", "stdio"],
      "env": {
        "ORIGINSPARK_LOG_LEVEL": "INFO"
      }
    }
  }
}
```

</details>

<details>
<summary><strong>2. Claude Code &amp; Claude Desktop</strong></summary>

- **Claude Code Plugin** ([`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) + [`.mcp.json`](.mcp.json) + [`integrations/hosts/claude-code.md`](integrations/hosts/claude-code.md)):
```bash
originspark-mcp install --client claude --launcher uvx --with-rules
```
- **Claude Desktop** (`claude_desktop_config.json`):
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

</details>

<details>
<summary><strong>3. OpenAI Codex CLI, ChatGPT, Gemini CLI, Copilot, Cursor &amp; VS Code</strong></summary>

- **OpenAI Codex CLI**: Reads [`AGENTS.md`](AGENTS.md) automatically; generate `.codex/mcp.json` via `originspark-mcp install --client codex --launcher uvx`.
- **ChatGPT / Remote Streamable HTTP Connector**: Deploy via Docker/TLS behind `https://originspark.mcp.hazer.in/mcp` (`GET https://originspark.mcp.hazer.in/health`), configured in [`server.json`](server.json).
- **Gemini CLI**: Configured via [`gemini-extension.json`](gemini-extension.json) (`contextFileName: "AGENTS.md"`).
- **VS Code &amp; GitHub Copilot**: Configured via [`.vscode/mcp.json`](.vscode/mcp.json), [`.github/copilot-instructions.md`](.github/copilot-instructions.md), and [`integrations/hosts/vscode-copilot.md`](integrations/hosts/vscode-copilot.md).
- **Cursor**: Configured via [`.cursor/mcp.json`](.cursor/mcp.json) and [`integrations/hosts/cursor.md`](integrations/hosts/cursor.md).

</details>

---

## Architecture & Interactive Flow

```mermaid
flowchart TD
  subgraph Clients["AI Hosts & MCP Clients"]
    AGY["Antigravity IDE<br/>plugin.json · mcp_config.json"]
    CLD["Claude Code &amp; Desktop<br/>.claude-plugin/ · .mcp.json"]
    CDX["OpenAI Codex CLI &amp; Gemini<br/>AGENTS.md · gemini-extension.json"]
    IDE["Cursor / VS Code / Remote HTTP<br/>stdio or /mcp endpoint"]
  end

  subgraph Server["OriginSpark-MCP Server (Python mcp 2.4.0 &amp; Node.js CLI)"]
    T["40 Scoped MCP Tools"]
    R["7 Resources &amp; Templates"]
    P["4 Workflow Prompts"]
    O["120-Slot Wave A-F Orchestrator<br/>config/source-map.json · aliases.json"]
  end

  subgraph Capabilities["267 Canonical Skills (2 Studios + 150 Branding + 115 Web)"]
    ST["2 Core Executable Studios<br/>brand-studio · quality-studio"]
    BR["150 Branding Specialists<br/>13 Categories · 13-Point PDF Contracts"]
    WB["115 Web Specialists<br/>11 Capability Areas · Selectively Routed"]
  end

  subgraph Shared["Shared Execution Services (src/originspark_mcp/)"]
    VAL["Validation<br/>Magic bytes · WCAG · Hex · Budgets"]
    SEC["Security<br/>defusedxml SVG · Path Guard · SSRF"]
    OPT["Optimization &amp; Composition<br/>WebP · AVIF · ICO/ICNS · dotLottie · PDF"]
    STO["Storage &amp; Checkpoints<br/>Atomic I/O · .originspark/plans · ZIP"]
  end

  AGY & CLD & CDX & IDE --> Server
  T & R & P --> O
  O --> ST & BR & WB
  ST & BR & WB --> VAL & SEC & OPT & STO
```

---

## Brand Transformation & Verified Studio Outputs

```mermaid
flowchart LR
  IN["Uploaded Logo / Banner<br/>PNG · JPG · WebP · AVIF · SVG · PDF"] --> VAL["Security &amp; Signature Check<br/>Magic Bytes · Size Cap · Path Guard"]
  VAL --> ANA["Intelligent Visual Analysis<br/>Geometry · Palette · Alpha · WCAG"]
  ANA --> GEN["Multi-Format Asset Engine<br/>15 SVGs · Banners · App Icons · PDF · Tokens"]
  GEN --> QA["Quality Studio Gate<br/>Signatures · Purity · Budgets · Contrast"]
  QA --> ZIP["Deliverables &amp; Wave Handoff<br/>public/brand · brand-source · ZIP · Plans"]
```

### Visual QA Contact Sheets & Real Generated Assets

| Logos & Icons QA Sheet | Responsive Banners QA Sheet |
| :---: | :---: |
| ![Logos and Icons QA](brand-source/previews/logos-and-icons-contact-sheet.png) | ![Banners QA](brand-source/previews/banners-contact-sheet.png) |

---

## Verified Workspace Specs & Asset Output Reference

<details open>
<summary><strong>Sample 1 · Reference Brand Identity Spec (<code>brand-source/editable/brand-identity-spec.json</code>)</strong></summary>

```json
{
  "brand_name": "OriginSpark",
  "developer_or_parent": "Hazer Tec.",
  "source_format": "jpeg",
  "source_width": 2000,
  "source_height": 666,
  "aspect_ratio": 3.003,
  "recommended_orientation": "horizontal",
  "palette": {
    "primary": "#5C056B",
    "secondary": "#5903AF",
    "accent": "#F1075D",
    "dark_neutral": "#201E2B",
    "light_neutral": "#E9DFE9",
    "contrast_primary_on_light": 12.43,
    "contrast_primary_on_dark": 1.51
  }
}
```

</details>

<details>
<summary><strong>Sample 2 · Output Hierarchy (<code>public/brand/</code> &amp; <code>brand-source/</code>)</strong></summary>

- **`public/brand/`** (deliverables):
  - `logos/` — 15 pure-vector SVGs (`primary`, `symbol`, `wordmark`, `horizontal`, `stacked`, `compact`, `light`, `dark`, `white`, `black`, `outline`, `watermark`, `footer`, `admin`, `parent-company`), `logo-primary.png`, `logo-transparent.png`, `logo-primary.webp`, `logo-primary.avif`, `logo-print.pdf`
  - `banners/` — Aspect-ratio-native `.webp` sets (`hero-banner-desktop.webp`, `hero-banner-tablet.webp`, `hero-banner-mobile.webp`, `hero-banner-ultrawide.webp`) + `og-banner.png`
  - `icons/` — `favicon.ico`, `favicon.svg`, `favicon-{16,32,48}.png`, `apple-touch-icon.png`, `icon-{72..512}.png`, maskable PNGs
  - `app/` — `android/` + adaptive SVGs + `play-store-icon.png`, `ios/` + `app-store-icon.png`, `desktop/` (`.ico`, `.icns`, `.png`), `splash/`, `store/`
  - `animations/` — `logo-loading.svg`, `.lottie` dotLottie archives, Lottie `.json`, plus honest storyboard disclosures for `.riv`/video
  - `illustrations/`, `patterns/`, `social/`, `email/`, `certificates/`, `licenses/`
  - `guidelines/` — `brand-guidelines.pdf`, `asset-manifest.json`, `design-tokens.json`, `typography.json`, `colours.json`
- **`brand-source/`** (kept outside `public/`): `original/`, `cutouts/`, `vectors/`, `animation-source/`, `print-source/`, `editable/`, `previews/`

</details>

<details>
<summary><strong>Sample 3 · Performance Byte Budgets (<code>config/defaults.json</code>)</strong></summary>

| Budget Key | Max Size | Target Assets |
| --- | --- | --- |
| `svgSymbol` | `10,240` bytes (10 KiB) | `logos/logo-symbol.svg` |
| `svgHorizontalLogo` | `20,480` bytes (20 KiB) | `logos/logo-horizontal.svg`, `logos/logo-primary.svg` |
| `svgFavicon` | `5,120` bytes (5 KiB) | `icons/favicon.svg` |
| `heroBannerWebp` | `204,800` bytes (200 KiB) | Desktop/tablet/social `.webp` banners |
| `mobileHeroBannerWebp` | `102,400` bytes (100 KiB) | `banners/hero-banner-mobile.webp` |
| `dotLottie` | `30,720` bytes (30 KiB) | `animations/*.lottie` |

</details>

---

## Complete Skill Directory (`267` Canonical Skills)

Use `originspark_list_skills` (paginated) or `search_skills_tool` in any MCP client to browse all **267 canonical skills** (with **`94`** backward-compatible aliases in [`config/aliases.json`](config/aliases.json) and complete provenance hashing in [`config/source-map.json`](config/source-map.json)).

<details open>
<summary><strong>Core Studios (`2`) &amp; Branding Specialists (`150` across `13` Categories)</strong></summary>

| Studio / Category | Count | Focus |
| --- | ---: | --- |
| [`brand-studio`](skills/brand-studio/SKILL.md) &amp; [`quality-studio`](skills/quality-studio/SKILL.md) | 2 | Core asset generation engine (`public/brand/`, `brand-source/`, PDF, ZIP) &amp; automated QA/security |
| `strategy` (`skills/branding/strategy/`) | 15 | Brand architecture, positioning, personality, purpose, differentiation, psychology, research, portfolio, roadmap |
| `naming-identity` (`skills/branding/naming-identity/`) | 10 | Brand/product/domain naming, handles, taglines, storytelling, verbal identity, naming audit, symbolism |
| `logo-graphic-design` (`skills/branding/logo-graphic-design/`) | 15 | Logo studio/architect/system, wordmark, monogram, symbol, vectorization, restoration, icons, illustrations, patterns |
| `design-systems` (`skills/branding/design-systems/`) | 10 | Colour architecture/psychology/accessibility, typography, font pairing, custom lettering, design tokens, themes |
| `web-app-branding` (`skills/branding/web-app-branding/`) | 15 | Web, app, dashboard, landing, SaaS, portal, responsive, generational UX, microinteractions, anti-generic audit |
| `motion-3d` (`skills/branding/motion-3d/`) | 10 | Motion branding, logo animation, Lottie/dotLottie, Rive/3D/video storyboard disclosures, motion optimization |
| `content-communication` (`skills/branding/content-communication/`) | 10 | Voice, copywriting, messaging, editing, human content, founder/product storytelling, localization |
| `brand-discovery` (`skills/branding/brand-discovery/`) | 15 | Evidence-based SEO, AEO, GEO (`llms.txt`), entities, knowledge graphs, schema.org, semantic &amp; search audits |
| `digital-marketing` (`skills/branding/digital-marketing/`) | 10 | Social branding, Instagram, YouTube, LinkedIn, creator, community, email, campaigns, ads, influencers |
| `industry-branding` (`skills/branding/industry-branding/`) | 10 | EdTech, technology, AI products, startup, enterprise, personal, gaming, healthcare, luxury, open-source/MCP |
| `asset-production` (`skills/branding/asset-production/`) | 10 | Asset engine, banners, favicons, social assets, print PDF, packaging, presentations, certificates, optimizer, guidelines |
| `growth-reputation` (`skills/branding/growth-reputation/`) | 10 | Reputation, trust, loyalty, competitors, sentiment, ethical conversion, analytics, protection, crisis, refresh |
| `quality-governance` (`skills/branding/quality-governance/`) | 10 | Brand auditor, consistency, originality, accessibility, usability, performance, governance, migration, compliance, QC |

</details>

<details>
<summary><strong>Web Development Specialists (`115` across `11` Capability Areas in `skills/web/`)</strong></summary>

| Capability Area | Count | Focus |
| --- | ---: | --- |
| `web-architecture` | 10 | Web/solution/project/monorepo/dependency architects, system design, stack strategy, modularization, legacy &amp; refactoring |
| `frontend-uiux` | 10 | Frontend, UI/UX architects, responsive, mobile-first, component, layout, interaction, accessibility &amp; navigation |
| `backend-api` | 10 | Backend, fullstack, API, database, authentication, authorization, realtime, serverless, integration &amp; background jobs |
| `website-features` | 10 | Admin panel, dashboard, CMS, e-commerce, payment, subscription, notification, file management, search &amp; analytics |
| `ai-web` | 10 | AI web, agent integration, chatbot, RAG, recommendations, workflow automation, AI content, semantic search, multimodal &amp; MCP |
| `motion-visual` | 10 | Motion, GSAP, scroll, microinteractions, Lottie, Rive, WebGL, Three.js, SVG &amp; visual performance |
| `web-performance` | 10 | Performance architect, Core Web Vitals, bundle, image, font, cache, database, API, rendering &amp; network optimizers |
| `web-security` | 10 | Security architect/auditor, privacy, secrets, session, input, payment, dependency, data protection &amp; abuse prevention |
| `web-testing` | 10 | Test architect, functional, browser, responsive, visual regression, API, load, accessibility, RCA &amp; issue resolution |
| `deployment-maintenance` | 10 | Deployment, cloud, Docker, CI/CD, domain, CDN, observability, backup recovery, scalability &amp; web maintenance |
| `specialized-web` | 15 | PWA, offline-first, multilingual, EdTech, LMS, certificates, workspace, conversion, forms, feature flags, streaming, design-to-code &amp; production readiness |

</details>

---

## MCP Surface Specification (`40` Tools · `7` Resources · `4` Prompts)

| Category | Primitives |
| --- | --- |
| **Master Wave Orchestrator (10 Tools)** | `originspark_info`, `originspark_list_skills`, `originspark_get_skill`, `originspark_plan_project`, `originspark_get_assignment`, `originspark_validate_assets`, `originspark_record_result`, `originspark_status`, `originspark_review`, `originspark_cancel` |
| **Core Skill & Job Tools (7 Tools)** | `list_skills`, `search_skills_tool`, `get_skill`, `get_skill_prompt`, `validate_skill`, `get_job_status`, `cancel_job` |
| **Brand & Quality Execution (5 Tools)** | `analyze_brand_input`, `generate_brand_assets`, `package_brand_assets`, `validate_brand_outputs_tool`, `audit_plugin_security_tool` |
| **150-Skill Branding Ecosystem (13 Tools)** | `list_brand_skills`, `search_brand_skills`, `get_brand_skill`, `get_brand_prompt`, `analyze_brand_assets`, `create_brand_brief`, `recommend_brand_strategy`, `create_brand_workflow`, `generate_asset_manifest`, `validate_brand_identity`, `audit_brand_consistency`, `validate_brand_assets`, `evaluate_brand_quality` |
| **115-Skill Web Specialists (5 Tools)** | `list_web_skills`, `search_web_skills`, `get_web_prompt`, `recommend_web_strategy`, `create_web_workflow` |
| **Resources & Templates (7)** | `originspark://config/defaults`, `originspark://skills/registry`, `originspark://skills/{skill_id}/instructions`, `originspark://brand/manifest`, `originspark://brand/tokens`, `originspark://catalog/summary`, `originspark://catalog/source-map` |
| **Workflow Prompts (4)** | `brand_identity_workflow`, `quality_gate_review`, `create_using_originspark`, `originspark_engineering_phase` |

---

## Engineering mode

For development of OriginSpark itself, see the [engineering coordinator prompt and release map](docs/engineering/implementation.md). Set `policy.mode` to `engineering` for a persisted 1,008-phase plan. The host supplies workers. The default customer workflow retains its 120-slot limit. The npm bridge requires a matching Python package for engineering plans and Python-backed tools.

## Documentation & Real-World Release Guides

- [**Complete Platform Analysis, Ecosystem & Step-by-Step Launch Guide PDF**](docs/OriginSpark-MCP-Complete-Analysis-and-Guide.pdf)
- [**Step-by-Step Publishing Guide (GitHub, PyPI `pip`/`uvx`, npm/`npx`, Docker & `originspark.mcp.hazer.in`)**](docs/deployment-and-release-guide.md)
- [**Host Adapters (`integrations/hosts/`)**](integrations/hosts/) — [`claude-code.md`](integrations/hosts/claude-code.md) · [`antigravity.md`](integrations/hosts/antigravity.md) · [`vscode-copilot.md`](integrations/hosts/vscode-copilot.md) · [`cursor.md`](integrations/hosts/cursor.md) · [`generic-mcp.md`](integrations/hosts/generic-mcp.md)
- [**`AGENTS.md`**](AGENTS.md) · [**`CHANGELOG.md`**](CHANGELOG.md) · [**`config/source-map.json`**](config/source-map.json) · [**`config/aliases.json`**](config/aliases.json)

---

## Founder, Organization & Official Contact Directory

Built by [**Akash DV (`theakashdv`)**](https://github.com/theakashdv) [<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/linkedin/linkedin-original.svg" width="16" height="16" alt="LinkedIn"/>](https://www.linkedin.com/in/theakashdv) · Founder of [**Hazer Tec.**](https://hazer.in)

| Channel | Link / Address | Purpose |
| --- | --- | --- |
| **OriginSpark Platform** | [originspark.hazer.in](https://originspark.hazer.in) | Product overview, documentation &amp; releases |
| **Hosted MCP Endpoint** | [originspark.mcp.hazer.in/mcp](https://originspark.mcp.hazer.in/mcp) | Streamable HTTP connector (`/mcp` &amp; `/health`) |
| **Hazer Tec. Official Website** | [hazer.in](https://hazer.in) | Parent engineering &amp; digital systems company |
| **Organization GitHub** | [github.com/Hazertec](https://github.com/Hazertec) | Hazer Tec. open-source repositories |
| **OriginSpark Repository** | [github.com/Hazertec/originspark](https://github.com/Hazertec/originspark) | Source code, releases &amp; issue tracker |
| **Founder GitHub** | [github.com/theakashdv](https://github.com/theakashdv) | Akash DV — creator &amp; maintainer |
| **Founder LinkedIn** | [linkedin.com/in/theakashdv](https://www.linkedin.com/in/theakashdv) | Executive profile &amp; updates |
| **Founder &amp; CEO Desk** | [`ceo@hazer.in`](mailto:ceo@hazer.in) | Strategic leadership &amp; direct founder inquiries |
| **General Inquiries** | [`contact@hazer.in`](mailto:contact@hazer.in) | Business, licensing &amp; general contact |
| **Technical Support** | [`help@hazer.in`](mailto:help@hazer.in) | Installation help, bug triage &amp; client support |
| **Careers** | [`carrer@hazer.in`](mailto:carrer@hazer.in) | Engineering, brand &amp; design opportunities |
| **Collaborations** | [`collab@hazer.in`](mailto:collab@hazer.in) | Partnerships, research &amp; community collaborations |

---

## License

- **MIT License** — See [`LICENSE`](LICENSE).

---

## Community

[![Stargazers repo roster for @Hazertec/originspark](https://reporoster.com/stars/Hazertec/originspark)](https://github.com/Hazertec/originspark/stargazers)

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=Hazertec/originspark&type=date&legend=top-left)](https://www.star-history.com/#Hazertec/originspark&type=date&legend=top-left)

---

<p align="center">
  <strong>OriginSpark-MCP by Hazer Tec. (Founder: Akash DV)</strong> · <strong>267 Canonical Skills</strong> · <strong>40 MCP Tools</strong> · <strong>120-Slot Wave Orchestrator</strong>
</p>
