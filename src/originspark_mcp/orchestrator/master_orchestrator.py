"""Master capability-aware intent router, UniversalProjectBrief intake, and 120-slot Wave DAG orchestrator."""

from __future__ import annotations

import contextlib
import hashlib
import ipaddress
import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from originspark_mcp.configuration.settings import get_settings
from originspark_mcp.orchestrator.registry import (
    discover_skills,
    get_skill_instructions,
    resolve_skill_alias,
)
from originspark_mcp.security.guardrails import (
    SecurityError,
    detect_file_signature,
    ensure_safe_path,
    validate_upload_file,
)
from originspark_mcp.storage.workspace import sha256_file, write_json_atomic
from originspark_mcp.validation.validators import contains_generic_ai_cliches

HonestStatus = Literal[
    "planned",
    "ready",
    "running",
    "succeeded",
    "failed",
    "blocked",
    "skipped",
    "cancelled",
]

OrchestrationMode = Literal["focused", "full", "exhaustive"]

_NEGATIVE_INTENT_RE = re.compile(
    r"\b(?:do\s+not|don'?t|never|avoid|without|skip|stop)\s+(?:create|build|audit|design|use|run)?\s*"
    r"(?:using|with)?\s*origin\s*spark\b",
    re.IGNORECASE,
)
_QUOTED_PHRASE_RE = re.compile(
    r"""(?:["'`])[^"'`]*origin\s*spark[^"'`]*(?:["'`])""",
    re.IGNORECASE,
)
_EXPLICIT_INTENT_RE = re.compile(
    r"\b(?P<verb>create|build|design|generate|develop|audit|review|fix|repair|plan|orchestrate)"
    r"(?:\s+(?:a|an|the|my|this|our|website|app|site|brand|project|identity))*"
    r"\s+(?:using|with|via|by)\s+origin\s*[-]?\s*spark(?:-?mcp)?\b"
    r"|^\s*(?:/?origin\s*[-]?\s*spark|create\s+using\s+orig[io]n\s*spark)\b",
    re.IGNORECASE,
)


class AssetReference(BaseModel):
    kind: Literal["path", "url", "uploaded"] = "path"
    ref: str
    intent: Literal["preserve", "faithful-conversion", "authorized-redesign"] = "faithful-conversion"


class BrandBrief(BaseModel):
    name: str | None = None
    tagline: str | None = None
    logo: AssetReference | None = None
    banner: AssetReference | None = None
    guidelines: str | None = None
    approved_claims: list[str] = Field(default_factory=list)
    business_model: str | None = None
    audience: list[str] = Field(default_factory=list)
    personality: list[str] = Field(default_factory=list)
    colours: list[str] = Field(default_factory=list)
    typography: list[str] = Field(default_factory=list)
    products: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    competitors: list[str] = Field(default_factory=list)
    approved_copy: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    regions: list[str] = Field(default_factory=list)
    existing_urls: list[str] = Field(default_factory=list)
    domain: str | None = None


class ProjectScope(BaseModel):
    root: str = "."
    pages: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    stack_constraints: list[str] = Field(default_factory=list)
    integrations: list[str] = Field(default_factory=list)
    accessibility_goals: str = "WCAG 2.2 AA"
    performance_goals: str = "LCP <= 2.5s, INP <= 200ms, CLS <= 0.1"
    deployment_permissions: str = "require_explicit_approval"


class ProjectConstraints(BaseModel):
    locale: list[str] = Field(default_factory=list)
    budget: str | None = None


class OrchestrationPolicy(BaseModel):
    mode: OrchestrationMode = "full"
    max_parallel_workers: int = Field(default=4, ge=1, le=12)
    host: str | None = None
    allow_external_urls: bool = False


class UniversalProjectBrief(BaseModel):
    task: Literal["create", "extend", "audit", "fix", "brand-only"] = "create"
    requirements: str = ""
    brand: BrandBrief = Field(default_factory=BrandBrief)
    project: ProjectScope = Field(default_factory=ProjectScope)
    constraints: ProjectConstraints = Field(default_factory=ProjectConstraints)
    orchestration: OrchestrationPolicy = Field(default_factory=OrchestrationPolicy)


# 12 Workstreams x 10 Slots = 120 Candidate Assignments aligned with Master Prompt Ch. 11 & Ch. 12
WORKSTREAM_ROSTER: list[dict[str, Any]] = [
    {
        "id": "WS01",
        "name": "Product & architecture",
        "default_wave": "B",
        "slots": [
            ("brief-intake", "Wave A brief inventory and open-question triage", ["brand-research", "project-architect"], "A", [".originspark/plans/"], "core"),
            ("audience-mapping", "Target audience segments and behavioral constraints", ["audience-architect", "brand-psychology"], "B", ["docs/architecture/audience.md"], "core"),
            ("user-journeys", "Critical user journeys across roles and devices", ["ux-architect", "brand-experience"], "B", ["docs/architecture/journeys.md"], "core"),
            ("requirements-spec", "Functional requirements and non-goals verification", ["solution-architect", "spec-miner"], "B", ["docs/architecture/requirements.md"], "full"),
            ("system-boundaries", "Trust boundaries and modular component ownership", ["web-architect", "system-design"], "B", ["docs/architecture/system-boundaries.md"], "core"),
            ("stack-selection", "Technology stack and dependency justification", ["stack-strategist", "dependency-architect"], "B", ["docs/architecture/stack-decisions.md"], "full"),
            ("domain-model", "Core domain entities and schema boundaries", ["database-architect", "knowledge-graph"], "B", ["docs/architecture/domain-model.md"], "full"),
            ("api-contracts", "Typed API endpoints, error models and versioning", ["api-architect", "backend-engineer"], "B", ["docs/architecture/api-contracts.md"], "full"),
            ("integration-map", "External integrations, webhooks and fallback boundaries", ["integration-engineer", "mcp-integration"], "B", ["docs/architecture/integrations.md"], "exhaustive"),
            ("delivery-roadmap", "Phased brand and software delivery milestones", ["brand-roadmap", "monorepo-architect"], "B", ["docs/architecture/roadmap.md"], "exhaustive"),
        ],
    },
    {
        "id": "WS02",
        "name": "Identity & strategy",
        "default_wave": "B",
        "slots": [
            ("brand-research", "Market reality check and source evidence ledger", ["brand-competitor", "brand-differentiation"], "B", ["brand-source/notes/research.md"], "full"),
            ("positioning", "Defensible category framing and verified value promise", ["brand-positioning", "brand-strategist"], "B", ["brand-source/notes/positioning.md"], "core"),
            ("identity-structure", "Master-brand, sub-brand and product relationship rules", ["brand-architect", "brand-portfolio"], "B", ["brand-source/notes/architecture.md"], "full"),
            ("name-review", "Brand and product naming clarity and conflict notes", ["brand-naming", "naming-auditor"], "B", ["brand-source/notes/naming.md"], "exhaustive"),
            ("tagline-verbal", "Concise tagline options, verbal rules and origin notes", ["tagline-studio", "verbal-identity"], "B", ["brand-source/notes/verbal.md"], "full"),
            ("logo-inspection", "Source mark geometry, alpha and distortion inspection", ["logo-auditor", "logo-vectorization"], "A", ["brand-source/editable/source-inspection.json"], "core"),
            ("logo-variants", "Primary, symbol, wordmark, light/dark, mono variants", ["logo-studio", "logo-system"], "C", ["public/brand/logos/"], "core"),
            ("colour-system", "Brand palette roles, dark/light surfaces and contrast matrix", ["colour-architect", "colour-accessibility"], "B", ["public/brand/guidelines/colours.json"], "core"),
            ("typography-system", "Type scale, licensed fonts and fallback pairing", ["typography-studio", "font-pairing"], "B", ["public/brand/guidelines/typography.json"], "core"),
            ("brand-guidelines", "Comprehensive Brand Guidelines PDF and asset manifest", ["brand-guidelines", "brand-asset-engine"], "D", ["public/brand/guidelines/brand-guidelines.pdf"], "core"),
        ],
    },
    {
        "id": "WS03",
        "name": "Creative production",
        "default_wave": "C",
        "slots": [
            ("art-direction", "Non-generic creative direction and composition rules", ["creative-direction", "design-language"], "B", ["brand-source/notes/art-direction.md"], "core"),
            ("responsive-imagery", "Master PNG/WebP/AVIF exports preserving aspect ratio", ["brand-asset-optimizer", "image-optimizer"], "C", ["public/brand/logos/logo-primary.webp"], "full"),
            ("banner-suite", "Aspect-ratio-native hero, auth, dashboard, CTA banners", ["banner-studio", "graphic-studio"], "C", ["public/brand/banners/"], "core"),
            ("favicon-pwa-icons", "ICO, SVG, Apple touch and maskable PWA icon suite", ["favicon-studio", "icon-studio"], "C", ["public/brand/icons/"], "core"),
            ("illustrations", "Original geometric/brand illustrations without stock blobs", ["illustration-studio", "brand-symbolism"], "C", ["public/brand/illustrations/"], "exhaustive"),
            ("patterns-textures", "Seamless brand geometry tiles for dark/light surfaces", ["pattern-studio", "svg-engineer"], "C", ["public/brand/patterns/"], "full"),
            ("motion-lottie", "Lottie/dotLottie, loading SVG and honest animation disclosures", ["motion-branding", "lottie-studio"], "C", ["public/brand/animations/"], "full"),
            ("3d-feasibility", "3D/interactive feasibility assessment and static fallbacks", ["3d-branding", "interactive-branding"], "C", ["brand-source/notes/3d-feasibility.md"], "exhaustive"),
            ("social-certificates", "OpenGraph, social headers, email graphics & certificates", ["social-asset-studio", "certificate-studio"], "C", ["public/brand/social/"], "full"),
            ("export-qc", "QA contact sheets, print PDF and verified ZIP packaging", ["print-branding", "brand-asset-engine"], "D", ["brand-source/previews/"], "core"),
        ],
    },
    {
        "id": "WS04",
        "name": "UX & interface",
        "default_wave": "B",
        "slots": [
            ("information-arch", "Intent-based information architecture and sitemaps", ["navigation-design", "ux-architect"], "B", ["docs/ux/information-architecture.md"], "core"),
            ("wireframe-layouts", "Content-driven page hierarchy without repetitive templates", ["visual-hierarchy", "layout-engineer"], "B", ["docs/ux/wireframes.md"], "full"),
            ("navigation-ux", "Accessible desktop/mobile navigation and deep links", ["navigation-design", "interaction-design"], "B", ["docs/ux/navigation.md"], "full"),
            ("mobile-ux", "Mobile-first touch targets, orientation and compact states", ["mobile-first-design", "responsive-branding"], "B", ["docs/ux/mobile-ux.md"], "core"),
            ("desktop-wide-ux", "Desktop and ultrawide layout proportions and readability", ["responsive-engineer", "web-branding"], "B", ["docs/ux/desktop-ux.md"], "exhaustive"),
            ("ui-a11y-design", "Focus order, contrast, non-colour status & reduced-motion", ["accessibility-engineer", "brand-accessibility"], "B", ["docs/ux/accessibility-spec.md"], "core"),
            ("component-library", "Accessible reusable component states and contracts", ["component-engineer", "ui-architect"], "B", ["docs/ux/component-contracts.md"], "full"),
            ("system-states", "Empty, loading, offline, error and permission-denied states", ["portal-branding", "interface-personality"], "B", ["docs/ux/states.md"], "full"),
            ("form-ux", "Validated multi-step forms, hints and error recovery", ["form-engineer", "onboarding-branding"], "B", ["docs/ux/forms.md"], "exhaustive"),
            ("usability-heuristics", "Task comprehension and friction audit across core flows", ["brand-usability", "generation-design"], "E", ["docs/ux/usability-audit.md"], "exhaustive"),
        ],
    },
    {
        "id": "WS05",
        "name": "Frontend",
        "default_wave": "C",
        "slots": [
            ("frontend-routes", "App routing, public/authenticated boundaries and metadata", ["frontend-engineer", "web-architect"], "C", ["src/frontend/routes/"], "core"),
            ("design-token-css", "Brand CSS custom properties and light/dark theme tokens", ["design-tokens", "theme-studio"], "C", ["src/frontend/styles/tokens.css"], "core"),
            ("reusable-components", "Accessible UI primitives without bloated dependencies", ["component-engineer", "design-to-code"], "C", ["src/frontend/components/"], "core"),
            ("page-shells", "Responsive header, navigation, footer and portal shells", ["layout-engineer", "responsive-engineer"], "C", ["src/frontend/layouts/"], "full"),
            ("content-sections", "Distinct purpose-driven sections wired to real data", ["saas-branding", "landing-identity"], "C", ["src/frontend/sections/"], "full"),
            ("client-interactions", "Keyboard/pointer interactions and purposeful micro-feedback", ["microinteraction-branding", "interaction-design"], "C", ["src/frontend/interactions/"], "exhaustive"),
            ("frontend-forms", "Accessible forms with client/server validation parity", ["form-engineer", "input-security"], "C", ["src/frontend/forms/"], "full"),
            ("rendering-strategy", "SSR/SSG/CSR boundaries and hydration efficiency", ["rendering-optimizer", "core-web-vitals"], "C", ["src/frontend/rendering/"], "exhaustive"),
            ("media-integration", "Responsive picture/srcset wiring to public/brand/", ["image-optimizer", "pwa-engineer"], "C", ["src/frontend/media/"], "full"),
            ("bundle-wiring", "Code splitting, font loading and asset manifest verification", ["bundle-optimizer", "font-optimizer"], "D", ["docs/frontend/bundle-notes.md"], "exhaustive"),
        ],
    },
    {
        "id": "WS06",
        "name": "Backend & business systems",
        "default_wave": "C",
        "slots": [
            ("data-layer", "Normalized database models and parameterized access", ["database-architect", "backend-engineer"], "C", ["src/backend/models/"], "core"),
            ("migrations-seed", "Reversible migrations and clean non-fabricated fixtures", ["database-optimizer", "fullstack-engineer"], "C", ["src/backend/migrations/"], "full"),
            ("auth-flow", "Session/token authentication with safe cookie defaults", ["authentication-engineer", "session-security"], "C", ["src/backend/auth/"], "full"),
            ("rbac-permissions", "Role-based access control and server-side ownership checks", ["authorization-engineer", "portal-branding"], "C", ["src/backend/permissions/"], "full"),
            ("api-endpoints", "REST/RPC handlers, validation and structured errors", ["api-architect", "backend-engineer"], "C", ["src/backend/api/"], "core"),
            ("admin-cms", "Admin moderation, audit log and content management", ["admin-panel-engineer", "cms-engineer"], "C", ["src/backend/admin/"], "conditional:admin"),
            ("commerce-payments", "Sandbox checkout, order integrity and idempotent webhooks", ["ecommerce-engineer", "payment-engineer"], "C", ["src/backend/billing/"], "conditional:commerce"),
            ("notifications-jobs", "Transactional notifications and idempotent background jobs", ["notification-engineer", "background-job-engineer"], "C", ["src/backend/jobs/"], "exhaustive"),
            ("search-filtering", "Safe full-text search, pagination and filter endpoints", ["search-engineer", "semantic-search-engineer"], "C", ["src/backend/search/"], "exhaustive"),
            ("domain-modules", "Domain-specific workflows (EdTech/SaaS/LMS/certificates)", ["edtech-engineer", "certificate-engineer"], "C", ["src/backend/domain/"], "conditional:edtech"),
        ],
    },
    {
        "id": "WS07",
        "name": "Editorial & growth",
        "default_wave": "C",
        "slots": [
            ("voice-style", "Grounded editorial voice aligned to brand identity", ["brand-voice", "human-content-studio"], "B", ["content/voice-guide.md"], "core"),
            ("page-copywriting", "Original accurate product, hero and CTA copy", ["brand-copywriting", "brand-messaging"], "C", ["content/pages.json"], "core"),
            ("fact-editing", "Removal of hype clichés and verification of proof claims", ["brand-editor", "brand-content-audit"], "D", ["content/fact-check-ledger.md"], "full"),
            ("localization-l10n", "Locale conventions, hreflang and culturally aware copy", ["brand-localization", "multilingual-engineer"], "C", ["content/locales/"], "exhaustive"),
            ("keyword-intent", "Search intent clustering without fabricated volume claims", ["brand-keyword-research", "brand-search-intent"], "B", ["content/seo/intent-map.md"], "full"),
            ("technical-seo", "Canonical URLs, robots.txt, sitemap.xml & crawl hygiene", ["brand-seo", "semantic-branding"], "C", ["public/sitemap.xml"], "core"),
            ("aeo-answers", "Direct verifiable Q&A structure matching page content", ["brand-aeo", "brand-authority"], "C", ["content/aeo/faq.json"], "full"),
            ("geo-discovery", "Entity attribution, llms.txt and source transparency", ["brand-geo", "ai-discoverability"], "C", ["public/llms.txt"], "full"),
            ("structured-schema", "Valid JSON-LD Organization/Product/Course matching UI", ["brand-schema", "brand-entity"], "C", ["content/seo/structured-data.jsonld"], "core"),
            ("organic-conversion", "Ethical conversion paths and transparent organic plan", ["organic-brand-growth", "conversion-engineer"], "D", ["content/growth-plan.md"], "exhaustive"),
        ],
    },
    {
        "id": "WS08",
        "name": "AI & automation",
        "default_wave": "C",
        "slots": [
            ("ai-usecase-fit", "Honest AI use-case scoping and non-goal boundaries", ["ai-web-engineer", "ai-product-branding"], "B", ["docs/ai/use-cases.md"], "conditional:ai"),
            ("agent-design", "Bounded tool-calling agent design and consent controls", ["agent-integration", "chatbot-engineer"], "C", ["src/ai/agents/"], "conditional:ai"),
            ("workflow-dag", "Deterministic automation retries and state checkpoints", ["workflow-automation", "mcp-integration"], "C", ["src/ai/workflows/"], "conditional:ai"),
            ("rag-grounding", "Retrieval indexing, citations and source-isolation", ["rag-engineer", "semantic-search-engineer"], "C", ["src/ai/retrieval/"], "conditional:ai"),
            ("ai-evals", "Grounded evaluation datasets and hallucination checks", ["ai-discoverability", "ai-content-engineer"], "E", ["tests/ai/evals.py"], "conditional:ai"),
            ("tool-permissions", "Allowlisted tool scopes and prompt-injection barriers", ["input-security", "secrets-manager"], "C", ["src/ai/policy.py"], "conditional:ai"),
            ("ai-privacy", "PII minimization, opt-in logging and data retention", ["privacy-engineer", "data-protection"], "C", ["docs/ai/privacy.md"], "conditional:ai"),
            ("ai-reliability", "Fallback non-AI flows, timeouts and degraded-mode UX", ["realtime-engineer", "production-readiness"], "C", ["src/ai/fallbacks.py"], "conditional:ai"),
            ("ai-cost-bounds", "Token/rate limits and user-authorized spend ceilings", ["recommendation-engineer", "api-optimizer"], "C", ["src/ai/limits.py"], "conditional:ai"),
            ("multimodal-wiring", "Safe upload handling and verified multimodal IO", ["multimodal-web-engineer", "file-management-engineer"], "C", ["src/ai/media.py"], "conditional:ai"),
        ],
    },
    {
        "id": "WS09",
        "name": "Performance",
        "default_wave": "D",
        "slots": [
            ("perf-baseline", "Measured baseline latency and payload budget definitions", ["performance-architect", "brand-performance"], "D", ["docs/performance/baseline.md"], "core"),
            ("core-web-vitals", "LCP, INP and CLS inspection targets", ["core-web-vitals", "visual-performance"], "E", ["docs/performance/cwv-report.md"], "full"),
            ("image-budgets", "WebP/AVIF byte-budget enforcement and srcset checks", ["image-optimizer", "brand-asset-optimizer"], "D", ["docs/performance/image-audit.json"], "core"),
            ("font-delivery", "Font subsetting, swap/fallback and weight trimming", ["font-optimizer", "typography-studio"], "D", ["docs/performance/font-audit.md"], "exhaustive"),
            ("caching-headers", "Cache-Control, ETag and safe auth-exclusion rules", ["cache-architect", "cdn-engineer"], "D", ["docs/performance/cache-policy.md"], "full"),
            ("network-payloads", "Compression, preconnect hints and critical request chain", ["network-optimizer", "bundle-optimizer"], "D", ["docs/performance/network.md"], "exhaustive"),
            ("db-query-perf", "Index verification and N+1 query elimination", ["database-optimizer", "database-architect"], "D", ["docs/performance/db-queries.md"], "exhaustive"),
            ("api-latency", "Pagination limits, payload projection and rate limits", ["api-optimizer", "scalability-engineer"], "D", ["docs/performance/api-latency.md"], "full"),
            ("render-efficiency", "Layout-shift prevention and reduced-motion compositing", ["rendering-optimizer", "motion-optimization"], "E", ["docs/performance/rendering.md"], "exhaustive"),
            ("load-resilience", "Synthetic load/stress test harness and degradation behavior", ["load-testing", "scalability-engineer"], "E", ["tests/performance/load_test.py"], "exhaustive"),
        ],
    },
    {
        "id": "WS10",
        "name": "Security & privacy",
        "default_wave": "E",
        "slots": [
            ("threat-model", "Attack surface, trust boundaries and abuse paths", ["security-architect", "brand-governance"], "B", ["docs/security/threat-model.md"], "full"),
            ("auth-rbac-audit", "Privilege escalation, IDOR and role boundary checks", ["authorization-engineer", "security-auditor"], "E", ["docs/security/auth-audit.md"], "core"),
            ("input-svg-safety", "XSS, SQLi, path traversal and defusedxml SVG checks", ["input-security", "abuse-prevention"], "E", ["docs/security/input-safety.md"], "core"),
            ("secrets-scan", "Zero hardcoded keys, env redaction and secret storage", ["secrets-manager", "security-auditor"], "E", ["docs/security/secrets-scan.json"], "core"),
            ("session-csrf", "Cookie flags, CSRF tokens, CORS and CSP headers", ["session-security", "security-architect"], "E", ["docs/security/headers.md"], "full"),
            ("dependency-audit", "Lockfiles, CVE scan and license compliance review", ["dependency-security", "brand-compliance"], "E", ["docs/security/dependencies.md"], "full"),
            ("file-archive-guard", "Magic-byte validation, decompression caps & zip-slip checks", ["file-management-engineer", "brand-quality-control"], "E", ["docs/security/upload-safety.md"], "core"),
            ("tenant-isolation", "Scoped workspace and per-user data access boundaries", ["workspace-engineer", "data-protection"], "E", ["docs/security/isolation.md"], "exhaustive"),
            ("privacy-consent", "Consent flows, retention limits and IP/rights verification", ["privacy-engineer", "brand-protection"], "E", ["docs/security/privacy.md"], "full"),
            ("payment-webhook-sec", "Webhook signature verification and sandbox isolation", ["payment-security", "abuse-prevention"], "E", ["docs/security/webhooks.md"], "conditional:commerce"),
        ],
    },
    {
        "id": "WS11",
        "name": "Independent QA",
        "default_wave": "E",
        "slots": [
            ("unit-verification", "Deterministic unit tests across services and validators", ["web-test-architect", "brand-quality-control"], "E", ["tests/unit/"], "core"),
            ("contract-schema-qa", "MCP tool/resource/token contract verification", ["api-testing", "design-tokens"], "E", ["tests/contract/"], "core"),
            ("e2e-journeys", "End-to-end user journey tests across core flows", ["functional-testing", "digital-experience-audit"], "E", ["tests/e2e/"], "full"),
            ("browser-qa", "Real headless browser verification when environment allows", ["browser-testing", "interaction-design"], "E", ["tests/browser/"], "exhaustive"),
            ("responsive-qa", "Viewport 320px-2560px overflow and crop inspection", ["responsive-testing", "responsive-branding"], "E", ["docs/qa/responsive-report.md"], "full"),
            ("visual-regression", "Contact sheet inspection and SVG/bitmap visual parity", ["visual-regression", "logo-auditor"], "E", ["docs/qa/visual-report.md"], "full"),
            ("accessibility-qa", "Contrast, keyboard navigation and semantic landmark checks", ["accessibility-testing", "brand-accessibility"], "E", ["docs/qa/accessibility-report.md"], "core"),
            ("originality-error-qa", "Anti-generic design/copy critique & error state review", ["brand-originality", "web-originality-audit"], "E", ["docs/qa/originality-report.md"], "core"),
            ("root-cause-repair", "Reproduction and minimal fix verification for defects", ["root-cause-analysis", "issue-resolution"], "E", ["docs/qa/issue-ledger.md"], "full"),
            ("regression-gate", "Final pre-release regression sweep and honest classification", ["brand-auditor", "brand-consistency"], "F", ["docs/qa/final-gate.json"], "core"),
        ],
    },
    {
        "id": "WS12",
        "name": "Operations & release",
        "default_wave": "F",
        "slots": [
            ("ci-checks", "Automated lint, test, security and build pipeline checks", ["cicd-engineer", "code-refactoring"], "D", [".github/workflows/ci.yml"], "full"),
            ("package-builds", "Python wheel/sdist, npm pack and checksum verification", ["deployment-engineer", "open-source-branding"], "F", ["dist/"], "core"),
            ("container-hosting", "Non-root container / server runtime health readiness", ["docker-engineer", "cloud-architect"], "F", ["Dockerfile"], "full"),
            ("domain-dns-rules", "Canonical domain, HTTPS and redirect rules (no auto-buy)", ["domain-engineer", "brand-migration"], "F", ["docs/ops/domain-checklist.md"], "exhaustive"),
            ("observability", "Redacted structured logs, /health readiness and metrics", ["observability-engineer", "brand-analytics"], "D", ["docs/ops/observability.md"], "exhaustive"),
            ("backup-recovery", "Atomic checkpoints, ZIP backups and state recovery", ["backup-recovery", "brand-governance"], "F", ["docs/ops/backup-recovery.md"], "full"),
            ("documentation-sync", "Verified README, guides and installation diffs", ["web-content-engineer", "brand-guidelines"], "F", ["README.md"], "core"),
            ("compatibility-check", "Claude, Antigravity, VS Code and Cursor adapter parity", ["mcp-integration", "production-readiness"], "F", ["integrations/hosts/"], "full"),
            ("search-ops-readiness", "Verified crawlability and schema alignment on launch", ["brand-search-audit", "domain-naming"], "F", ["docs/ops/search-readiness.md"], "exhaustive"),
            ("release-acceptance", "Independent release sign-off and rollback runbook", ["production-readiness", "brand-quality-control"], "F", ["docs/ops/release-report.md"], "core"),
        ],
    },
]


def detect_originspark_intent(text: str) -> dict[str, Any]:
    """Detect genuine user intent for OriginSpark workflows while ignoring quotes/negatives."""
    raw = text.strip()
    if not raw:
        return {"activated": False, "reason": "Empty input.", "intent_type": None, "explicit_skills": []}

    if _NEGATIVE_INTENT_RE.search(raw):
        return {
            "activated": False,
            "reason": "Explicit negative directive suppressing OriginSpark activation.",
            "intent_type": None,
            "explicit_skills": [],
        }

    # Strip quoted / fenced spans before checking activation phrase so docs/examples don't misfire
    stripped = re.sub(r"```[\s\S]*?```", " ", raw)
    stripped = _QUOTED_PHRASE_RE.sub(" ", stripped)

    match = _EXPLICIT_INTENT_RE.search(stripped)
    known_ids = {s["id"].lower(): s["id"] for s in discover_skills()}
    tokens = re.findall(r"\b[a-z0-9][a-z0-9-]{2,}\b", stripped.lower())
    explicit_skills = list(dict.fromkeys(known_ids[t] for t in tokens if t in known_ids))

    if match:
        verb = (match.group("verb") or "create").lower()
        task_map = {
            "audit": "audit",
            "review": "audit",
            "fix": "fix",
            "repair": "fix",
            "brand": "brand-only",
        }
        return {
            "activated": True,
            "reason": "Matched explicit OriginSpark invocation phrase.",
            "intent_type": task_map.get(verb, "create"),
            "matched_phrase": match.group(0).strip(),
            "explicit_skills": explicit_skills,
        }

    if explicit_skills and ("originspark" in stripped.lower() or "origin spark" in stripped.lower()):
        return {
            "activated": True,
            "reason": "Matched OriginSpark with explicit canonical skill IDs.",
            "intent_type": "create",
            "matched_phrase": "explicit-skill-invocation",
            "explicit_skills": explicit_skills,
        }

    return {
        "activated": False,
        "reason": "No unquoted OriginSpark invocation phrase found.",
        "intent_type": None,
        "explicit_skills": explicit_skills,
    }


def parse_universal_brief(raw_brief: str | dict[str, Any]) -> UniversalProjectBrief:
    """Parse either structured JSON brief or plain-language consumer prompt into UniversalProjectBrief."""
    if isinstance(raw_brief, UniversalProjectBrief):
        return raw_brief
    if isinstance(raw_brief, dict):
        return UniversalProjectBrief.model_validate(raw_brief)

    text = str(raw_brief).strip()
    intent = detect_originspark_intent(text)
    task = intent["intent_type"] or "create"
    if "brand only" in text.lower() or "brand-only" in text.lower() or "logo and banner" in text.lower() and "website" not in text.lower():
        task = "brand-only"

    def _extract_field(label: str) -> str | None:
        m = re.search(rf"^\s*{label}\s*:\s*(.+)$", text, re.IGNORECASE | re.MULTILINE)
        return m.group(1).strip() if m else None

    brand_name = _extract_field(r"Brand\s*name")
    tagline = _extract_field(r"Tagline")
    business = _extract_field(r"Business")
    requirements = _extract_field(r"Requirements") or text
    logo_ref = _extract_field(r"Logo")
    banner_ref = _extract_field(r"Banner")
    proj_root = _extract_field(r"Project\s*folder") or "."
    mode_raw = (_extract_field(r"Mode") or "").lower()
    details = _extract_field(r"Brand\s*details") or ""

    mode: OrchestrationMode = "full"
    if "exhaustive" in mode_raw or "100+" in text or "120" in text:
        mode = "exhaustive"
    elif "focused" in mode_raw:
        mode = "focused"

    def _to_asset_ref(val: str | None) -> AssetReference | None:
        if not val or val.lower() in {"none", "null", "n/a", "absent", "missing"}:
            return None
        kind: Literal["path", "url", "uploaded"] = "url" if val.lower().startswith(("http://", "https://")) else "path"
        return AssetReference(kind=kind, ref=val)

    return UniversalProjectBrief(
        task=task,
        requirements=requirements,
        brand=BrandBrief(
            name=brand_name,
            tagline=tagline,
            logo=_to_asset_ref(logo_ref),
            banner=_to_asset_ref(banner_ref),
            business_model=business,
            approved_copy=[details] if details else [],
        ),
        project=ProjectScope(root=proj_root),
        orchestration=OrchestrationPolicy(mode=mode),
    )


def _is_safe_public_url(url: str) -> tuple[bool, str]:
    parsed = urlparse(url)
    if parsed.scheme not in {"https"}:
        return False, "Only HTTPS URLs are permitted for external brand references."
    host = (parsed.hostname or "").strip().lower()
    if not host or host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        return False, "Blocked loopback/local URL to prevent SSRF."
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False, "Blocked private/internal IP address to prevent SSRF."
    except ValueError:
        pass
    return True, "ok"


def validate_brand_assets_intake(
    allowed_refs: list[dict[str, str] | str],
    *,
    policy: dict[str, Any] | None = None,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Safely validate uploaded/path/URL brand assets under strict workspace confinement."""
    settings = get_settings()
    root = (workspace_root or settings.workspace_root).resolve()
    allow_urls = bool((policy or {}).get("allow_external_urls", False))

    results: list[dict[str, Any]] = []
    valid_count = 0
    blocked_count = 0

    for item in allowed_refs:
        if isinstance(item, str):
            kind = "url" if item.lower().startswith(("http://", "https://")) else "path"
            ref = item
        else:
            kind = str(item.get("kind", "path"))
            ref = str(item.get("ref", "")).strip()

        if not ref:
            blocked_count += 1
            results.append({"ref": ref, "status": "blocked", "reason": "Empty asset reference."})
            continue

        if kind == "url":
            safe_url, reason = _is_safe_public_url(ref)
            if not safe_url or not allow_urls:
                blocked_count += 1
                results.append(
                    {
                        "ref": ref,
                        "kind": "url",
                        "status": "blocked",
                        "reason": reason if not safe_url else "External URL fetching disabled by default; supply a host-uploaded file path.",
                    }
                )
            else:
                results.append(
                    {
                        "ref": ref,
                        "kind": "url",
                        "status": "deferred_host_fetch",
                        "reason": "Validated HTTPS public URL; host must retrieve and pass local sandboxed copy.",
                    }
                )
            continue

        try:
            safe_path = ensure_safe_path(ref, root, allow_equal=False)
            meta = validate_upload_file(safe_path, base_dir=root, max_bytes=settings.effective_max_upload_bytes)
            sig = detect_file_signature(safe_path)
            digest = sha256_file(safe_path)
            valid_count += 1
            results.append(
                {
                    "ref": ref,
                    "resolved_relative": safe_path.relative_to(root).as_posix(),
                    "status": "verified",
                    "detected_format": sig,
                    "size_bytes": meta["size_bytes"],
                    "sha256": digest,
                }
            )
        except (SecurityError, FileNotFoundError, ValueError) as exc:
            blocked_count += 1
            results.append({"ref": ref, "kind": kind, "status": "blocked", "reason": str(exc)})

    return {
        "workspace_root": str(root),
        "checked_count": len(allowed_refs),
        "verified_count": valid_count,
        "blocked_count": blocked_count,
        "assets": results,
    }


def _plans_dir(workspace_root: Path | None = None) -> Path:
    root = (workspace_root or get_settings().workspace_root).resolve()
    return ensure_safe_path(".originspark/plans", root)


def _load_plan(plan_id: str, workspace_root: Path | None = None) -> tuple[Path, dict[str, Any]]:
    if not re.fullmatch(r"plan-[a-z0-9-]+", plan_id.strip()):
        raise SecurityError(f"Invalid plan_id format: {plan_id!r}")
    pdir = _plans_dir(workspace_root)
    plan_file = ensure_safe_path(f"{plan_id.strip()}.json", pdir)
    if not plan_file.is_file():
        raise FileNotFoundError(f"Plan '{plan_id}' not found under {pdir}")
    return plan_file, json.loads(plan_file.read_text(encoding="utf-8"))


def _compute_ready_ids(assignments: list[dict[str, Any]]) -> list[str]:
    done_ok = {"succeeded"}
    status_by_id = {a["assignment_id"]: a["status"] for a in assignments}
    ready: list[str] = []
    for a in assignments:
        if a["status"] in {"planned", "ready"} and all(
            status_by_id.get(dep) in done_ok for dep in a["dependencies"]
        ):
            ready.append(a["assignment_id"])
    return ready


def _slot_applicable(
    workstream_id: str,
    condition: str,
    brief: UniversalProjectBrief,
    mode: OrchestrationMode,
) -> tuple[bool, str]:
    if mode == "focused" and brief.task == "brand-only" and workstream_id in {"WS04", "WS05", "WS06", "WS07", "WS09"}:
        return False, f"Skipped non-brand engineering workstream {workstream_id} in focused brand-only mode."
    req_blob = " ".join(
        [
            brief.requirements,
            brief.brand.business_model or "",
            " ".join(brief.brand.products),
            " ".join(brief.brand.services),
            " ".join(brief.project.pages),
            " ".join(brief.project.roles),
            " ".join(brief.project.integrations),
        ]
    ).lower()

    if condition == "core":
        return True, "core requirement"
    if condition == "full":
        return mode in {"full", "exhaustive"}, "selected in full/exhaustive mode"
    if condition == "exhaustive":
        return mode == "exhaustive", "selected in exhaustive mode"
    if condition.startswith("conditional:"):
        tag = condition.split(":", 1)[1]
        if tag == "ai":
            if mode == "exhaustive" or any(k in req_blob for k in ("ai", "agent", "rag", "chat", "llm", "mcp", "bot")):
                return True, "AI/agent capability requested"
            return False, "No AI/chat/agent functionality requested."
        if tag == "commerce":
            if mode == "exhaustive" or any(k in req_blob for k in ("shop", "ecommerce", "checkout", "payment", "stripe", "enroll", "course", "pricing", "subscription")):
                return True, "Commerce/payment/enrollment capability requested"
            return False, "No commerce or payment workflow requested."
        if tag == "edtech":
            if any(k in req_blob for k in ("course", "edtech", "lms", "student", "certificate", "masterclass", "internship", "education")):
                return True, "Education/learning platform workflow requested"
            if mode == "exhaustive":
                return True, "Domain workflow module slot"
            return False, "Non-EdTech project; vertical EdTech/LMS module omitted."
        if tag == "admin":
            if mode in {"full", "exhaustive"} or any(k in req_blob for k in ("admin", "cms", "dashboard", "portal")):
                return True, "Admin/CMS/dashboard capability requested"
            return False, "No admin/CMS panel requested in focused mode."
    return False, "Not selected."


def _engineering_plan(
    raw_brief: str | dict[str, Any], root: Path, config: Path
) -> dict[str, Any]:
    """Persist the release graph without dispatching any host workers."""
    source = (config / "engineering-plan.json").read_bytes()
    spec = json.loads(source)
    plan_id = f"plan-eng-{uuid.uuid4().hex}"
    assignments = []
    previous_release = []
    current_release = []
    release = None
    for item in spec["items"]:
        if release != item["release"]:
            previous_release = current_release
            current_release = []
            release = item["release"]
        for index, (role, action) in enumerate(spec["steps"]):
            number = len(assignments) + 1
            deps = [f"OS-{number - 1:04}"] if index else list(previous_release)
            aid = f"OS-{number:04}"
            assignments.append({
                "assignment_id": aid, "wave": release, "workstream_name": item["title"],
                "feature": item["id"], "owner_role": role, "objective": action,
                "acceptance": item["accept"], "dependencies": deps,
                "canonical_skill_ids": [], "output_paths": [], "evidence_refs": [],
                "status": "planned" if deps else "ready", "verification": "unstarted",
                "idempotency_keys": [],
            })
        current_release.append(aid)
    if len(assignments) != 1008:
        raise ValueError("Unexpected engineering plan size")
    record = {
        "plan_id": plan_id, "mode": "engineering", "updated_at": datetime.now(UTC).isoformat(),
        "brief": {"brand": {}, "request": raw_brief},
        "brief_hash": hashlib.sha256(json.dumps(raw_brief, sort_keys=True).encode()).hexdigest(),
        "spec_hash": hashlib.sha256(source).hexdigest(),
        "instructions": spec["instructions"], "assignments": assignments,
        "capacity": {"max_roster_capacity": len(assignments), "planned_assignments": len(assignments)},
    }
    target = ensure_safe_path(f"{plan_id}.json", _plans_dir(root))
    write_json_atomic(target, record)
    return {
        "plan_id": plan_id, "mode": "engineering", "capacity": record["capacity"],
        "ready_assignments": _compute_ready_ids(assignments),
        "instructions": spec["instructions"], "plan_file": target.relative_to(root).as_posix(),
    }


def plan_project(
    raw_brief: str | dict[str, Any],
    *,
    policy: dict[str, Any] | None = None,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Persist a customer wave plan or an explicit engineering release plan."""
    settings = get_settings()
    ws_root = (workspace_root or settings.workspace_root).resolve()
    if policy and policy.get("mode") == "engineering":
        return _engineering_plan(raw_brief, ws_root, settings.config_dir)
    brief = parse_universal_brief(raw_brief)

    if policy:
        if policy.get("mode") in {"focused", "full", "exhaustive"}:
            brief.orchestration.mode = policy["mode"]
        if isinstance(policy.get("max_parallel_workers"), int):
            brief.orchestration.max_parallel_workers = max(1, min(12, policy["max_parallel_workers"]))
        if policy.get("host"):
            brief.orchestration.host = str(policy["host"])
        if "allow_external_urls" in policy:
            brief.orchestration.allow_external_urls = bool(policy["allow_external_urls"])

    mode = brief.orchestration.mode
    if policy and isinstance(policy.get("target_assignments"), int) and policy["target_assignments"] >= 100:
        mode = "exhaustive"
        brief.orchestration.mode = "exhaustive"

    asset_refs: list[dict[str, str]] = []
    if brief.brand.logo:
        asset_refs.append({"kind": brief.brand.logo.kind, "ref": brief.brand.logo.ref})
    if brief.brand.banner:
        asset_refs.append({"kind": brief.brand.banner.kind, "ref": brief.brand.banner.ref})
    intake_validation = validate_brand_assets_intake(
        asset_refs,
        policy={"allow_external_urls": brief.orchestration.allow_external_urls},
        workspace_root=ws_root,
    )

    brief_json = brief.model_dump(mode="json")
    brief_hash = hashlib.sha256(json.dumps(brief_json, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    plan_id = f"plan-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"

    all_skills = discover_skills()
    skill_by_id = {s["id"]: s for s in all_skills}
    selected_skills_map: dict[str, str] = {}
    assignments: list[dict[str, Any]] = []
    wave_ids: dict[str, list[str]] = {w: [] for w in ("A", "B", "C", "D", "E", "F")}

    slot_counter = 0
    for ws in WORKSTREAM_ROSTER:
        for slot_slug, objective, skill_ids, wave, output_paths, condition in ws["slots"]:
            include, reason = _slot_applicable(ws["id"], condition, brief, mode)
            if not include:
                continue
            slot_counter += 1
            aid = f"{ws['id']}-{slot_slug}"
            valid_skills: list[str] = []
            for raw_sid in skill_ids:
                canon_id, _ = resolve_skill_alias(raw_sid)
                if canon_id in skill_by_id:
                    valid_skills.append(canon_id)
                    selected_skills_map.setdefault(canon_id, aid)

            # Enforce wave DAG dependencies cleanly: Wave B -> A, C -> B, D -> C, E -> D, F -> E
            assignments.append(
                {
                    "assignment_id": aid,
                    "slot_number": slot_counter,
                    "workstream_id": ws["id"],
                    "workstream_name": ws["name"],
                    "wave": wave,
                    "objective": objective,
                    "canonical_skill_ids": valid_skills,
                    "brief_hash": brief_hash,
                    "dependencies": [],
                    "access_scope": "workspace-read-write" if wave in {"A", "B", "C", "D", "F"} else "read-and-test-only",
                    "output_paths": output_paths,
                    "required_tests": ["verify artifact paths, contrast/schema rules, and zero generic placeholders"],
                    "validation_rubric": f"Deliver verifiable evidence for {slot_slug} strictly matching brief {brief_hash}.",
                    "status": "ready" if wave == "A" else "planned",
                    "verification": "unstarted",
                    "host": brief.orchestration.host or "host-native",
                    "agent_run_id": None,
                    "retries": 0,
                    "evidence_refs": [],
                    "idempotency_keys": [],
                    "failure_reason": None,
                    "selection_reason": reason,
                }
            )
            wave_ids[wave].append(aid)

    # Wire wave DAG predecessors (each assignment in wave W depends on upstream wave anchors, bounded up to 4 IDs)
    prev_wave_map = {"B": "A", "C": "B", "D": "C", "E": "D", "F": "E"}
    for a in assignments:
        prev_w = prev_wave_map.get(a["wave"])
        if prev_w:
            upstream = wave_ids[prev_w]
            if not upstream and prev_w == "A":
                upstream = []
            elif not upstream and prev_w == "B":
                upstream = wave_ids["A"]
            a["dependencies"] = upstream[:4]
        if not a["dependencies"]:
            a["status"] = "ready"

    # Full 267-skill catalog coverage ledger (never drops any canonical skill silently)
    catalog_coverage: list[dict[str, str]] = []
    for s in all_skills:
        sid = s["id"]
        if sid in selected_skills_map:
            catalog_coverage.append(
                {
                    "skill_id": sid,
                    "status": "selected",
                    "assignment_id": selected_skills_map[sid],
                    "reason": "Mapped directly to an active workstream assignment.",
                }
            )
        else:
            catalog_coverage.append(
                {
                    "skill_id": sid,
                    "status": "not_applicable",
                    "assignment_id": "",
                    "reason": f"Not required for current '{mode}' scope ({s['category']}); available on demand via originspark_get_skill.",
                }
            )

    missing_questions: list[str] = []
    if not brief.brand.name:
        missing_questions.append("Confirm exact Brand name spelling before public copy or wordmark generation.")
    if not brief.brand.logo and not brief.brand.banner:
        missing_questions.append("No Logo or Banner supplied: confirm whether to create an original identity from scratch.")

    cliche_issues = contains_generic_ai_cliches(brief.brand.tagline or "")
    if cliche_issues:
        missing_questions.append(f"Supplied tagline triggered anti-generic review ({'; '.join(cliche_issues)}); confirm revision.")

    plan_record = {
        "schemaVersion": "1.0.0",
        "plan_id": plan_id,
        "created_at": datetime.now(UTC).isoformat(),
        "updated_at": datetime.now(UTC).isoformat(),
        "brief_hash": brief_hash,
        "workspace_root": str(ws_root),
        "mode": mode,
        "execution_model": {
            "coordinator": "connected-ai-host",
            "max_parallel_workers": brief.orchestration.max_parallel_workers,
            "delegation_guidance": (
                "Delegate ready assignments in bounded parallel batches using the connected host's native subagent tool. "
                "Report real agent session IDs via originspark_record_result; fall back sequentially if host subagents are unavailable."
            ),
        },
        "intake_summary": {
            "task": brief.task,
            "brand_name": brief.brand.name,
            "tagline": brief.brand.tagline,
            "asset_intake": intake_validation,
            "open_questions": missing_questions,
        },
        "brief": brief_json,
        "capacity": {
            "max_roster_capacity": 120,
            "planned_assignments": len(assignments),
            "unique_skills_selected": len(selected_skills_map),
            "total_catalog_skills": len(all_skills),
        },
        "wave_summary": {w: len(ids) for w, ids in wave_ids.items()},
        "assignments": assignments,
        "catalog_coverage": catalog_coverage,
    }

    plan_file = ensure_safe_path(f"{plan_id}.json", _plans_dir(ws_root))
    write_json_atomic(plan_file, plan_record)

    return {
        "plan_id": plan_id,
        "plan_file": str(plan_file.relative_to(ws_root).as_posix()),
        "brief_hash": brief_hash,
        "mode": mode,
        "execution_model": plan_record["execution_model"],
        "intake_summary": plan_record["intake_summary"],
        "capacity": plan_record["capacity"],
        "wave_summary": plan_record["wave_summary"],
        "ready_assignments": _compute_ready_ids(assignments),
        "assignments_overview": [
            {
                "assignment_id": a["assignment_id"],
                "workstream": a["workstream_name"],
                "wave": a["wave"],
                "status": a["status"],
                "skills": a["canonical_skill_ids"],
                "output_paths": a["output_paths"],
            }
            for a in assignments
        ],
    }


def get_assignment(
    plan_id: str,
    assignment_id: str,
    *,
    include_skill_prompts: bool = True,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Return a single bounded assignment handoff packet with lazy-loaded skill instructions."""
    _, plan = _load_plan(plan_id, workspace_root)
    for a in plan["assignments"]:
        if a["assignment_id"] == assignment_id:
            if plan["mode"] == "engineering":
                return {
                    "plan_id": plan_id, "brief": plan["brief"]["request"], "assignment": a,
                    "instructions": plan["instructions"], "spec_hash": plan["spec_hash"],
                }
            skill_prompts: dict[str, str] = {}
            if include_skill_prompts:
                for sid in a["canonical_skill_ids"]:
                    with contextlib.suppress(FileNotFoundError):
                        skill_prompts[sid] = get_skill_instructions(sid)
            return {
                "plan_id": plan_id,
                "brief_hash": plan["brief_hash"],
                "brand_context": plan["brief"]["brand"],
                "assignment": a,
                "skill_instructions": skill_prompts,
            }
    raise KeyError(f"Assignment '{assignment_id}' not found in plan '{plan_id}'.")


def record_result(
    plan_id: str,
    result: dict[str, Any],
    *,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Record a host-reported execution receipt idempotently with honest status enums."""
    plan_file, plan = _load_plan(plan_id, workspace_root)
    aid = str(result.get("assignment_id", "")).strip()
    status = str(result.get("status", "")).strip().lower()
    allowed_statuses = {"planned", "ready", "running", "succeeded", "failed", "blocked", "skipped", "cancelled"}
    if status not in allowed_statuses:
        raise ValueError(f"Unsupported status '{status}'. Expected one of {sorted(allowed_statuses)}.")

    idem_key = str(result.get("idempotency_key", "")).strip()
    agent_run_id = result.get("agent_run_id")
    evidence_refs = result.get("evidence_refs", [])
    if not isinstance(evidence_refs, list) or not all(
        isinstance(ref, str) and ref.strip() for ref in evidence_refs
    ):
        raise ValueError("evidence_refs must be an array of nonempty file paths.")
    failure_reason = result.get("failure_reason")

    target: dict[str, Any] | None = None
    for a in plan["assignments"]:
        if a["assignment_id"] == aid:
            target = a
            break
    if target is None:
        raise KeyError(f"Assignment '{aid}' not found in plan '{plan_id}'.")

    if idem_key and idem_key in target.get("idempotency_keys", []):
        return {
            "plan_id": plan_id,
            "assignment_id": aid,
            "duplicate_suppressed": True,
            "status": target["status"],
            "verification": target["verification"],
        }

    if plan["mode"] == "engineering":
        if target["status"] not in {"ready", "running", "failed", "blocked"}:
            raise ValueError("Phase is not eligible for a receipt.")
        if status not in {"running", "succeeded", "failed", "blocked"}:
            raise ValueError("Use a running, succeeded, failed or blocked receipt.")
        if status == "succeeded":
            root = (workspace_root or get_settings().workspace_root).resolve()
            if not evidence_refs:
                raise ValueError("Provide phase evidence before advancing.")
            hashes = {}
            for ref in evidence_refs:
                path = ensure_safe_path(ref, root, allow_equal=False)
                if not path.is_file() or not path.stat().st_size or _plans_dir(root) in path.parents:
                    raise ValueError("Evidence must be a nonempty file outside the plan directory.")
                hashes[ref] = sha256_file(path)
            target["evidence_hashes"] = hashes
    if target["status"] == "cancelled":
        raise ValueError("Cancelled assignments cannot accept new receipts.")
    if status == "failed":
        target["retries"] = int(target.get("retries", 0)) + 1
    target["status"] = status
    target["verification"] = "host-reported" if status == "succeeded" else status
    if agent_run_id:
        target["agent_run_id"] = str(agent_run_id)
    if result.get("host"):
        target["host"] = str(result["host"])
    # Each receipt supersedes the previous attempt's artifacts.
    target["evidence_refs"] = list(dict.fromkeys(evidence_refs))
    if failure_reason:
        target["failure_reason"] = str(failure_reason)
    if idem_key:
        target.setdefault("idempotency_keys", []).append(idem_key)

    # Promote newly unblocked downstream assignments to 'ready'
    ready_now = set(_compute_ready_ids(plan["assignments"]))
    for a in plan["assignments"]:
        if a["assignment_id"] in ready_now and a["status"] == "planned":
            a["status"] = "ready"

    plan["updated_at"] = datetime.now(UTC).isoformat()
    write_json_atomic(plan_file, plan)

    return {
        "plan_id": plan_id,
        "assignment_id": aid,
        "duplicate_suppressed": False,
        "status": target["status"],
        "verification": target["verification"],
        "ready_next": sorted(ready_now),
    }


def get_plan_status(
    plan_id: str,
    *,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Return accurate counts distinguishing planned, started, host-reported, failed, and blocked tasks."""
    _, plan = _load_plan(plan_id, workspace_root)
    return _summarize_plan(plan_id, plan)


def _summarize_plan(plan_id: str, plan: dict[str, Any]) -> dict[str, Any]:
    counts: dict[str, int] = {
        "planned": 0,
        "ready": 0,
        "running": 0,
        "succeeded": 0,
        "failed": 0,
        "blocked": 0,
        "skipped": 0,
        "cancelled": 0,
    }
    host_sessions: set[str] = set()
    evidence: list[dict[str, Any]] = []
    blockers: list[dict[str, Any]] = []

    for a in plan["assignments"]:
        st = a["status"]
        counts[st] = counts.get(st, 0) + 1
        if a.get("agent_run_id"):
            host_sessions.add(str(a["agent_run_id"]))
        if a.get("evidence_refs"):
            evidence.append(
                {
                    "assignment_id": a["assignment_id"],
                    "verification": a["verification"],
                    "evidence_refs": a["evidence_refs"],
                }
            )
        if st in {"failed", "blocked", "skipped", "cancelled"}:
            blockers.append(
                {
                    "assignment_id": a["assignment_id"],
                    "status": st,
                    "reason": a.get("failure_reason") or f"Assignment is {st}.",
                }
            )

    return {
        "plan_id": plan_id,
        "mode": plan["mode"],
        "updated_at": plan["updated_at"],
        "capacity": plan["capacity"],
        "progress": {
            "total_assignments": len(plan["assignments"]),
            "started_or_finished": len(plan["assignments"]) - counts["planned"] - counts["ready"],
            "distinct_host_agent_sessions": len(host_sessions),
            **counts,
        },
        "ready_next": _compute_ready_ids(plan["assignments"]),
        "evidence": evidence,
        "blockers": blockers,
    }


def review_plan(
    plan_id: str,
    *,
    evidence_refs: list[str] | None = None,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Perform independent quality gate review across ledger completeness and workspace artifacts."""
    root = (workspace_root or get_settings().workspace_root).resolve()
    _, plan = _load_plan(plan_id, workspace_root=root)
    status_snapshot = _summarize_plan(plan_id, plan)
    blockers = status_snapshot["blockers"]
    verified_files: list[dict[str, Any]] = []
    missing_files: list[str] = []
    references: dict[str, Path | None] = {}

    def inspect_file(ref: str) -> Path | None:
        if ref in references:
            return references[ref]
        try:
            path = ensure_safe_path(ref, root, allow_equal=False)
            if path.is_file() and (size := path.stat().st_size) > 0:
                verified_files.append(
                    {
                        "ref": ref,
                        "signature": detect_file_signature(path),
                        "size_bytes": size,
                        "sha256": sha256_file(path),
                    }
                )
                references[ref] = path
                return path
        except (SecurityError, OSError, RuntimeError, ValueError):
            pass
        references[ref] = None
        missing_files.append(ref)
        return None

    for ref in evidence_refs or []:
        inspect_file(ref)

    for assignment in plan["assignments"]:
        if assignment["status"] != "succeeded":
            continue
        refs = assignment.get("evidence_refs")
        paths: set[Path] = set()
        if isinstance(refs, list):
            for ref in refs:
                if not isinstance(ref, str) or not ref.strip():
                    paths.clear()
                    break
                if (path := inspect_file(ref)) is not None:
                    if plan["mode"] == "engineering" and (
                        assignment.get("evidence_hashes", {}).get(ref) != sha256_file(path)
                    ):
                        blockers.append({"assignment_id": assignment["assignment_id"],
                                         "status": "unverified", "reason": "Evidence changed"})
                    paths.add(path)

        unmet: list[str] = []
        for output in assignment.get("output_paths", []):
            try:
                expected = ensure_safe_path(output, root, allow_equal=False)
                if output.endswith("/"):
                    if any(expected in path.parents for path in paths):
                        continue
                elif expected in paths:
                    continue
            except (SecurityError, OSError, RuntimeError, ValueError):
                pass
            unmet.append(output)

        if not paths or unmet:
            blockers.append({
                "assignment_id": assignment["assignment_id"],
                "status": "unverified",
                "reason": "Provide nonempty files covering every declared output.",
                "unverified_outputs": unmet,
            })

    progress = status_snapshot["progress"]
    complete = progress["total_assignments"] > 0 and progress["succeeded"] == progress["total_assignments"]
    gate_passed = complete and not blockers and not missing_files

    return {
        "plan_id": plan_id,
        "gate_passed": gate_passed,
        "classification": "validated" if gate_passed else ("blocked" if blockers or missing_files else "incomplete"),
        "progress": status_snapshot["progress"],
        "verified_evidence_files": verified_files,
        "missing_or_unsafe_evidence": missing_files,
        "blockers": blockers,
        "note": "Review checks receipt coverage and file presence. Artifact quality requires separate validation.",
    }


def cancel_plan(
    plan_id: str,
    *,
    reason: str = "Cancelled by caller.",
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Cancel unfinished assignments in a plan atomically."""
    plan_file, plan = _load_plan(plan_id, workspace_root)
    cancelled_count = 0
    for a in plan["assignments"]:
        if a["status"] in {"planned", "ready", "running"} or (
            plan["mode"] == "engineering" and a["status"] in {"blocked", "failed"}
        ):
            a["status"] = "cancelled"
            a["verification"] = "cancelled"
            a["failure_reason"] = reason
            cancelled_count += 1
    plan["updated_at"] = datetime.now(UTC).isoformat()
    write_json_atomic(plan_file, plan)
    return {
        "plan_id": plan_id,
        "status": "cancelled",
        "cancelled_assignments": cancelled_count,
        "reason": reason,
    }
