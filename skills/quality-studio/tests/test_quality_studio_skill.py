"""Skill contract test for quality-studio."""

from __future__ import annotations

from originspark_mcp.orchestrator.registry import validate_skill
from originspark_mcp.services.quality_studio import audit_plugin_security


def test_quality_studio_skill_and_audit() -> None:
    report = validate_skill("quality-studio")
    assert report["valid"] is True
    audit = audit_plugin_security()
    assert audit["passed"] is True
