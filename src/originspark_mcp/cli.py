"""OriginSpark-MCP CLI supporting skill management, branding orchestration, and MCP server."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from originspark_mcp import __vendor__, __version__
from originspark_mcp.configuration.settings import find_repo_root, get_settings, load_defaults
from originspark_mcp.orchestrator.registry import (
    discover_skills,
    get_skill_details,
    list_skill_categories,
    resolve_skill_dir,
    search_skills,
    validate_skill,
)
from originspark_mcp.storage.workspace import write_json_atomic


def _emit(payload: Any, *, as_json: bool, plain_text: str | None = None) -> int:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    elif plain_text is not None:
        print(plain_text)
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def _client_config_targets(target_dir: Path, client: str) -> list[tuple[Path, str]]:
    """Return (config_path, top_key) pairs for supported MCP clients."""
    mapping = {
        "claude": (target_dir / ".mcp.json", "mcpServers"),
        "antigravity": (target_dir / "mcp_config.json", "mcpServers"),
        "cursor": (target_dir / ".cursor" / "mcp.json", "mcpServers"),
        "vscode": (target_dir / ".vscode" / "mcp.json", "servers"),
        "codex": (target_dir / ".codex" / "mcp.json", "mcpServers"),
        "generic": (target_dir / "mcp_config.json", "mcpServers"),
    }
    if client == "all":
        deduped: list[tuple[Path, str]] = []
        seen: set[Path] = set()
        for pair in mapping.values():
            if pair[0] not in seen:
                seen.add(pair[0])
                deduped.append(pair)
        return deduped
    if client not in mapping:
        raise ValueError(
            f"Unknown client '{client}'. Choose from: claude, antigravity, cursor, vscode, codex, generic, all."
        )
    return [mapping[client]]


def _entry_for_key(top_key: str, launcher: str = "pip") -> dict[str, Any]:
    if launcher == "npx":
        base = {"command": "npx", "args": ["-y", f"origin-spark-mcp@{__version__}", "serve"]}
    elif launcher == "uvx":
        base = {"command": "uvx", "args": ["origin-spark-mcp", "serve", "--transport", "stdio"]}
    elif launcher == "source":
        base = {
            "command": "python",
            "args": ["-m", "originspark_mcp.server.app", "--transport", "stdio"],
        }
    else:
        base = {"command": "originspark-mcp", "args": ["serve", "--transport", "stdio"]}

    if top_key == "servers":
        return {"type": "stdio", **base}
    return base


def _cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.path or ".").expanduser().resolve()
    jobs_dir = target / ".originspark" / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = target / ".originspark" / "config.json"
    if not cfg_path.exists() or args.force:
        write_json_atomic(cfg_path, load_defaults(find_repo_root()))
    payload = {"initialized": True, "workspace": str(target), "config_path": str(cfg_path)}
    return _emit(payload, as_json=args.json, plain_text=f"Initialized OriginSpark workspace at {target}")


def _cmd_list(args: argparse.Namespace) -> int:
    category = getattr(args, "category", None)
    skills = discover_skills(category=category)
    lines = [f"- {s['id']} [{s['category']}] ({s['version']}): {s['summary']}" for s in skills]
    return _emit(
        {"count": len(skills), "category": category, "skills": skills},
        as_json=args.json,
        plain_text="\n".join(lines),
    )


def _cmd_search(args: argparse.Namespace) -> int:
    category = getattr(args, "category", None)
    limit = getattr(args, "limit", None)
    matches = search_skills(args.query, category=category, limit=limit)
    lines = [f"- {s['id']} [{s['category']}]: {s['summary']}" for s in matches] or ["No matching skills found."]
    return _emit(
        {"query": args.query, "category": category, "count": len(matches), "skills": matches},
        as_json=args.json,
        plain_text="\n".join(lines),
    )


def _cmd_info(args: argparse.Namespace) -> int:
    if args.skill_id:
        details = get_skill_details(args.skill_id)
        return _emit(details, as_json=args.json)
    skills = discover_skills()
    payload = {
        "name": "origin-spark-mcp",
        "displayName": "OriginSpark-MCP",
        "version": __version__,
        "vendor": __vendor__,
        "founder": "Akash DV",
        "license": "MIT",
        "homepage": "https://originspark.hazer.in",
        "repository": "https://github.com/Hazertec/originspark",
        "repoRoot": str(find_repo_root()),
        "totalSkills": len(skills),
        "categories": list_skill_categories(),
        "skills": [s["id"] for s in skills],
    }
    return _emit(
        payload,
        as_json=args.json,
        plain_text=f"OriginSpark-MCP v{__version__} by {__vendor__} ({len(skills)} skills, {payload['homepage']})",
    )


def _install_skill_pack(spec: str, target_dir: Path) -> list[str]:
    """Install a skill ID or category into ``<target_dir>/.originspark/skills/``."""
    dest_base = target_dir / ".originspark" / "skills"
    dest_base.mkdir(parents=True, exist_ok=True)
    matched = discover_skills(category=spec)
    if not matched:
        matched = [{"id": spec, "path": str(resolve_skill_dir(spec))}]
    installed_ids: list[str] = []
    for item in matched:
        src = Path(item["path"])
        dst = dest_base / item["id"]
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        installed_ids.append(item["id"])
    return installed_ids


def _cmd_install(args: argparse.Namespace) -> int:
    target = Path(args.target or ".").expanduser().resolve()
    skill_or_cat = getattr(args, "target_spec", None)
    if skill_or_cat:
        installed = _install_skill_pack(skill_or_cat, target)
        return _emit(
            {
                "installed": True,
                "mode": "skills",
                "spec": skill_or_cat,
                "count": len(installed),
                "skills": installed,
                "destination": str(target / ".originspark" / "skills"),
            },
            as_json=args.json,
            plain_text=f"Installed {len(installed)} skill(s) into {target / '.originspark' / 'skills'}",
        )

    launcher = getattr(args, "launcher", "auto")
    if launcher == "auto":
        launcher = "pip"

    updated: list[str] = []
    backups: list[str] = []
    diffs: list[dict[str, Any]] = []
    for cfg_path, top_key in _client_config_targets(target, args.client):
        existing: dict[str, Any] = {}
        existed = cfg_path.is_file()
        if existed:
            bak = cfg_path.with_name(f"{cfg_path.name}.bak")
            shutil.copy2(cfg_path, bak)
            backups.append(str(bak))
            try:
                existing = json.loads(cfg_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                existing = {}
        section = dict(existing.get(top_key, {}))
        entry = _entry_for_key(top_key, launcher=launcher)
        diffs.append({"file": str(cfg_path), "had_previous": existed, "added_or_updated": {"originspark": entry}})
        section["originspark"] = entry
        existing[top_key] = section
        write_json_atomic(cfg_path, existing)
        updated.append(str(cfg_path))

    installed_rules: list[str] = []
    if getattr(args, "with_rules", False):
        hosts_src = find_repo_root() / "integrations" / "hosts"
        if hosts_src.is_dir():
            rules_dest = target / ".originspark" / "hosts"
            rules_dest.mkdir(parents=True, exist_ok=True)
            for md_file in sorted(hosts_src.glob("*.md")):
                dst = rules_dest / md_file.name
                shutil.copy2(md_file, dst)
                installed_rules.append(str(dst))

    return _emit(
        {
            "installed": True,
            "mode": "client",
            "client": args.client,
            "launcher": launcher,
            "files": updated,
            "backups": backups,
            "rules_files": installed_rules,
            "diff_summary": diffs,
        },
        as_json=args.json,
        plain_text="\n".join([*(f"Updated {f}" for f in updated), *(f"Installed host adapter {r}" for r in installed_rules)]),
    )


def _cmd_uninstall(args: argparse.Namespace) -> int:
    target = Path(args.target or ".").expanduser().resolve()
    skill_or_cat = getattr(args, "target_spec", None)
    if skill_or_cat:
        dest_base = target / ".originspark" / "skills"
        removed: list[str] = []
        candidates = [s["id"] for s in discover_skills(category=skill_or_cat)] or [skill_or_cat]
        for sid in candidates:
            dst = dest_base / sid
            if dst.is_dir():
                shutil.rmtree(dst)
                removed.append(sid)
        return _emit(
            {"uninstalled": True, "mode": "skills", "removed": removed},
            as_json=args.json,
            plain_text=f"Removed {len(removed)} skill(s) from {dest_base}",
        )

    modified: list[str] = []
    for cfg_path, top_key in _client_config_targets(target, args.client):
        if not cfg_path.is_file():
            continue
        try:
            existing = json.loads(cfg_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        section = dict(existing.get(top_key, {}))
        if "originspark" in section:
            del section["originspark"]
            existing[top_key] = section
            write_json_atomic(cfg_path, existing)
            modified.append(str(cfg_path))
    return _emit(
        {"uninstalled": True, "mode": "client", "client": args.client, "files": modified},
        as_json=args.json,
        plain_text="\n".join(f"Removed originspark from {f}" for f in modified) or "No installed originspark entries found.",
    )


def _cmd_update(args: argparse.Namespace) -> int:
    return _cmd_install(args)


def _cmd_validate(args: argparse.Namespace) -> int:
    if args.brand_dir:
        from originspark_mcp.services.quality_studio import validate_brand_outputs

        report = validate_brand_outputs(args.brand_dir)
        _emit(
            report,
            as_json=args.json,
            plain_text=f"Brand QA: {'PASSED' if report['passed'] else 'FAILED'} ({report['passed_files']}/{report['total_files']} files)",
        )
        return 0 if report["passed"] else 1

    target = args.skill_id
    if not target:
        skill_ids = [s["id"] for s in discover_skills()]
    else:
        cat_matches = discover_skills(category=target)
        skill_ids = [s["id"] for s in cat_matches] if cat_matches else [target]

    results = [validate_skill(sid) for sid in skill_ids]
    all_ok = all(r["valid"] for r in results)
    payload = {"valid": all_ok, "checked": len(results), "results": results}
    _emit(
        payload,
        as_json=args.json,
        plain_text=f"Skill validation: {'PASSED' if all_ok else 'FAILED'} ({len(results)} checked)",
    )
    return 0 if all_ok else 1


def _cmd_doctor(args: argparse.Namespace) -> int:
    import importlib.util

    from originspark_mcp.services.quality_studio import audit_plugin_security

    root = find_repo_root()
    deps = {}
    for mod in ("mcp", "pydantic", "defusedxml", "PIL", "numpy", "reportlab", "starlette", "uvicorn"):
        deps[mod] = importlib.util.find_spec(mod) is not None

    skills = discover_skills()
    skill_checks = [validate_skill(s["id"]) for s in skills]
    sec_audit = audit_plugin_security(root)
    healthy = all(deps.values()) and all(s["valid"] for s in skill_checks) and sec_audit["passed"]
    payload = {
        "healthy": healthy,
        "version": __version__,
        "python": sys.version.split()[0],
        "repoRoot": str(root),
        "totalSkills": len(skills),
        "categories": len(list_skill_categories()),
        "dependencies": deps,
        "skillsValid": all(s["valid"] for s in skill_checks),
        "securityAuditPassed": sec_audit["passed"],
    }
    _emit(payload, as_json=args.json, plain_text=f"Doctor: {'HEALTHY' if healthy else 'UNHEALTHY'} ({len(skills)} skills, repoRoot={root})")
    return 0 if healthy else 1


def _cmd_serve(args: argparse.Namespace) -> int:
    from originspark_mcp.server.app import run_server

    run_server(
        transport=args.transport,
        host=args.host,
        port=args.port,
        mcp_path=args.mcp_path,
    )
    return 0


def _cmd_config(args: argparse.Namespace) -> int:
    settings = get_settings()
    payload = {
        "repoRoot": str(settings.repo_root),
        "workspaceRoot": str(settings.workspace_root),
        "categories": list_skill_categories(settings.skills_dir),
        "server": {
            "transport": settings.transport,
            "host": settings.host,
            "port": settings.port,
            "mcpPath": settings.mcp_path,
            "logLevel": settings.log_level,
        },
        "budgets": settings.budgets.model_dump(),
        "security": settings.security.model_dump(),
        "quality": settings.quality.model_dump(),
    }
    return _emit(payload, as_json=args.json)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="originspark-mcp",
        description="OriginSpark-MCP: Universal Brand Identity, 150+ Branding Skills, Digital Assets & Brand QA.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--json", action="store_true", default=False, help="Output structured JSON")

    sub = parser.add_subparsers(dest="command")

    p_init = sub.add_parser("init", help="Initialize an OriginSpark workspace directory")
    p_init.add_argument("path", nargs="?", default=".", help="Workspace path")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing config.json")
    p_init.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    p_list = sub.add_parser("list", help="List available brand and QA skills")
    p_list.add_argument("--category", default=None, help="Filter by category or domain (e.g., branding, strategy, logo-graphic-design)")
    p_list.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    p_search = sub.add_parser("search", help="Search skills by keyword or trigger")
    p_search.add_argument("query", help="Search query")
    p_search.add_argument("--category", default=None, help="Optional category or domain filter")
    p_search.add_argument("--limit", type=int, default=None, help="Maximum results")
    p_search.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    p_info = sub.add_parser("info", help="Show plugin or skill details")
    p_info.add_argument("skill_id", nargs="?", help="Optional skill ID")
    p_info.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    for cmd_name, help_msg in (
        ("install", "Install skill pack or MCP client configuration"),
        ("uninstall", "Remove installed skill pack or MCP client configuration"),
        ("update", "Update installed skill pack or MCP client configuration"),
    ):
        p_client = sub.add_parser(cmd_name, help=help_msg)
        p_client.add_argument("target_spec", nargs="?", default=None, help="Optional skill ID or category (e.g., branding, logo-studio)")
        p_client.add_argument(
            "--client",
            default="claude",
            choices=["claude", "antigravity", "cursor", "vscode", "codex", "generic", "all"],
        )
        p_client.add_argument(
            "--launcher",
            default="auto",
            choices=["auto", "npx", "pip", "uvx", "source"],
            help="Server launcher command to emit in client config",
        )
        p_client.add_argument(
            "--with-rules",
            action="store_true",
            help="Also install opt-in host adapter instructions under .originspark/hosts/",
        )
        p_client.add_argument("--target", default=".", help="Target project directory")
        p_client.add_argument("--yes", action="store_true", help="Confirm removal without prompting")
        p_client.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    p_val = sub.add_parser("validate", help="Validate skills, categories, or generated brand output directory")
    p_val.add_argument("skill_id", nargs="?", help="Optional skill ID or category (e.g., branding)")
    p_val.add_argument("--brand-dir", help="Validate a generated public/brand output directory")
    p_val.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    p_doc = sub.add_parser("doctor", help="Run environment, skill, and security diagnostics")
    p_doc.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    p_srv = sub.add_parser("serve", help="Start the OriginSpark-MCP server")
    p_srv.add_argument("--transport", default="stdio", choices=["stdio", "streamable-http"])
    p_srv.add_argument("--host", default=None, help="Bind host for streamable-http")
    p_srv.add_argument("--port", type=int, default=None, help="Bind port for streamable-http")
    p_srv.add_argument("--mcp-path", default=None, help="HTTP endpoint path (default /mcp)")
    p_srv.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    p_cfg = sub.add_parser("config", help="Show active OriginSpark-MCP configuration")
    p_cfg.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Output structured JSON")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    handlers = {
        "init": _cmd_init,
        "list": _cmd_list,
        "search": _cmd_search,
        "info": _cmd_info,
        "install": _cmd_install,
        "uninstall": _cmd_uninstall,
        "update": _cmd_update,
        "validate": _cmd_validate,
        "doctor": _cmd_doctor,
        "serve": _cmd_serve,
        "config": _cmd_config,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
