"""Read-only engineering packets. No worker creation or state changes."""

import json
import re
from pathlib import Path


def render_phase(config_dir: Path, phase: str) -> str:
    if not isinstance(phase, str) or not re.fullmatch(r"[1-9][0-9]{0,3}", phase):
        raise ValueError("Use a phase ID from 1 to 1008")
    plan = json.loads((config_dir / "engineering-plan.json").read_text(encoding="utf-8"))
    number = int(phase)
    item_idx, step_idx = divmod(number - 1, len(plan["steps"]))
    if item_idx >= len(plan["items"]):
        raise ValueError("Phase outside engineering plan")
    item = plan["items"][item_idx]
    owner, action = plan["steps"][step_idx]
    return "\n".join([
        plan["instructions"],
        f"Phase {number} | slot OS-{number:04} | release {item['release']}",
        f"{item['id']} {item['title']} | {owner}",
        f"Action: {action}",
        f"Acceptance: {item['accept']}",
        f"Prerequisite: {dependency(plan, item_idx, step_idx, number)}",
    ])


def dependency(plan: dict, item_idx: int, step_idx: int, number: int) -> str:
    if step_idx:
        return str(number - 1)
    release = plan["items"][item_idx]["release"]
    return f"entry review for {release} and applicable upstream contracts"
