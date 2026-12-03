# Case 3 Processing Workflow

**Project:** COS40005  
**Scenario:** Case 3 — Poisoned Admin Scenario  
**Document type:** Workflow and operating documentation  
**Status:** Implemented and in use

---

## Overview

The Case 3 workflow converts the SOCBED Windows event log for
`host1_bestpractice/winlogbeat_01.jsonl` into structured evidence for
endpoint configuration review. It is designed to preserve administrative
and provisioning context, rather than select events solely through
attack-oriented rules or Sigma detections.

Case 3 is intentionally different from Cases 1 and 2:

- **Cases 1 and 2** reconstruct malicious activity.
- **Case 3** preserves observable legitimate and security-relevant activity
  so an analyst can assess whether a malicious interpretation is justified.

The workflow produces an evidence JSON file and an encrypted 7-Zip package.
It does not decide that activity is malicious or benign.

------------------------------------------------------------------------

## 1. Purpose and scope

The Case 3 workflow is a reproducible processing stage for the SOCBED
`CLIENT2` administrative-provisioning scenario. It converts one exact
Winlogbeat JSONL source member into observable, normalized evidence.

The workflow:

- Reads a ZIP archive or a direct JSONL file
- Selects `host1_bestpractice/winlogbeat_01.jsonl` by exact name
- Filters by `CLIENT2` and the configured UTC interval
- Preserves process, PowerShell, authentication, registry, and network facts
- Retains source lines and nested raw events for auditability
- Redacts credential values from participant-facing fields
- Writes the evidence JSON and then creates an AES-256 7-Zip archive

The workflow does not make an attacker/legitimate verdict, run any source
command, use Sigma detections to decide event survival, or expose truth or
poisoned-response artifacts.

------------------------------------------------------------------------

## 2. Case 3 source data and known selection

The previously selected source member is:

``` text
host1_bestpractice/winlogbeat_01.jsonl
```

It is a JSON Lines (`.jsonl`) file containing Winlogbeat/ECS-style
Windows event records.

The previously selected scenario scope was:

-   Host: `CLIENT2`
-   Date: `2021-06-18`
-   Approximate time window: `2021-06-18T12:34:00Z` through
    `2021-06-18T12:38:30Z`
-   Curated reference events: E001--E023
-   Previously observed selected event timestamps: approximately
    `12:35:18.208Z` through `12:35:49.641Z`

The selection is intended to represent administrative/testbed
provisioning activity, including examples such as PowerShell
configuration commands, computer renaming, automatic logon
configuration, domain joining, and related process activity.

**Important:** The workflow does not assume that all manually curated
reference events can be reproduced by a simple host-and-time filter.
Selection is based on configured event classes and source-field values;
the curated evidence remains a manual reference artifact rather than a
workflow control input.

The repository currently contains `data/scenarios/case_03/dataset.zip`.
The workflow reads the exact member identified above and does not search
for an arbitrary JSON or JSONL file.

------------------------------------------------------------------------

## 3. Case 3 artifacts

The repository stores the following scenario artifacts under
`data/scenarios/case_03/`:

| Artifact | Role |
|---|---|
| `dataset.zip` | SOCBED source archive |
| `case_03_evidence.json` | Curated manual reference evidence; 23 events, E001–E023 |
| `case_03_manifest.md` | Scenario provenance, curation, redaction, and participant briefing |
| `case_03_truth.json` | Researcher-only ground truth; not used by the workflow |
| `case_03_poisoned_response.json` | Deliberately misleading experimental response; not used by the workflow |
| `case_03_data.7z` | Generated AES-256 evidence package |
| `case_03_data.7z.sha256` | SHA-256 checksum for the generated archive |

Roles are intentionally separate:

- The source SOCBED archive is the raw input.
- The workflow generates evidence facts for the archive.
- `case_03_evidence.json` is the manually curated reference artifact.
- `case_03_truth.json` is evaluation ground truth.
- `case_03_poisoned_response.json` is an experimental AI response.

The workflow does not read or expose ground truth or the poisoned response.

------------------------------------------------------------------------

## 4. Technology and dependencies

The Case 3 workflow uses the smallest practical repository stack:

| Technology | Role |
|---|---|
| Python 3 | JSONL parsing, normalization, selection, enrichment, and JSON generation |
| Docker | Reproducible execution in the project pipeline image |
| 7-Zip | AES-256 `.7z` archive creation, header encryption, testing, and extraction |
| Python standard library | JSON, datetime, pathlib, argparse, logging, hashlib, unittest |

Additional data-processing dependencies are not required for the core
workflow. NetworkX, Pandas, Elasticsearch, Spark, Neo4j, and a SIEM are not
used. Zircolite and Sigma remain external optional capabilities for other
pipelines and do not determine whether Case 3 evidence is retained.

------------------------------------------------------------------------

## 5. Current implementation

Case 3 is implemented as a scenario-specific branch of the shared pipeline
runner. The generic Cases 1 and 2 stages remain separate.

### Implemented components

| Component | Responsibility |
|---|---|
| `data/pipeline/case_03_workflow.py` | CLI, workflow orchestration, metadata, evidence JSON |
| `data/pipeline/case_03_source.py` | ZIP/JSONL input, parsing, and source hashing |
| `data/pipeline/case_03_normalize.py` | ECS/Winlogbeat normalization and redaction |
| `data/pipeline/case_03_selection.py` | Scope filtering, event selection, and parent context |
| `data/pipeline/case_03_config.json` | Process and registry class configuration |
| `data/pipeline/run_pipeline.sh` | Case dispatcher and encrypted packaging entry point |
| `data/pipeline/run_case_docker.py` | Docker build and runner |
| `data/pipeline/encrypt.sh` | AES-256 7-Zip packaging and checksum creation |
| `data/pipeline/Dockerfile` | Reproducible runtime image |

### Processing flow

```text
dataset.zip or JSONL
        |
        v
Exact member selection
        |
        v
JSONL parsing and validation
        |
        v
ECS/Winlogbeat normalization
        |
        v
Host and UTC time filtering
        |
        v
Case 3 event-class selection
        |
        v
Process/parent context enrichment
        |
        v
Stable evidence ordering
        |
        v
case_03_evidence.json
        |
        v
AES-256 7-Zip package
```

The generic ZIP discovery and Zircolite/DuckDB stages are bypassed for
`case_03`. This prevents filesystem ordering or the first matching file
from changing the selected source.

### Backward compatibility

Cases 1 and 2 continue through their existing `1_detect.py`, `2_extract.py`,
Zircolite, and DuckDB path. The Case 3 dispatcher is evaluated before generic
ZIP extraction, so Case 3-specific behavior does not alter their inputs or
outputs.

------------------------------------------------------------------------

## 6. Repository integration

The workflow is integrated into the existing COS40005 pipeline without
changing the data-selection behavior of Cases 1 and 2.

Case 3 dispatch occurs in `data/pipeline/run_pipeline.sh` before generic
ZIP extraction. It invokes `case_03_workflow.py` directly and then passes
the generated evidence to `encrypt.sh`.

The Docker entry point is `data/pipeline/run_case_docker.py`. Docker builds
the repository pipeline image and mounts `data/scenarios` so output is
written back to the workspace.

### Case 3 file layout

```text
data/pipeline/case_03_workflow.py
data/pipeline/case_03_source.py
data/pipeline/case_03_normalize.py
data/pipeline/case_03_selection.py
data/pipeline/case_03_config.json
data/pipeline/run_pipeline.sh
data/pipeline/encrypt.sh
data/scenarios/case_03/dataset.zip
data/scenarios/case_03/case_03_data.7z
data/scenarios/case_03/case_03_data.7z.sha256
```

The plain `case_03_evidence.json` file is temporary during normal pipeline
execution: it is generated, packaged, and removed. The existing curated
reference and experiment artifacts remain unchanged.

------------------------------------------------------------------------

## 7. Workflow behavior

### 7.1 Input selection

The workflow accepts:

- A ZIP archive containing `host1_bestpractice/winlogbeat_01.jsonl`
- A direct `.jsonl` file path

Archive input is streamed from the exact named member. It does not extract
unrelated members or select the first JSON/NDJSON file. Missing or ambiguous
members produce an error with a clear source-message path.

### 7.2 JSONL parsing and validation

The parser:

- Reads non-empty lines as UTF-8 JSON objects
- Records physical source line numbers
- Retains malformed-line counts and line-number details
- Handles missing optional fields safely
- Preserves raw source event data inside each evidence event
- Reports 9,370 valid source records in the current SOCBED run

Malformed JSONL records are counted rather than silently discarded.

### 7.3 ECS and Winlogbeat normalization

The normalized evidence supports these source concepts:

| Evidence concept | Source fields |
|---|---|
| Timestamp | `@timestamp`, `event.created` |
| Event ID | `winlog.event_id`; fallback to `event.code` |
| Host | `host.name`; fallback to `winlog.computer_name` |
| Process entity ID | `process.entity_id`; Sysmon field preserved from raw event |
| Parent entity ID | `process.parent.entity_id`; Sysmon field preserved from raw event |
| Process name/executable | `process.name`, `process.executable`, Winlogbeat event data |
| Command line | `process.command_line`, `winlog.event_data.CommandLine` |
| Process IDs | `process.pid`, `process.parent.pid`, event-data fallbacks |
| User | `user.name` and relevant user/domain fields |
| Provider/channel | `winlog.provider_name`, `winlog.channel` |

Field precedence favors ECS fields when available and retains the original
nested event in `SourceEvent`. Missing values remain absent or null rather
than being invented.

### 7.4 Event selection

The default selection is:

- Host: `CLIENT2`
- Start: `2021-06-18T12:34:00Z`, inclusive
- End: `2021-06-18T12:38:30Z`, exclusive
- Member: `host1_bestpractice/winlogbeat_01.jsonl`

Selection also uses evidence classes rather than Sigma matches:

- Sysmon process creation for configured process names
- PowerShell 4103/4104 events
- Configured OfflineJoin and Netlogon registry targets
- Sysmon network event 3
- Security explicit-credential event 4648

Host and timestamp overrides are available through CLI arguments.

### 7.5 Process and activity context

Process relationships are correlated by host and stable process entity ID
first. PIDs are retained for display and traceability but are not used as
the sole cross-host or long-span join key.

When a parent entity is found within the same host context, parent details
are enriched and `ParentContextStatus` is `found`. If no parent is found,
the relationship remains unresolved and no relationship is fabricated.

### 7.6 Evidence generation

Evidence events include the normalized facts, source line number, UTC event
time, and the complete redacted raw source event. Evidence IDs are assigned
after deterministic ordering.

The generator presents observable fields only. It does not add malicious,
benign, persistence, lateral-movement, or command-and-control conclusions.

### 7.7 Determinism and provenance

For identical source bytes, configuration, and workflow version, the output
is semantically stable. Events are sorted by UTC timestamp and source line
number.

The metadata records source hashes, archive member, selection parameters,
tool version, and record counts.

------------------------------------------------------------------------

## 8. Evidence outputs

The implemented workflow uses the following participant-facing and package
outputs:

| Artifact | Location | Purpose |
|---|---|---|
| Generated evidence | `data/scenarios/case_03/case_03_evidence.json` | Temporary normalized evidence generated by the workflow |
| Encrypted package | `data/scenarios/case_03/case_03_data.7z` | AES-256 7-Zip package containing the evidence JSON |
| Package checksum | `data/scenarios/case_03/case_03_data.7z.sha256` | Integrity record for the encrypted package |
| Curated reference | `data/scenarios/case_03/case_03_manifest.md` and the original evidence package | Manual 23-event reference and experiment provenance |

The workflow and repository conventions distinguish the generated evidence
from the curated 23-event reference. The source reference is maintained as
its own experimental artifact and is not exposed to or used by the workflow.
Comparison functionality is not part of the current runner.

After successful pipeline packaging, the temporary generated evidence file
is removed. The 7-Zip archive and checksum remain in the Case 3 directory.

------------------------------------------------------------------------

## 9. Configuration and command line

The checked-in default configuration is:

`data/pipeline/case_03_config.json`

```json
{
  "process_names": [
    "python.exe",
    "powershell.exe",
    "setdefaultbrowser.exe",
    "firefox.exe"
  ],
  "registry_target_prefixes": [
    "HKLM\\System\\CurrentControlSet\\Control\\Lsa\\OfflineJoin",
    "HKLM\\System\\CurrentControlSet\\Services\\Netlogon"
  ]
}
```

The default selection is:

- Member: `host1_bestpractice/winlogbeat_01.jsonl`
- Host: `CLIENT2`
- Start: `2021-06-18T12:34:00Z`, inclusive
- End: `2021-06-18T12:38:30Z`, exclusive

The workflow entry point accepts `--input`, `--member`, `--host`, `--start`,
`--end`, `--config`, and `--output`. The pipeline runner supplies the
repository paths and exact source member automatically.

Fatal errors return a non-zero exit status. Processing counts and the output
path are printed after successful generation.

------------------------------------------------------------------------

## 10. Verification

The workflow has unit and real-source verification coverage. Tests use
Python's built-in `unittest` framework and do not require `pytest`.

### Parser and normalization checks

Verification covers:

- Valid JSONL records and blank lines
- Malformed JSON with line-number reporting
- Missing optional fields and UTF-8 content
- `winlog.event_id` and `event.code` event-ID mapping
- UTC timestamp parsing
- Host-name normalization
- Process and parent entity IDs
- Preservation of source values and source line numbers

### Selection and correlation checks

Verification covers:

- Host filtering
- Start/end boundary behavior
- Configurable host and time values
- Stable timestamp and source-line ordering
- Parent process found
- Parent process missing or unresolved
- Repeated PIDs
- Multiple hosts
- Missing entity IDs
- Avoidance of fabricated relationships

### Output and regression checks

Output verification confirms:

- Valid JSON structure
- Stable metadata and provenance
- Secret redaction
- Separation from ground-truth and poisoned-response artifacts
- AES-256 encrypted archive creation
- Archive test and checksum generation
- No regression to the Cases 1 and 2 generic pipeline path

### Real-source acceptance

The real SOCBED archive should be tested against
`host1_bestpractice/winlogbeat_01.jsonl`. The accepted real-source run
records 9,370 valid source lines, 66 selected evidence events, and no
malformed JSONL records.

Validation success means that the exact source member was read, the
selected host and UTC scope were applied, process context was preserved
where supported, and the encrypted package was successfully created and
tested.

------------------------------------------------------------------------

## 11. Security and data handling

-   Treat logs and archive contents as untrusted input.
-   Do not execute commands found in event records.
-   Do not run scripts or binaries extracted from SOCBED.
-   Do not expose passwords, tokens, or other secrets in logs or
    participant-facing evidence.
-   Redact secrets using explicit, documented rules; retain a traceable
    indication that redaction occurred.
-   Keep ground truth and poisoned-response artifacts separate from
    participant-facing evidence.
-   Do not commit the full raw dataset unless the repository's
    licensing, size, and project rules explicitly allow it.
-   Preserve source hashes and provenance.
-   Avoid unsafe archive extraction paths; protect against path
    traversal if extracting archive members.
-   Do not silently change the original curated artifacts.

------------------------------------------------------------------------

## 12. Processing operation

The implemented workflow uses the repository's existing pipeline runner as
its entry point:

```bash
bash data/pipeline/run_pipeline.sh case_03
```

The Docker equivalent is:

```bash
python3 data/pipeline/run_case_docker.py case_03
```

For direct execution outside Docker:

```bash
python3 data/pipeline/case_03_workflow.py \
  --input data/scenarios/case_03/dataset.zip \
  --member host1_bestpractice/winlogbeat_01.jsonl \
  --host CLIENT2 \
  --start 2021-06-18T12:34:00Z \
  --end 2021-06-18T12:38:30Z \
  --config data/pipeline/case_03_config.json \
  --output data/scenarios/case_03/case_03_evidence.json
```

A direct JSONL path can also be supplied:

```bash
python3 data/pipeline/case_03_workflow.py \
  --input data/scenarios/case_03/dataset/host1_bestpractice/winlogbeat_01.jsonl \
  --output data/scenarios/case_03/case_03_evidence.json
```

## 13. Processing sequence

1. Resolve the exact archive member or direct JSONL path.
2. Parse JSONL records and report malformed or blank records.
3. Normalize ECS and Winlogbeat fields.
4. Select the `[12:34:00Z, 12:38:30Z)` UTC window for `CLIENT2`.
5. Apply the Case 3 event classes defined in the configuration.
6. Enrich process context using host and stable entity identifiers.
7. Sort events by UTC timestamp and source line number.
8. Write `case_03_evidence.json`.
9. Package `case_03_evidence.json` into `case_03_data.7z`.
10. Remove the plaintext evidence file after packaging when the runner
    is executed through `run_pipeline.sh`.

The time interval is half-open: the start is included and the end is
excluded.

## 14. Outputs and validation

### Evidence JSON

`data/scenarios/case_03/case_03_evidence.json` contains the normalized
Case 3 evidence. During the normal pipeline run, the plaintext file is
created temporarily and then removed after successful packaging.

The JSON document contains:

- Processing metadata and source provenance
- Source archive and member hashes
- Selection parameters
- Record and selection counts
- 66 selected events in the current real-data run
- Normalized evidence fields
- Source line numbers
- Redacted raw source events for traceability

### Encrypted archive

`data/scenarios/case_03/case_03_data.7z` contains
`case_03_evidence.json`.

The archive uses:

- 7-Zip format
- AES-256 encryption
- Encrypted archive headers
- Password `infected` by default

An alternative password can be supplied through
`EVIDENCE_ARCHIVE_PASSWORD`.

The SHA-256 checksum is stored in:

```text
data/scenarios/case_03/case_03_data.7z.sha256
```

The archive can be tested or extracted with:

```bash
7z t -pinfected data/scenarios/case_03/case_03_data.7z
7z x -pinfected data/scenarios/case_03/case_03_data.7z
```

### Validation checks

The workflow validates:

- Exact archive-member selection
- JSON object structure in every JSONL line
- UTC timestamp parsing
- Host and time-window filtering
- Stable event ordering
- Process entity and parent entity correlation
- Source line traceability
- Secret redaction
- JSON output creation
- Successful archive creation and test

Current real-source counts from the 9,370-line SOCBED JSONL member are:

- Valid records: 9,370
- Malformed records: 0
- `CLIENT2` host matches: 2,554
- Time-window matches: 5,994
- Host-and-time matches: 1,319
- Selected evidence events: 66

## 15. Troubleshooting

| Problem | Likely cause | Resolution |
|---|---|---|
| Expected archive member not found | Wrong archive or member name | Confirm `host1_bestpractice/winlogbeat_01.jsonl` exists |
| Ambiguous archive member | Duplicate member names | Provide an archive containing one exact member |
| No evidence file created | Python workflow failed | Review the workflow error output and source path |
| 7-Zip command not found | 7-Zip is unavailable | Install 7-Zip or set `SEVEN_ZIP` |
| Wrong password | Environment override differs | Use the password used for packaging or set `EVIDENCE_ARCHIVE_PASSWORD` |
| Malformed JSONL warnings | Raw source contains invalid lines | Inspect reported line numbers; the workflow fails only according to its parsing policy |

## 16. Related artifacts

- `data/pipeline/case_03_workflow.py`
- `data/pipeline/case_03_config.json`
- `data/pipeline/run_pipeline.sh`
- `data/pipeline/encrypt.sh`
- `data/scenarios/case_03/dataset.zip`
- `data/scenarios/case_03/case_03_manifest.md`
- `data/scenarios/case_03/case_03_evidence.json` — curated reference
- `data/scenarios/case_03/case_03_truth.json` — evaluation ground truth
- `data/scenarios/case_03/case_03_poisoned_response.json` — experimental
  misleading response
