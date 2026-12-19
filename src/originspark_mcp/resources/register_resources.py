"""Register the 5 OriginSpark-MCP resources and templates."""

from __future__ import annotations

import json
from pathlib import Path

from mcp.server import MCPServer

from originspark_mcp.configuration.settings import get_settings, load_defaults
from originspark_mcp.orchestrator.registry import (
    discover_skills,
    get_skill_instructions,
    load_aliases,
    load_source_map,
)


def _find_latest_guideline_file(filename: str) -> Path | None:
    """Locate a generated brand guideline artifact in workspace or repo fallback."""
    settings = get_settings()
    candidates = [
        settings.workspace_root / "public" / "brand" / "guidelines" / filename,
        settings.workspace_root / ".originspark",
        settings.repo_root / "brand-source" / "editable" / "brand-identity-spec.json",
    ]
    for candidate in candidates:
        if candidate.is_file() and candidate.name == filename:
            return candidate
        if candidate.is_dir():
            found = sorted(candidate.rglob(filename), key=lambda p: p.stat().st_mtime, reverse=True)
            if found:
                return found[0]
    return None


def register_resources(server: MCPServer) -> None:
    """Register all 5 MCP resources/templates on ``server``."""

    @server.resource(
        "originspark://config/defaults",
        name="defaults_config",
        description="Default OriginSpark-MCP configuration, security limits, and byte budgets.",
        mime_type="application/json",
    )
    def config_defaults() -> str:
        settings = get_settings()
        return json.dumps(load_defaults(settings.repo_root), indent=2)

    @server.resource(
        "originspark://skills/registry",
        name="skills_registry",
        description="Canonical OriginSpark-MCP brand and quality skill registry.",
        mime_type="application/json",
    )
    def skills_registry() -> str:
        settings = get_settings()
        reg_path = settings.config_dir / "skill-registry.json"
        if reg_path.is_file():
            return reg_path.read_text(encoding="utf-8")
        return json.dumps({"skills": discover_skills(settings.skills_dir)}, indent=2)

    @server.resource(
        "originspark://skills/{skill_id}/instructions",
        name="skill_instructions",
        description="Canonical SKILL.md workflow instructions for a given OriginSpark skill ID.",
        mime_type="text/markdown",
    )
    def skill_instructions(skill_id: str) -> str:
        settings = get_settings()
        return get_skill_instructions(skill_id, settings.skills_dir)

    @server.resource(
        "originspark://brand/manifest",
        name="brand_manifest",
        description="Latest generated brand asset-manifest.json or baseline brand specification.",
        mime_type="application/json",
    )
    def brand_manifest() -> str:
        manifest = _find_latest_guideline_file("asset-manifest.json")
        if manifest is not None:
            return manifest.read_text(encoding="utf-8")
        settings = get_settings()
        baseline = settings.repo_root / "brand-source" / "editable" / "brand-identity-spec.json"
        if baseline.is_file():
            return baseline.read_text(encoding="utf-8")
        return json.dumps({"status": "no_brand_manifest_generated_yet"}, indent=2)

    @server.resource(
        "originspark://brand/tokens",
        name="brand_tokens",
        description="Latest generated design-tokens.json or baseline palette specification.",
        mime_type="application/json",
    )
    def brand_tokens() -> str:
        tokens = _find_latest_guideline_file("design-tokens.json")
        if tokens is not None:
            return tokens.read_text(encoding="utf-8")
        settings = get_settings()
        baseline = settings.repo_root / "brand-source" / "editable" / "brand-identity-spec.json"
        if baseline.is_file():
            data = json.loads(baseline.read_text(encoding="utf-8"))
            return json.dumps({"brand": data.get("brand_name"), "palette": data.get("palette"), "typography": data.get("typography")}, indent=2)
        return json.dumps({"status": "no_brand_tokens_generated_yet"}, indent=2)

    @server.resource(
        "originspark://catalog/summary",
        name="catalog_summary",
        description="Build-time derived summary of canonical skill counts, domains, and aliases.",
        mime_type="application/json",
    )
    def catalog_summary() -> str:
        settings = get_settings()
        skills = discover_skills(settings.skills_dir)
        aliases = load_aliases(settings.skills_dir)
        domains: dict[str, int] = {}
        categories: dict[str, int] = {}
        for s in skills:
            d = str(s.get("domain", "studio"))
            c = str(s.get("category", "uncategorized"))
            domains[d] = domains.get(d, 0) + 1
            categories[c] = categories.get(c, 0) + 1
        return json.dumps(
            {
                "canonical_total": len(skills),
                "domains": domains,
                "categories": categories,
                "alias_count": len(aliases),
            },
            indent=2,
        )

    @server.resource(
        "originspark://catalog/source-map",
        name="catalog_source_map",
        description="Provenance ledger mapping brand/, web/, studio/, and legacy/ IDs to canonical skills.",
        mime_type="application/json",
    )
    def catalog_source_map() -> str:
        settings = get_settings()
        src_map = load_source_map(settings.skills_dir)
        if src_map:
            return json.dumps(src_map, indent=2)
        return json.dumps({"status": "source_map_not_generated"}, indent=2)
