"""MCP tools (25), resources, prompts, path confinement, and ASGI /health route tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from originspark_mcp.configuration.settings import get_settings
from originspark_mcp.security.guardrails import SecurityError
from originspark_mcp.server.app import create_http_app, create_mcp_server


@pytest.mark.asyncio
async def test_mcp_surface_counts_and_execution(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ORIGINSPARK_WORKSPACE", str(tmp_path))
    get_settings.cache_clear()

    server = create_mcp_server()
    tools = await server.list_tools()
    resources = await server.list_resources()
    templates = await server.list_resource_templates()
    prompts = await server.list_prompts()

    tool_names = {t.name for t in tools}
    assert tool_names == {
        "list_skills",
        "search_skills_tool",
        "get_skill",
        "get_skill_prompt",
        "validate_skill",
        "get_job_status",
        "cancel_job",
        "analyze_brand_input",
        "generate_brand_assets",
        "package_brand_assets",
        "validate_brand_outputs_tool",
        "audit_plugin_security_tool",
        "list_brand_skills",
        "search_brand_skills",
        "get_brand_skill",
        "get_brand_prompt",
        "analyze_brand_assets",
        "create_brand_brief",
        "recommend_brand_strategy",
        "create_brand_workflow",
        "generate_asset_manifest",
        "validate_brand_identity",
        "audit_brand_consistency",
        "validate_brand_assets",
        "evaluate_brand_quality",
        "list_web_skills",
        "search_web_skills",
        "get_web_prompt",
        "recommend_web_strategy",
        "create_web_workflow",
        "originspark_info",
        "originspark_list_skills",
        "originspark_get_skill",
        "originspark_plan_project",
        "originspark_get_assignment",
        "originspark_validate_assets",
        "originspark_record_result",
        "originspark_status",
        "originspark_review",
        "originspark_cancel",
    }

    resource_uris = {str(r.uri) for r in resources}
    template_uris = {str(t.uri_template) for t in templates}
    assert {
        "originspark://config/defaults",
        "originspark://skills/registry",
        "originspark://brand/manifest",
        "originspark://brand/tokens",
        "originspark://catalog/summary",
        "originspark://catalog/source-map",
    }.issubset(resource_uris)
    assert "originspark://skills/{skill_id}/instructions" in template_uris

    prompt_names = {p.name for p in prompts}
    assert prompt_names == {"brand_identity_workflow", "quality_gate_review", "create_using_originspark"}

    # Path confinement test on analyze_brand_input
    with pytest.raises((SecurityError, Exception)) as exc_info:
        await server.call_tool("analyze_brand_input", {"source_path": "../../etc/passwd"})
    assert "escapes" in str(exc_info.value).lower() or "traversal" in str(exc_info.value).lower()

    # Valid tool calls
    listed = await server.call_tool("list_brand_skills", {"category": "branding"})
    assert listed is not None
    info_res = await server.call_tool("originspark_info", {})
    assert info_res is not None
    alias_res = await server.call_tool("originspark_get_skill", {"skill_id": "logo-design"})
    assert alias_res is not None
    get_settings.cache_clear()


def test_http_app_health_and_mcp_routes() -> None:
    app = create_http_app(mcp_path="/mcp", host="127.0.0.1")
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["service"] == "origin-spark-mcp"
        assert body["version"] == "1.0.0"
        assert body["skill_count"] == 267
        assert {"brand-studio", "quality-studio", "logo-architect", "brand-quality-control", "web-architect", "production-readiness"}.issubset(set(body["skills"]))

        mcp_probe = client.get("/mcp")
        assert mcp_probe.status_code != 404
        assert json.dumps(body)
