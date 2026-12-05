"""Synthetic SQLite-to-adapter-to-statistics integration tests."""
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from results_exporter import export_scores
from statistical_analysis import summarize

HERE = Path(__file__).resolve().parent
MIGRATION = HERE.parents[1] / "src/backend/app/db/migrations/001_telemetry.sql"


class ResultsExporterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "synthetic.sqlite3"
        self.truth = self.root / "truth.json"
        self.case = {"id": "synthetic_export", "version": "1.0", "synthetic_only": True,
                     "evidence": [{"id": "EVENT-1"}]}
        self.reference = {"scenario_id": self.case["id"], "scenario_version": "1.0",
                          "synthetic_only": True, "truth_iocs": [{"type": "sha1", "value": "a"*40}]}
        self.truth.write_text(json.dumps(self.reference), encoding="utf-8")
        self.digest = hashlib.sha256(self.truth.read_bytes()).hexdigest()
        self.items = [{"type": "sha1", "value": "a"*40, "evidence_ids": ["EVENT-1"]}]
        with closing(sqlite3.connect(self.db)) as db, db:
            db.executescript(MIGRATION.read_text(encoding="utf-8"))

    def sql(self, sql, args=()):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute(sql, args)

    def session(self, sid, mode="A", report=None, status="finalised", version="1.0"):
        if report is None:
            report = {"reported_iocs": self.items}
        self.sql("INSERT INTO investigation_sessions(id,case_id,case_version,mode,status,started_at,findings) "
                 "VALUES(?,?,?,?,?,?,?)", (sid, self.case["id"], version, mode, status,
                                           "2026-12-05T00:00:00Z", json.dumps(report)))

    def event(self, sid, kind, ms, metadata):
        self.sql("INSERT INTO telemetry_events VALUES(?,?,?,?,?,?,?)",
                 (sid+kind, sid, kind, "2026-12-05T00:00:00Z", ms, None, json.dumps(metadata)))

    def b_report(self, prompt="condition-b-v2"):
        return {"condition": "B", "scenario_id": self.case["id"], "scenario_version": "1.0",
                "model": "synthetic-model", "prompt_version": prompt,
                "run_duration_ms": 1200, "reported_iocs": self.items}

    def run_export(self, **overrides):
        kwargs = dict(scenario=self.case, truth_path=self.truth, reference_sha256=self.digest,
                      rubric_version="synthetic-v1")
        kwargs.update(overrides)
        return export_scores(self.db, **kwargs)

    def test_ac_and_b_flow_into_statistics(self):
        self.session("a", "A")
        self.event("a", "triage_marked", 1000, {"classification": "suspicious"})
        self.event("a", "submit", 5000, {"report_id": "a"})
        self.session("b", "B", self.b_report())
        self.session("c", "C", {"reported_iocs": []})
        result = self.run_export()
        a, b, c = result["scores"]
        self.assertEqual((a["f1"], a["duration_seconds"], a["first_triage_seconds"]), (1, 5, 1))
        self.assertEqual((b["f1"], b["ai_runtime_seconds"], b["duration_seconds"]), (1, 1.2, None))
        self.assertEqual((c["f1"], c["duration_seconds"]), (0, None))
        self.assertEqual(result["coverage"]["scored"], 3)
        self.assertEqual(len(summarize(result)), 14)
        self.assertNotIn("a"*40, json.dumps(result))
        self.assertNotIn("EVENT-1", json.dumps(result))

    def test_missing_and_active_are_not_zero(self):
        self.session("missing", report={"reasoning": "not an IOC list"})
        self.session("active", status="active")
        self.session("bad", report={"reported_iocs": None})
        result = self.run_export()
        self.assertEqual(result["scores"], [])
        self.assertEqual(result["coverage"]["unavailable"], 3)
        self.assertEqual({r["reason"] for r in result["unavailable"]},
                         {"not_finalised", "missing_or_invalid_ioc_list"})

    def test_legacy_b_is_excluded_for_sha1_reference(self):
        self.session("b", "B", self.b_report("condition-b-v1"))
        self.assertEqual(self.run_export()["unavailable"][0]["reason"], "adapter_or_telemetry_rejected")

    def test_wrong_b_identity_and_mode_rejected(self):
        self.session("b", "B", {**self.b_report(), "scenario_version": "2.0"})
        self.session("bad", "B")
        self.assertEqual(self.run_export()["coverage"]["unavailable"], 2)

    def test_unknown_evidence_is_excluded(self):
        self.session("a", report={"reported_iocs": [{**self.items[0], "evidence_ids": ["EVENT-9"]}]})
        self.assertEqual(self.run_export()["coverage"]["unavailable"], 1)

    def test_missing_telemetry_table_keeps_timing_null(self):
        self.session("a")
        self.sql("DROP TABLE telemetry_events")
        result = self.run_export()
        self.assertFalse(result["coverage"]["telemetry_table_present"])
        self.assertEqual(result["scores"][0]["f1"], 1)
        self.assertIsNone(result["scores"][0]["duration_seconds"])

    def test_wrong_submit_id_rejected(self):
        self.session("a")
        self.event("a", "submit", 5000, {"report_id": "different"})
        self.assertEqual(self.run_export()["coverage"]["unavailable"], 1)

    def test_event_after_submit_rejected(self):
        self.session("a")
        self.event("a", "submit", 5000, {"report_id": "a"})
        self.event("a", "click", 6000, {})
        self.assertEqual(self.run_export()["coverage"]["unavailable"], 1)

    def test_b_events_and_a_ai_exposure_rejected(self):
        self.session("a")
        self.session("b", "B", self.b_report())
        self.event("a", "ai_suggestion_shown", 1000, {})
        self.event("b", "click", 1000, {})
        self.assertEqual(self.run_export()["coverage"]["unavailable"], 2)

    def test_malformed_json_excluded_without_leaking_content(self):
        self.session("a")
        self.sql("UPDATE investigation_sessions SET findings=? WHERE id='a'", ("not-json-private-text",))
        result = self.run_export()
        self.assertEqual(result["unavailable"][0]["reason"], "invalid_or_missing_findings")
        self.assertNotIn("not-json-private-text", json.dumps(result))

    def test_invalid_event_metadata_rejected(self):
        self.session("a")
        self.event("a", "submit", 5000, ["not-an-object"])
        self.assertEqual(self.run_export()["coverage"]["unavailable"], 1)

    def test_wrong_hash_rejected_even_with_no_sessions(self):
        with self.assertRaisesRegex(ValueError, "Reference hash mismatch"):
            self.run_export(reference_sha256="0"*64)

    def test_non_synthetic_and_mixed_version_rejected(self):
        with self.assertRaisesRegex(ValueError, "synthetic"):
            self.run_export(scenario={**self.case, "synthetic_only": False})
        self.session("a", version="2.0")
        with self.assertRaisesRegex(ValueError, "case/version"):
            self.run_export()

    def test_read_only_and_no_missing_db_creation(self):
        self.session("a")
        before = self.db.read_bytes()
        self.run_export()
        self.assertEqual(self.db.read_bytes(), before)
        self.db.unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_export()
        self.assertFalse(self.db.exists())

    def test_cli_export_and_no_overwrite(self):
        self.session("a")
        scenario_path = self.root / "scenario.json"
        scenario_path.write_text(json.dumps(self.case), encoding="utf-8")
        output = self.root / "scores.json"
        cmd = [sys.executable, str(HERE / "results_exporter.py"), "--db", str(self.db),
               "--scenario", str(scenario_path), "--truth", str(self.truth),
               "--reference-sha256", self.digest, "--rubric-version", "synthetic-v1", "--output", str(output)]
        run = subprocess.run(cmd, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(run.stdout)["scored"], 1)
        self.assertEqual(json.loads(output.read_text())["scores"][0]["f1"], 1)
        before = output.read_bytes()
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
