"""MCPServer setup supporting stdio and Starlette streamable-http with /health."""

from __future__ import annotations

import logging
import sys
from typing import Literal

import uvicorn
from mcp.server import MCPServer
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse

from originspark_mcp import __version__
from originspark_mcp.configuration.settings import get_settings
from originspark_mcp.orchestrator.registry import JobManager, discover_skills
from originspark_mcp.prompts.register_prompts import register_prompts
from originspark_mcp.resources.register_resources import register_resources
from originspark_mcp.tools.register_tools import register_tools


def _configure_stderr_logging(level_name: str) -> None:
    """Route diagnostic logs strictly to stderr so stdio MCP JSON-RPC stays clean."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    root_logger.addHandler(handler)
    root_logger.setLevel(level)


def create_mcp_server() -> MCPServer:
    """Instantiate and wire OriginSpark-MCP with all 12 tools, 5 resources, and 2 prompts."""
    settings = get_settings()
    _configure_stderr_logging(settings.log_level)

    server = MCPServer(
        name="origin-spark-mcp",
        title="OriginSpark-MCP",
        version=__version__,
        description=(
            "Universal Brand Identity, 150 Branding Specialists & 115 Web Specialists "
            "Multi-Agent Orchestration MCP Server by Hazer Tec."
        ),
        instructions=(
            "When the user invokes 'Create using OriginSpark' (or 'build with Origin Spark' / 'audit using originspark') "
            "and provides requirements, logo/banner paths, tagline, and brand details:\n"
            "1. Call `originspark_plan_project` with the user's brief (use `mode: 'exhaustive'` when 100+ bounded host subagents are requested and supported by the host).\n"
            "2. Validate supplied brand files with `originspark_validate_assets` or `analyze_brand_input`, and generate full `public/brand/` + `brand-source/` + Brand Guidelines PDF assets with `generate_brand_assets` when building brand deliverables.\n"
            "3. Fetch each ready assignment on demand using `originspark_get_assignment` rather than dumping all 267 prompts at once. Delegate disjoint ready slots in bounded batches (Waves A-F) using the host's native subagent capability when available, or sequentially if subagents are unavailable.\n"
            "4. Log actual host agent session IDs and file evidence with `originspark_record_result`, verify asset quality with `validate_brand_outputs_tool`, and run `originspark_review` before concluding.\n"
            "5. Strict anti-generic policy: preserve supplied logos/taglines verbatim, derive all colour/typography/UI decisions from the actual brand, and never fabricate files, test runs, analytics, or subagent executions."
        ),
        website_url="https://originspark.hazer.in",
        log_level=None,
    )

    job_manager = JobManager()
    register_tools(server, job_manager)
    register_resources(server)
    register_prompts(server)

    @server.custom_route("/health", methods=["GET"], name="health")
    async def health(_request: Request) -> JSONResponse:
        skills = discover_skills(settings.skills_dir)
        return JSONResponse(
            {
                "status": "ok",
                "service": "origin-spark-mcp",
                "version": __version__,
                "vendor": "Hazer Tec.",
                "skill_count": len(skills),
                "skills": [s["id"] for s in skills],
            }
        )

    return server


def create_http_app(*, mcp_path: str = "/mcp", host: str = "127.0.0.1") -> Starlette:
    """Build the Starlette ASGI app serving Streamable HTTP ``/mcp`` and ``GET /health``."""
    server = create_mcp_server()
    return server.streamable_http_app(streamable_http_path=mcp_path, host=host)


def run_server(
    *,
    transport: Literal["stdio", "streamable-http"] = "stdio",
    host: str | None = None,
    port: int | None = None,
    mcp_path: str | None = None,
) -> None:
    """Run the OriginSpark-MCP server using ``stdio`` or ``streamable-http``."""
    settings = get_settings()
    _configure_stderr_logging(settings.log_level)

    if transport == "stdio":
        server = create_mcp_server()
        server.run(transport="stdio")
        return

    if transport == "streamable-http":
        bind_host = host or settings.host
        bind_port = port or settings.port
        path = mcp_path or settings.mcp_path
        app = create_http_app(mcp_path=path, host=bind_host)
        uvicorn.run(app, host=bind_host, port=bind_port, log_config=None)
        return

    raise ValueError(f"Unsupported transport '{transport}'. Use 'stdio' or 'streamable-http'.")
