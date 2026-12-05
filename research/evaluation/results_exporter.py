"""SCRUM-60 learning draft: export synthetic SQLite sessions through the scorer.

Only explicitly synthetic fixtures are supported. Not a research data exporter.
"""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from metric_scoring import IOC_TYPES
from report_adapter import evaluate_report, required_text, typed_iocs


def export_scores(db_path, *, scenario, truth_path, reference_sha256, rubric_version):
    """Read one synthetic case/version and return eligible scores plus exclusions."""
    if not isinstance(scenario, dict):
        raise ValueError("Invalid scenario")
    case_id = required_text(scenario.get("id"), "scenario id")
    version = required_text(scenario.get("version"), "scenario version")
    required_text(rubric_version, "rubric version")
    raw = Path(truth_path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != reference_sha256:
        raise ValueError("Reference hash mismatch")
    truth = json.loads(raw)
    if (not case_id.startswith("synthetic_") or scenario.get("synthetic_only") is not True
            or not isinstance(truth, dict) or truth.get("synthetic_only") is not True):
        raise ValueError("Only explicitly synthetic fixtures are supported")
    if (truth.get("scenario_id"), truth.get("scenario_version")) != (case_id, version):
        raise ValueError("Reference scenario/version mismatch")
    typed_iocs(truth.get("truth_iocs"))
    ids = [required_text(item.get("id"), "evidence ID") for item in scenario["evidence"]]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Expected unique scenario evidence IDs")

    scores, unavailable = [], []
    path = Path(db_path).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")  # Consistent snapshot across session and event reads.
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "investigation_sessions" not in tables:
            raise ValueError("No investigation_sessions table")
        sessions = db.execute("SELECT id, case_id, case_version, mode, status, findings "
                              "FROM investigation_sessions ORDER BY id").fetchall()
        if any((s["case_id"], s["case_version"]) != (case_id, version) for s in sessions):
            raise ValueError("Database must contain only the selected synthetic case/version")
        has_events = "telemetry_events" in tables
        for row in sessions:
            session = dict(row)
            sid, mode = session["id"], session["mode"]
            exclusion = {"session_id": sid, "condition": mode}
            if session["status"] != "finalised":
                unavailable.append({**exclusion, "reason": "not_finalised"})
                continue
            try:
                findings = json.loads(session["findings"])
                if not isinstance(findings, dict):
                    raise ValueError("Invalid findings")
            except (ValueError, TypeError):
                unavailable.append({**exclusion, "reason": "invalid_or_missing_findings"})
                continue
            if not isinstance(findings.get("reported_iocs"), list):
                unavailable.append({**exclusion, "reason": "missing_or_invalid_ioc_list"})
                continue
            if mode not in {"A", "B", "C"} or (mode == "B" and findings.get("condition") != "B"):
                unavailable.append({**exclusion, "reason": "invalid_condition"})
                continue
            session["findings"] = findings
            try:
                events = []
                if has_events:
                    for event in db.execute("SELECT event_id, session_id, event_type, elapsed_ms, metadata_json "
                                            "FROM telemetry_events WHERE session_id=? ORDER BY elapsed_ms,event_id", (sid,)):
                        item = dict(event)
                        item["metadata"] = json.loads(item.pop("metadata_json"))
                        if not isinstance(item["metadata"], dict):
                            raise ValueError("Invalid metadata")
                        if type(item["elapsed_ms"]) is not int or item["elapsed_ms"] < 0:
                            raise ValueError("Invalid elapsed time")
                        events.append(item)
                    submits = [e["elapsed_ms"] for e in events if e["event_type"] == "submit"]
                    if submits and any(e["elapsed_ms"] > min(submits) for e in events):
                        raise ValueError("Event after submission")
                result = evaluate_report(findings if mode == "B" else session,
                                         scenario=scenario, truth_path=truth_path,
                                         reference_sha256=reference_sha256, rubric_version=rubric_version,
                                         supported_types=IOC_TYPES, events=events, run_id=sid if mode == "B" else None)
            except (ValueError, TypeError, KeyError):
                # Don't expose raw findings or exception messages in the export.
                unavailable.append({**exclusion, "reason": "adapter_or_telemetry_rejected"})
                continue
            # Retain numeric metrics/provenance, never raw findings or reference values.
            result.pop("evidence_ids", None)
            scores.append(result)
    return {"synthetic_only": True, "scores": scores, "unavailable": unavailable,
            "coverage": {"total_sessions": len(sessions), "scored": len(scores),
                         "unavailable": len(unavailable), "telemetry_table_present": has_events}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--truth", required=True, type=Path)
    parser.add_argument("--reference-sha256", required=True)
    parser.add_argument("--rubric-version", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    scenario = json.loads(args.scenario.read_text(encoding="utf-8"))
    result = export_scores(args.db, scenario=scenario, truth_path=args.truth,
                           reference_sha256=args.reference_sha256, rubric_version=args.rubric_version)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(result["coverage"]))


if __name__ == "__main__":
    main()
