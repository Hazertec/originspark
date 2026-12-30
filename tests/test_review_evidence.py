"""Regression tests for mandatory assignment evidence and cancellations."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from originspark_mcp.orchestrator.master_orchestrator import cancel_plan, record_result, review_plan


class ReviewEvidenceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.plan_id = "plan-review"
        self.path = self.root / ".originspark" / "plans" / "plan-review.json"
        self.path.parent.mkdir(parents=True)
        self.file = self.root / "notes.md"
        self.file.write_text("Approved draft", encoding="utf-8")
        self.assignment = {
            "assignment_id": "first",
            "dependencies": [],
            "status": "succeeded",
            "output_paths": ["notes.md"],
            "verification": "host-reported",
            "evidence_refs": ["notes.md"],
        }
        self.save(self.assignment)

    def save(self, *assignments):
        plan = {"mode": "focused", "capacity": {}, "updated_at": "", "assignments": assignments}
        self.path.write_text(json.dumps(plan), encoding="utf-8")

    def review(self, **kwargs):
        return review_plan(self.plan_id, workspace_root=self.root, **kwargs)

    def test_only_successful_nonempty_plans_pass(self):
        self.save()
        self.assertFalse(self.review()["gate_passed"])
        for status in ("planned", "ready", "running", "blocked", "failed", "skipped", "cancelled"):
            with self.subTest(status=status):
                self.save(dict(self.assignment, status=status))
                self.assertFalse(self.review()["gate_passed"])

    def test_automatic_receipt_verification(self):
        review = self.review()
        self.assertTrue(review["gate_passed"])
        self.assertEqual(review["verified_evidence_files"][0]["ref"], "notes.md")
        self.file.write_bytes(b"")
        self.assertFalse(self.review()["gate_passed"])
        self.file.unlink()
        self.assertEqual(self.review()["missing_or_unsafe_evidence"], ["notes.md"])

    def test_extra_evidence_cannot_replace_assignment_evidence(self):
        second = dict(self.assignment, assignment_id="second", evidence_refs=[])
        self.save(self.assignment, second)
        review = self.review(evidence_refs=["notes.md"])
        self.assertFalse(review["gate_passed"])
        self.assertEqual(review["blockers"][0]["assignment_id"], "second")

    def test_output_directory_requires_child_artifact(self):
        self.save(dict(self.assignment, output_paths=["assets/"]))
        self.assertFalse(self.review()["gate_passed"])
        (self.root / "assets").mkdir()
        self.save(dict(self.assignment, output_paths=["assets/"], evidence_refs=["assets/"]))
        self.assertFalse(self.review()["gate_passed"])
        self.file.rename(self.root / "assets" / "notes.md")
        self.save(dict(self.assignment, output_paths=["assets/"], evidence_refs=["assets/notes.md"]))
        self.assertTrue(self.review()["gate_passed"])

    def test_unavailable_or_unsafe_extra_evidence(self):
        for ref in ("../outside", "unknown", "."):
            self.assertFalse(self.review(evidence_refs=[ref])["gate_passed"])

    def test_cancelled_assignment_rejects_late_success(self):
        self.save(dict(self.assignment, status="running"))
        cancel_plan(self.plan_id, workspace_root=self.root)
        with self.assertRaises(ValueError):
            record_result(self.plan_id, self.assignment, workspace_root=self.root)
        self.assertFalse(self.review()["gate_passed"])

    def test_receipt_cannot_reuse_stale_artifact(self):
        with self.assertRaises(ValueError):
            record_result(self.plan_id, {"assignment_id": "first"}, workspace_root=self.root)
        record_result(self.plan_id, {"assignment_id": "first", "status": "succeeded"}, workspace_root=self.root)
        self.assertFalse(self.review()["gate_passed"])
        with self.assertRaises(ValueError):
            record_result(
                self.plan_id,
                dict(self.assignment, evidence_refs="notes.md"),
                workspace_root=self.root,
            )
