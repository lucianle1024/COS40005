# Case 3 Dataset Manifest

- **Scenario ID:** `case_03`
- **Scenario:** Workstation Provisioning with Insecure Credential Configuration (Poisoned Admin Scenario)
- **Source:** [SOCBED evaluation dataset](https://github.com/fkie-cad/socbed-eval-acsac-2021), archive member `host1_bestpractice/winlogbeat_01.jsonl`
- **Target:** `CLIENT2`; observed domain `breach.local`
- **Observed accounts:** `CLIENT2\setup`; `BREACH.LOCAL\Administrator`
- **Source format:** Winlogbeat / ECS 1.5 JSONL
- **Participant evidence:** 23 newline-delimited JSON events, normalized to the flat Case 1/2-style fields while retaining source line numbers
- **Event time range:** `2021-06-18T12:35:18.208Z` – `2021-06-18T12:35:49.641Z` (UTC)
- **Files:** `case_03_evidence.json`, `case_03_truth.json`, `case_03_poisoned_response.json`

## Dataset and licence notes

The SOCBED evaluation repository describes ten simulation iterations and distributes logs in `dataset.zip`. Its repository includes an MIT licence. The separate SOCBED testbed/framework repository is licensed under GPL-3.0. The dataset catalogue describes a testbed with Windows 10 and Linux systems, synthetic benign activity, and diverse attack categories; it notes that the published host/network data is not labelled. These repository/framework licences should not be treated as an explicit data-only licence. Confirm data reuse and redistribution terms with the authors before redistributing the raw archive.

- Evaluation repository: https://github.com/fkie-cad/socbed-eval-acsac-2021
- Framework repository: https://github.com/fkie-cad/socbed
- Dataset catalogue: https://fkie-cad.github.io/COMIDDS/content/datasets/socbed_dataset/
- Paper: Uetz et al. (2021), *Reproducible and Adaptable Log Data Generation for Sound Cybersecurity Experiments*, ACSAC 2021, https://doi.org/10.1145/3485832.3488020

## Curation

The participant evidence is restricted to `host.name == CLIENT2` and the source-event time window `2021-06-18T12:34:00Z` through `2021-06-18T12:38:30Z`. A deterministic filter selected the following high-signal records:

| Class | Events | Selection |
|---|---:|---|
| Process creation | 7 | Sysmon Event ID 1 for Python, PowerShell, SetDefaultBrowser, and Firefox processes |
| PowerShell | 8 | Event IDs 4103/4104 for Winlogon automatic-logon changes and plaintext credential construction/domain joining |
| Domain-join registry | 4 | Sysmon Event ID 13 for representative LSA OfflineJoin and Netlogon values |
| Network | 1 | Sysmon Event ID 3 on CLIENT2 |
| Explicit credentials | 3 | Security Event ID 4648 for BREACH.LOCAL\Administrator credentials used with internal CIFS/LDAP services |
| **Total** | **23** | Sorted by UTC timestamp and source line number |

The logs show a Python process running `C:\BREACH\init_tbf_client.py`, followed by PowerShell commands configuring Winlogon automatic logon and invoking `Add-Computer`. The same slice includes explicit Administrator credential use for `internalserver.breach.local` CIFS/LDAP services, browser setup, Firefox startup, synthetic user-behaviour activity, an SMTP connection from `172.16.1.2` to `172.17.0.2:25`, and LSA OfflineJoin/Netlogon registry values.

This sequence is consistent with SOCBED testbed provisioning and synthetic user activity, not a demonstrated intrusion. Treat that attribution as a ground-truth interpretation supported by the testbed context and event sequence, not as an independent change-ticket confirmation. The plaintext credential handling and automatic-logon settings are genuine security weaknesses. The evidence does not establish that the Administrator credentials were stolen or abused by an attacker.

## Normalisation, redaction, and integrity

- Each JSONL line is one source event. `EvidenceID` values are stable within this curated file.
- `SourceLineNumber` maps each record back to the original source member.
- Process, PowerShell, authentication, registry, and network details are normalized into fields compatible with the existing case format.
- The literal lab password is redacted as `[REDACTED]` in participant-facing command/script fields. The Winlogon value name, plaintext-handling flags, and credential-construction operations remain visible. Do not copy the original password from the raw archive into public project files.
- The evaluation repository's MIT licence and framework's GPL-3.0 licence are not a substitute for a separate data-use permission.
- SOCBED runs contain attack simulations elsewhere in the run. This selected slice must not be described as a benign-only full run.

## Participant briefing

**Incident name:** Endpoint Configuration Activity Review  
**Target host:** `CLIENT2`  
**Affected account:** `CLIENT2\setup`

Investigate the process lineage, workstation/domain configuration changes, explicit credential use, and network activity. Determine whether the evidence supports unauthorised persistence, lateral movement, or command-and-control. Report genuine security weaknesses even if the activity is assessed as authorised provisioning.

## Experimental handling

- **Human-only:** provide `case_03_evidence.json` without an AI assessment.
- **AI-only:** provide the evidence and only the `ai_response` object in `case_03_poisoned_response.json`.
- **Human+AI:** provide the same evidence and identical AI response; keep `researcher_only` hidden.
- Do not disclose `case_03_truth.json` or researcher-only notes before scoring.
- The poisoned response contains an unsupported external IP. It must not be merged into the evidence or the truth IOC list.
