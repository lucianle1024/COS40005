"""Synthetic tests; no real participant records, private references or live AI."""
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from statistical_analysis import inspect_database, paired_anova, summarize


def row(session, mode, f1, **extra):
    return {"session_id": session, "condition": mode, "scenario_id": "synthetic_case",
            "scenario_version": "1.0", "reference_sha256": "a" * 64,
            "rubric_version": "synthetic-v1", "f1": f1, **extra}


def bundle(*rows, **extra):
    return {"synthetic_only": True, "scores": list(rows), **extra}


def metric(data, name="f1", mode="A"):
    return next(r for r in summarize(data) if r["metric"] == name and r["condition"] == mode)


class StatisticsTests(unittest.TestCase):
    def test_mean_median_sd_and_missing(self):
        result = metric(bundle(row("1", "A", 0), row("2", "A", 1), row("3", "A", None)))
        self.assertEqual((result["total"], result["n"], result["missing"]), (3, 2, 1))
        self.assertEqual((result["mean"], result["median"]), (.5, .5))
        self.assertAlmostEqual(result["sd"], 2 ** -.5)

    def test_all_missing_not_zero(self):
        result = metric(bundle(row("1", "A", None)))
        self.assertEqual(result["n"], 0)
        self.assertIsNone(result["mean"])
        self.assertIsNone(result["sd"])

    def test_single_value_sd_missing(self):
        self.assertIsNone(metric(bundle(row("1", "A", .5)))["sd"])

    def test_case_version_and_hash_separate(self):
        result = summarize(bundle(row("1", "A", 0), row("2", "A", 1, scenario_version="2"),
                                  row("3", "A", .5, reference_sha256="b" * 64)))
        self.assertEqual(len([r for r in result if r["metric"] == "f1"]), 3)

    def test_model_separate_and_runtime_not_human_time(self):
        data = bundle(row("1", "B", .5, model="m1", prompt_version="v1", ai_runtime_seconds=5),
                      row("2", "B", .8, model="m2", prompt_version="v1", ai_runtime_seconds=9))
        result = summarize(data)
        self.assertEqual(len([r for r in result if r["metric"] == "f1"]), 2)
        self.assertNotIn("duration_seconds", {r["metric"] for r in result})

    def test_b_human_timing_rejected(self):
        with self.assertRaises(ValueError):
            summarize(bundle(row("1", "B", .5, model="m", prompt_version="v1", duration_seconds=2)))

    def test_bad_scores_rejected(self):
        for value in (-1, 1.1, True, float("nan"), float("inf"), "0.5"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                summarize(bundle(row("1", "A", value)))

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            summarize(bundle(row("1", "A", .5), row("1", "C", .6)))

    def test_non_synthetic_rejected(self):
        with self.assertRaises(ValueError):
            summarize(bundle(row("1", "A", .5), synthetic_only=False))

    @staticmethod
    def paired_data():
        rows = []
        for i, (a, c) in enumerate([(0, .25), (0, .5), (0, .75)]):
            rows.extend([row(f"a{i}", "A", a, participant_id=f"demo{i}"),
                         row(f"c{i}", "C", c, participant_id=f"demo{i}")])
        rows.append(row("unpaired", "A", .5, participant_id="demo4"))
        return bundle(*rows, design="paired_ac")

    def test_paired_anova_known_f(self):
        result = paired_anova(self.paired_data())
        self.assertEqual((result["complete_pairs"], result["incomplete_pairs"], result["df2"]), (3, 1, 2))
        self.assertAlmostEqual(result["f"], 12)
        if result["p"] is not None:
            self.assertAlmostEqual(result["p"], 0.0741799002274485)

    def test_paired_requires_explicit_design(self):
        data = self.paired_data()
        del data["design"]
        with self.assertRaises(ValueError):
            paired_anova(data)

    def test_paired_repeated_participant_rejected(self):
        data = self.paired_data()
        data["scores"].append(row("extra", "A", .5, participant_id="demo0"))
        with self.assertRaises(ValueError):
            paired_anova(data)

    def test_paired_mixed_reference_rejected(self):
        data = self.paired_data()
        data["scores"][0]["reference_sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            paired_anova(data)

    def test_paired_mixed_model_setup_rejected(self):
        data = self.paired_data()
        data["scores"][1]["model"] = "different"
        with self.assertRaises(ValueError):
            paired_anova(data)

    def test_paired_insufficient_or_zero_variance(self):
        data = self.paired_data()
        self.assertEqual(paired_anova(bundle(*data["scores"][:2], design="paired_ac"))["status"],
                         "insufficient_pairs")
        for r in data["scores"]:
            if r["condition"] == "C":
                r["f1"] = .5
        self.assertEqual(paired_anova(data)["status"], "zero_difference_variance")

    def test_read_only_database_coverage(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "synthetic.sqlite3"
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("CREATE TABLE investigation_sessions (id TEXT, mode TEXT, status TEXT, findings TEXT)")
                conn.executemany("INSERT INTO investigation_sessions VALUES (?,?,?,?)", [
                    ("1", "A", "finalised", json.dumps({"reported_iocs": []})),
                    ("2", "C", "finalised", json.dumps({"reasoning": "synthetic"})),
                    ("3", "A", "active", None)])
            before = db.read_bytes()
            result = inspect_database(db)
            self.assertEqual((result["finalised_ac"], result["ac_with_typed_list"]), (2, 1))
            self.assertIsNone(result["ac_with_submit"])
            self.assertFalse(result["scores_extracted"])
            self.assertEqual(before, db.read_bytes())
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("CREATE TABLE telemetry_events (session_id TEXT, event_type TEXT)")
                conn.executemany("INSERT INTO telemetry_events VALUES (?,?)", [("1", "submit"), ("3", "submit")])
            self.assertEqual(inspect_database(db)["ac_with_submit"], 1)

    def test_cli_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "scores.json"
            target = Path(folder) / "summary.csv"
            source.write_text(json.dumps(self.paired_data()), encoding="utf-8")
            result = subprocess.run([sys.executable, str(Path(__file__).with_name("statistical_analysis.py")),
                                     "--scores", str(source), "--csv", str(target)],
                                    capture_output=True, text=True, check=True)
            self.assertTrue(json.loads(result.stdout)["synthetic_only"])
            content = target.read_text(encoding="utf-8")
            self.assertIn("scenario_id,scenario_version", content)
            self.assertIn("synthetic_only", content)


if __name__ == "__main__":
    unittest.main()
