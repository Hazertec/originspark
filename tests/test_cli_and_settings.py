"""CLI commands, category filters, skill installation, and settings discovery tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from originspark_mcp.cli import main
from originspark_mcp.configuration.settings import Settings, find_repo_root, get_settings


def test_settings_env_overrides_and_root_discovery(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ORIGINSPARK_PORT", "9123")
    monkeypatch.setenv("ORIGINSPARK_WORKSPACE", str(tmp_path))
    get_settings.cache_clear()
    s = Settings.from_defaults()
    assert s.port == 9123
    assert s.workspace_root == tmp_path.resolve()
    assert (find_repo_root() / "skills").is_dir()
    get_settings.cache_clear()


def test_cli_commands_and_json_output(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    assert main(["list", "--json"]) == 0
    list_out = json.loads(capsys.readouterr().out)
    assert list_out["count"] == 267

    assert main(["list", "--category", "branding", "--json"]) == 0
    list_brand = json.loads(capsys.readouterr().out)
    assert list_brand["count"] == 150

    assert main(["list", "--category", "web", "--json"]) == 0
    list_web = json.loads(capsys.readouterr().out)
    assert list_web["count"] == 115

    assert main(["--json", "search", "wcag"]) == 0
    search_out = json.loads(capsys.readouterr().out)
    assert any(s["id"] in {"quality-studio", "colour-accessibility", "brand-accessibility"} for s in search_out["skills"])

    assert main(["info", "brand-architect", "--json"]) == 0
    info_out = json.loads(capsys.readouterr().out)
    assert info_out["metadata"]["id"] == "brand-architect"

    assert main(["init", str(tmp_path), "--json"]) == 0
    init_out = json.loads(capsys.readouterr().out)
    assert init_out["initialized"] is True

    # Client MCP install/update/uninstall
    assert main(["install", "--client", "vscode", "--target", str(tmp_path), "--json"]) == 0
    install_out = json.loads(capsys.readouterr().out)
    assert (tmp_path / ".vscode" / "mcp.json").is_file()
    assert install_out["installed"] is True

    assert main(["update", "--client", "vscode", "--target", str(tmp_path), "--json"]) == 0
    capsys.readouterr()

    assert main(["uninstall", "--client", "vscode", "--target", str(tmp_path), "--json"]) == 0
    uninstall_out = json.loads(capsys.readouterr().out)
    assert uninstall_out["uninstalled"] is True

    # Skill pack install/uninstall
    assert main(["install", "logo-studio", "--target", str(tmp_path), "--json"]) == 0
    sk_install = json.loads(capsys.readouterr().out)
    assert sk_install["skills"] == ["logo-studio"]
    assert (tmp_path / ".originspark" / "skills" / "logo-studio" / "SKILL.md").is_file()

    assert main(["uninstall", "logo-studio", "--target", str(tmp_path), "--yes", "--json"]) == 0
    sk_un = json.loads(capsys.readouterr().out)
    assert sk_un["removed"] == ["logo-studio"]

    assert main(["validate", "branding", "--json"]) == 0
    val_out = json.loads(capsys.readouterr().out)
    assert val_out["valid"] is True
    assert val_out["checked"] == 150

    assert main(["doctor", "--json"]) == 0
    doc_out = json.loads(capsys.readouterr().out)
    assert doc_out["healthy"] is True
    assert doc_out["totalSkills"] == 267

    assert main(["config", "--json"]) == 0
    cfg_out = json.loads(capsys.readouterr().out)
    assert cfg_out["budgets"]["svgSymbol"] == 10240
