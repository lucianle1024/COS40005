"""Synthetic examples only; no private reference or participant data required."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from report_adapter import evaluate_report


class ReportAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "truth.json"
        self.truth = {"scenario_id": "demo", "truth_iocs": [
            {"type": "domain", "value": "alpha.example"},
            {"type": "ip", "value": "192.0.2.10"}]}
        self.scenario = {"id": "demo", "version": "1.0", "evidence": [{"id": "EVENT-1"}]}
        self.items = [{"type": "domain", "value": "ALPHA[.]EXAMPLE.", "evidence_ids": ["EVENT-1"]}]
        self.human = {"id": "demo-run", "case_id": "demo", "case_version": "1.0", "mode": "A",
                      "status": "finalised", "findings": {"reported_iocs": self.items}}
        self.ai = {"condition": "B", "scenario_id": "demo", "scenario_version": "1.0",
                   "model": "synthetic-model", "prompt_version": "condition-b-v2",
                   "run_duration_ms": 1250, "reported_iocs": copy.deepcopy(self.items)}
        self.types = {"ip", "domain", "md5", "sha1", "sha256"}
        self.write_truth()

    def write_truth(self):
        self.path.write_text(json.dumps(self.truth), encoding="utf-8")
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()

    def evaluate(self, report=None, **overrides):
        kwargs = dict(scenario=self.scenario, truth_path=self.path, reference_sha256=self.digest,
                      rubric_version="synthetic-v1", supported_types=self.types)
        kwargs.update(overrides)
        return evaluate_report(self.human if report is None else report, **kwargs)

    def event(self, kind, ms, event_id="e1"):
        return {"session_id": "demo-run", "event_id": event_id, "event_type": kind,
                "elapsed_ms": ms, "metadata": {"report_id": "demo-run"} if kind == "submit" else {}}

    def test_a_scores_with_existing_scorer(self):
        r = self.evaluate()
        self.assertEqual((r["tp"], r["fp"], r["fn"]), (1, 0, 1))
        self.assertAlmostEqual(r["f1"], 2/3)
        self.assertEqual(r["reference_sha256"], self.digest)
        self.assertEqual(r["evidence_ids"], ["EVENT-1"])
        self.assertIsNone(r["duration_seconds"])

    def test_c_uses_measured_events(self):
        self.human["mode"] = "C"
        r = self.evaluate(events=[self.event("triage_marked", 30000), self.event("submit", 95000, "e2")])
        self.assertEqual((r["duration_seconds"], r["first_triage_seconds"]), (95, 30))

    def test_b_runtime_is_separate(self):
        r = self.evaluate(self.ai, run_id="ai-demo")
        self.assertAlmostEqual(r["f1"], 2/3)
        self.assertEqual(r["ai_runtime_seconds"], 1.25)
        self.assertIsNone(r["duration_seconds"])
        self.assertIsNone(r["first_triage_seconds"])

    def test_b_requires_run_id(self):
        with self.assertRaises(ValueError): self.evaluate(self.ai)

    def test_empty_report_is_not_missing(self):
        self.human["findings"]["reported_iocs"] = []
        self.assertEqual(self.evaluate()["f1"], 0)

    def test_missing_list_rejected(self):
        del self.human["findings"]["reported_iocs"]
        with self.assertRaises(ValueError): self.evaluate()

    def test_invalid_list_rejected(self):
        self.human["findings"]["reported_iocs"] = "alpha.example"
        with self.assertRaises(ValueError): self.evaluate()

    def test_active_session_rejected(self):
        self.human["status"] = "active"
        with self.assertRaises(ValueError): self.evaluate()

    def test_wrong_hash_rejected(self):
        with self.assertRaises(ValueError): self.evaluate(reference_sha256="0"*64)

    def test_wrong_case_rejected(self):
        self.human["case_id"] = "different"
        with self.assertRaises(ValueError): self.evaluate()

    def test_wrong_version_rejected(self):
        self.human["case_version"] = "2.0"
        with self.assertRaises(ValueError): self.evaluate()

    def test_wrong_truth_case_rejected(self):
        self.truth["scenario_id"] = "different"
        self.write_truth()
        with self.assertRaises(ValueError): self.evaluate()

    def test_unknown_evidence_rejected(self):
        self.items[0]["evidence_ids"] = ["EVENT-99"]
        with self.assertRaises(ValueError): self.evaluate()

    def test_missing_evidence_rejected(self):
        self.items[0]["evidence_ids"] = []
        with self.assertRaises(ValueError): self.evaluate()

    def test_b_v1_sha1_coverage_rejected(self):
        self.truth["truth_iocs"].append({"type": "sha1", "value": "a"*40})
        self.write_truth()
        self.ai["prompt_version"] = "condition-b-v1"
        with self.assertRaisesRegex(ValueError, "cannot represent"): self.evaluate(self.ai, run_id="ai-demo")

    def test_b_v2_v3_and_v4_support_sha1(self):
        self.truth["truth_iocs"].append({"type": "sha1", "value": "a"*40})
        self.write_truth()
        for prompt_version in ("condition-b-v2", "condition-b-v3", "condition-b-v4"):
            report = copy.deepcopy(self.ai)
            report["prompt_version"] = prompt_version
            report["reported_iocs"].append(
                {"type": "sha1", "value": "a"*40, "evidence_ids": ["EVENT-1"]}
            )
            result = self.evaluate(report, run_id="ai-demo")
            self.assertEqual(result["tp"], 2)
            self.assertEqual(result["evidence_ids"], ["EVENT-1"])


    def test_a_sha1_coverage_rejected(self):
        self.truth["truth_iocs"].append({"type": "sha1", "value": "a"*40})
        self.write_truth()
        with self.assertRaises(ValueError): self.evaluate(supported_types={"ip", "domain"})

    def test_missing_capabilities_rejected(self):
        with self.assertRaises(ValueError): self.evaluate(supported_types=None)

    def test_wrong_session_events_rejected(self):
        event = self.event("triage_marked", 20)
        event["session_id"] = "other"
        with self.assertRaises(ValueError): self.evaluate(events=[event])

    def test_a_ai_exposure_rejected(self):
        with self.assertRaises(ValueError): self.evaluate(events=[self.event("ai_suggestion_shown", 20)])

    def test_b_events_rejected(self):
        with self.assertRaises(ValueError): self.evaluate(self.ai, run_id="ai-demo", events=[self.event("submit", 100)])

    def test_invalid_ai_runtime_rejected(self):
        self.ai["run_duration_ms"] = -1
        with self.assertRaises(ValueError): self.evaluate(self.ai, run_id="ai-demo")

    def test_unknown_b_prompt_rejected(self):
        self.ai["prompt_version"] = "unreviewed"
        with self.assertRaises(ValueError): self.evaluate(self.ai, run_id="ai-demo")

    def test_invalid_b_prompt_version_type_rejected(self):
        self.ai["prompt_version"] = []
        with self.assertRaisesRegex(ValueError, "Unreviewed Condition B prompt version"):
            self.evaluate(self.ai, run_id="ai-demo")


if __name__ == "__main__":
    unittest.main()
