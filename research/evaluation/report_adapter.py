"""Research-only draft adapter. Validate synthetic inputs before integration."""
import hashlib
import json
from pathlib import Path

from metric_scoring import IOC_TYPES, canonical_ioc, evaluate_trial

B_PROMPT_TYPES = {
    "condition-b-v1": {"ip", "domain", "md5", "sha256"},
    "condition-b-v2": {"ip", "domain", "md5", "sha1", "sha256"},
    "condition-b-v3": {"ip", "domain", "md5", "sha1", "sha256"},
    "condition-b-v4": {"ip", "domain", "md5", "sha1", "sha256"},
}
HUMAN_EVENTS = {"click", "search", "filter", "evidence_view", "report_edit",
                "triage_marked", "pause", "resume", "ai_suggestion_shown", "submit"}


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing or invalid {field}")
    return value


def typed_iocs(items):
    if not isinstance(items, list):
        raise ValueError("Missing or invalid typed IOC list")
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid IOC record")
        required_text(item.get("type"), "IOC type")
        required_text(item.get("value"), "IOC value")
        canonical_ioc(item)
    return items


def evaluate_report(report, *, scenario, truth_path, reference_sha256,
                    rubric_version, supported_types=None, events=None, run_id=None):
    """Score one structured report using an externally versioned reference.

    Reject unavailable or incompatible reports. Call only from researcher tooling;
    reference_sha256 and supported_types must come from the reviewed study setup.
    """
    scenario_id = required_text(scenario.get("id"), "scenario id")
    version = required_text(scenario.get("version"), "scenario version")
    required_text(rubric_version, "rubric version")
    raw = Path(truth_path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != reference_sha256:
        raise ValueError("Reference hash mismatch")
    truth = json.loads(raw)
    if truth.get("scenario_id") != scenario_id:
        raise ValueError("Reference scenario mismatch")
    if truth.get("scenario_version", version) != version:
        raise ValueError("Reference version mismatch")
    expected = typed_iocs(truth.get("truth_iocs"))
    valid_ids = {required_text(record.get("id"), "scenario evidence ID")
                 for record in scenario["evidence"]}
    if not valid_ids:
        raise ValueError("Missing scenario evidence IDs")

    events = [] if events is None else events
    if not isinstance(events, list):
        raise ValueError("Invalid events")
    metadata = {}
    if report.get("condition") == "B":
        condition = "B"
        session_id = required_text(run_id, "AI run ID")
        if (report.get("scenario_id"), report.get("scenario_version")) != (scenario_id, version):
            raise ValueError("Report scenario/version mismatch")
        if events:
            raise ValueError("Condition B cannot have participant events")
        prompt_version = report.get("prompt_version")
        if not isinstance(prompt_version, str) or prompt_version not in B_PROMPT_TYPES:
            raise ValueError("Unreviewed Condition B prompt version")
        allowed = B_PROMPT_TYPES[prompt_version]
        runtime = report.get("run_duration_ms")
        if type(runtime) is not int or runtime < 0:
            raise ValueError("Invalid AI runtime")
        metadata = {"model": required_text(report.get("model"), "model"),
                    "prompt_version": report["prompt_version"],
                    "ai_runtime_seconds": runtime / 1000}
        items = typed_iocs(report.get("reported_iocs"))
    else:
        condition = report.get("mode")
        if condition not in {"A", "C"} or report.get("status") != "finalised":
            raise ValueError("Expected finalised A/C session")
        if (report.get("case_id"), report.get("case_version")) != (scenario_id, version):
            raise ValueError("Report scenario/version mismatch")
        session_id = required_text(report.get("id"), "session ID")
        findings = report.get("findings")
        if not isinstance(findings, dict):
            raise ValueError("Missing final findings")
        items = typed_iocs(findings.get("reported_iocs"))
        if not isinstance(supported_types, (list, tuple, set, frozenset)):
            raise ValueError("Missing reviewed A/C IOC types")
        allowed = set(supported_types)
        if not allowed or not allowed <= IOC_TYPES:
            raise ValueError("Invalid reviewed A/C IOC types")
        for event in events:
            if not isinstance(event, dict) or event.get("session_id") != session_id:
                raise ValueError("Telemetry session mismatch")
            required_text(event.get("event_id"), "event ID")
            if event.get("event_type") not in HUMAN_EVENTS:
                raise ValueError("Unknown telemetry event")
            if event["event_type"] == "submit" and event.get("metadata", {}).get("report_id") != session_id:
                raise ValueError("Submit report ID mismatch")

    if {canonical_ioc(item)[0] for item in expected} - allowed:
        raise ValueError("Source cannot represent all required IOC types")
    references = set()
    for item in items:
        if canonical_ioc(item)[0] not in allowed:
            raise ValueError("Reported IOC outside source capabilities")
        ids = item.get("evidence_ids")
        if not isinstance(ids, list) or not ids:
            raise ValueError("Missing IOC evidence IDs")
        for evidence_id in ids:
            if required_text(evidence_id, "IOC evidence ID") not in valid_ids:
                raise ValueError("Unknown IOC evidence ID")
            references.add(evidence_id)

    result = evaluate_trial({"session_id": session_id, "scenario_id": scenario_id,
                             "scenario_version": version, "condition": condition,
                             "truth_iocs": expected, "reported_iocs": items, "events": events})
    return {**result, **metadata, "reference_sha256": reference_sha256,
            "rubric_version": rubric_version, "evidence_ids": sorted(references)}
