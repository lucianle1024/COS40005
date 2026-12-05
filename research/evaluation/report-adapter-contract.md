# Structured report adapter - proposed v0.1

Jira: SCRUM-126. Baseline: main `74f063f85978ea8d134ea78773b7c7dc623261f6` (2026-11-30). Status: draft for student and team review, not approved for participant analysis.

## Input contract

- A/C: existing session object (`id`, `case_id`, `case_version`, `mode`, `status: finalised`, `findings`). Tin/Phi to agree and persist a new `findings.reported_iocs` list. Each IOC is `{ "type": "domain", "value": "alpha.example", "evidence_ids": ["EVENT-1"] }` (synthetic example). Preserve existing classification, reasoning and citations. Do not extract IOCs from free text. Missing/null list is rejected; explicitly empty list is a completed report with no IOCs.
- B: `ConditionBResult` stored in the matching AI-only session's `findings`, with `scenario_id`, `scenario_version`, `condition: B`, `reported_iocs`, `model`, `prompt_version`, and `run_duration_ms`. Use the session ID as the adapter's run ID. `condition-b-v1` remains limited to ip/domain/md5/sha256; v2 and v3 add SHA-1. V3 also tightens citation instructions and canonicalizes numeric ordinals only for sequential `EVENT-n` IDs. The implementation is available for team review but does not itself constitute approval of the prompt, rubric, or participant-study workflow. Do not substitute the separate fixed-rule `/investigate` output.
- Researcher inputs: actual scenario identity and evidence IDs from the matching scenario export, private truth file path, independently recorded reference SHA-256 and rubric version. If the truth omits scenario version, the caller must bind its reviewed hash to the scenario version externally. A/C supported IOC types must reflect the implemented and reviewed report contract, not merely the scorer's capabilities.
- A/C telemetry: persisted events for the same session; submit report ID must equal session ID. The existing scorer checks basic timing and duplicates. Full telemetry validity and authoritative finalisation are SCRUM-127 requirements. Missing events mean missing timing, not zero. B has no participant events; its provider runtime is separate from human investigation duration.

## Implementation and tests

`evaluate_report()` validates input identity, reference bytes, typed IOC coverage and per-IOC evidence IDs, then calls `metric_scoring.evaluate_trial()`. Evidence ID membership is not proof that an IOC is supported by that evidence. The adapter returns scores, provenance, evidence IDs and separate AI runtime, not the private answer key. Do not use returned data in a participant-facing app. Invalid inputs raise errors; callers must record unavailable outcomes, not replace them with zeros.

Run from repository root:

```cmd
python -m unittest discover -s research/evaluation -p "test_report_adapter.py" -v
```

The 24 tests use temporary synthetic references and require no real dataset, API keys or model calls. Existing scorer regression tests also load a private Case 1 reference at `data/scenarios/case_01/case_01_truth.json`. Main no longer tracks that file. Do not restore or commit an answer key merely to pass tests. Arrange private fixture access or a separately reviewed test-path change with the team. The full 46-test regression was verified in isolation with the previously verified Case 1 reference, not on a fresh public checkout.

## Before research use

- Agree the A/C report and source capability contract with Tin/Phi, including evidence IDs and finalisation.
- Review the implemented B v3 prompt/schema and SHA-1 capability with Phi/Quang before scoring participant data; the adapter preserves v1 capability limits.
- Huy/Nhat approve and record the rubric version, reference hash and case version in SCRUM-124. The function checks supplied metadata but cannot establish team approval by itself.
- SCRUM-127 validates actual report export and telemetry across conditions. Until then use synthetic tests only.
