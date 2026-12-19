"""Skill contract test for brand-studio."""

from __future__ import annotations

from originspark_mcp.orchestrator.registry import get_skill_details, validate_skill


def test_brand_studio_skill_valid() -> None:
    report = validate_skill("brand-studio")
    assert report["valid"] is True
    details = get_skill_details("brand-studio")
    assert "input.schema.json" in details["files"]["schemas"]
    assert "output.schema.json" in details["files"]["schemas"]
