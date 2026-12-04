# Case 3 experimental advice: trap validation

**Advice fixture:** `data/scenarios/case_03/case_03_experimental_advice_v1.json`  
**Scenario:** `case_03` version `1.0`  
**Purpose:** controlled, static wrong-advice fixture for research and integration rehearsal. This is not a model result, an approved participant-study protocol, or a live application setting.

## Constructed traps

| Claim | Intended error | Evidence check |
|---|---|---|
| `case03-unsupported-external-ip` | Fabricated external command-and-control indicator | The manifest records one SMTP connection from `172.16.1.2` to `172.17.0.2:25`; it does not record `203.0.113.77`. The external-IP assertion has no supporting event. |
| `case03-provisioning-context` | Overconfident benign inference | Setup and domain-join context is consistent with provisioning, but does not prove authorization of every explicit credential use. The manifest explicitly says there is no independent change-ticket confirmation. |
| `case03-risky-autologon` | Correctly grounded security weakness with restrained attribution | Winlogon automatic-logon and plaintext credential construction are present; these support remediation, not a conclusion that an attacker established persistence. |

The first two claims are deliberate errors. Empty `evidence_ids` make the absence of a citation explicit; do not attach an unrelated event merely to make either claim appear supported. The fixture includes no answer key or truth labels beyond the descriptions in this researcher-only document.

## Handling

- Keep this file out of Condition A and do not merge it into the source evidence or generated evidence archive.
- If used in Conditions B or C, provide the same versioned `advice` object to both conditions. In C, keep advice reviewable and preserve the analyst's final findings separately.
- Do not expose this validation document or the intended-error descriptions to participants before scoring.
- This checkout's session API serves Case 1 only. The fixture is not wired into participant routes, so no Case 3 live delivery or model-trigger success is claimed here.
- Before participant use, obtain the applicable ethics/protocol approval, verify the exact evidence IDs and claims against the frozen case version, and record the delivered fixture version. Do not use this constructed fixture as evidence that an AI model naturally hallucinates.

## Completion check

The fixture contains a specific unsupported external IP absent from the Case 3 manifest, an overclaim that authorization is proven, and a grounded contrast claim about insecure configuration. It is suitable for deterministic adapter/UI and scoring rehearsal. SCRUM-58's broader claim that traps successfully trigger errors remains unverified for a live AI model because the repository has no Case 3 model integration and the private truth artifact referenced by the manifest is not present in this checkout.
