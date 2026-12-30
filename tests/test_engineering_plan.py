import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from originspark_mcp.orchestrator import master_orchestrator as engine


class EngineeringPlanTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        settings = SimpleNamespace(config_dir=Path(__file__).resolve().parents[1] / "config")
        with patch.object(engine, "get_settings", return_value=settings):
            self.plan = engine.plan_project(
                "OriginSpark development", policy={"mode": "engineering"}, workspace_root=self.root
            )
        self.pid = self.plan["plan_id"]
        self.evidence = self.root / "baseline.txt"
        self.evidence.write_text("Fixture baseline", encoding="utf-8")

    def receipt(self, aid, refs):
        return engine.record_result(self.pid, {
            "assignment_id": aid, "status": "succeeded", "agent_run_id": "test-worker",
            "evidence_refs": refs, "idempotency_key": aid,
        }, workspace_root=self.root)

    def test_graph(self):
        data = json.loads((self.root / self.plan["plan_file"]).read_text(encoding="utf-8"))
        self.assertEqual(len(data["assignments"]), 1008)
        seen = set()
        for task in data["assignments"]:
            self.assertTrue(set(task["dependencies"]) <= seen)
            seen.add(task["assignment_id"])
        self.assertEqual(len(seen), 1008)
        first = engine.get_assignment(self.pid, "OS-0061", workspace_root=self.root)
        self.assertEqual(first["assignment"]["dependencies"],
                         ["OS-0012", "OS-0024", "OS-0036", "OS-0048", "OS-0060"])

    def test_receipts_and_drift(self):
        with self.assertRaises(ValueError):
            self.receipt("OS-0002", ["baseline.txt"])
        with self.assertRaises(ValueError):
            self.receipt("OS-0001", [])
        result = self.receipt("OS-0001", ["baseline.txt"])
        self.assertIn("OS-0002", result["ready_next"])
        self.assertTrue(self.receipt("OS-0001", ["baseline.txt"])["duplicate_suppressed"])
        status = engine.get_plan_status(self.pid, workspace_root=self.root)
        self.assertEqual(status["progress"]["distinct_host_agent_sessions"], 1)
        self.evidence.write_text("Changed", encoding="utf-8")
        report = engine.review_plan(self.pid, workspace_root=self.root)
        self.assertFalse(report["gate_passed"])
        self.assertEqual(report["blockers"][0]["reason"], "Evidence changed")
        engine.cancel_plan(self.pid, workspace_root=self.root)
        with self.assertRaises(ValueError):
            self.receipt("OS-0002", ["baseline.txt"])
