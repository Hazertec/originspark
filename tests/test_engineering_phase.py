import json
import unittest
from pathlib import Path

from originspark_mcp.prompts.engineering import render_phase

CONFIG = Path(__file__).resolve().parents[1] / "config"


class EngineeringPhaseTests(unittest.TestCase):
    def test_complete_coverage(self):
        data = json.loads((CONFIG / "engineering-plan.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["steps"]), 12)
        self.assertEqual(len(data["items"]), 84)
        ids = {item["id"] for item in data["items"]}
        self.assertEqual(ids, {f"{n:03}" for n in range(1, 81)} | {"B1", "B2", "B3", "B4"})
        for n in range(1, 1009):
            packet = render_phase(CONFIG, str(n))
            self.assertIn(f"slot OS-{n:04}", packet)
            self.assertIn(data["items"][(n - 1) // 12]["accept"], packet)

    def test_invalid_phase(self):
        for value in ("", "0", "-1", "1009", "1.0", " 1", "1\n", "01", "abc"):
            with self.assertRaises(ValueError):
                render_phase(CONFIG, value)
