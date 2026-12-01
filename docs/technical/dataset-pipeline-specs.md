# Dataset Pipeline: Current Implementation

This document describes the implemented pipeline in `data/pipeline/`. The current detector is Zircolite 4.9.0 with its bundled Windows Sigma ruleset, followed by DuckDB evidence selection and an encrypted 7-Zip package.

- **Source:** https://github.com/lucianle1024/COS40005/tree/main/data/pipeline

## Pipeline Layout and Artifacts

```text
data/
├── pipeline/
│   ├── Dockerfile                 # installs DuckDB/7-Zip and downloads pinned Zircolite
│   ├── run_case_docker.py         # cross-platform image build and case runner
│   ├── run_pipeline.sh            # extraction, detection, evidence, packaging steps
│   ├── 1_detect.py                # Zircolite detection on extracted JSON Lines
│   ├── 2_extract.py               # DuckDB evidence selection
│   ├── encrypt.sh                 # encrypted 7z and SHA-256 sidecar
│   └── requirements.txt           # DuckDB
└── scenarios/
    ├── case_01/
    │   ├── empire_launcher_vbs.zip
    │   ├── case_01_manifest.md
    │   ├── case_01_data.7z        # generated archive
    │   └── case_01_data.7z.sha256 # generated archive checksum
    └── case_02/
        ├── purplesharp_ad_playbook_I.zip
        ├── case_02_manifest.md
        ├── case_02_data.7z
        └── case_02_data.7z.sha256
```

The generated plaintext files `sigma_detections.json` and `<case_id>_evidence.json` are deleted by `run_pipeline.sh` after packaging succeeds. The source archive remains in the case folder. Extracted raw JSON Lines are stored in a temporary directory and removed on pipeline exit.

The 280 MB extracted Zircolite release should not be needed in Git: the Dockerfile downloads the pinned Linux x64 v4.9.0 ZIP, verifies its SHA-256, and extracts it into the image. `.dockerignore` excludes any local extracted release directory from the build context.

## Pipeline Flow

```text
Case source ZIP in data/scenarios/<case_id>/
  ↓ unzip to temporary directory
Extracted JSON Lines (.json or .ndjson)
  ├─ Zircolite 4.9.0 + bundled rules_windows_merged.json
  │    → sigma_detections.json (temporary plaintext output)
  └─ DuckDB reads all raw events and Zircolite's matched ProcessGuids
       → <case_id>_evidence.json (temporary plaintext output)
            ↓
       7-Zip AES-encrypted <case_id>_data.7z
       SHA-256 checksum <case_id>_data.7z.sha256
       plaintext JSON outputs removed after successful packaging
```

The archive contains the evidence JSON and Zircolite detection JSON. It does not contain the original raw input ZIP.

## Detection: `1_detect.py`

`run_pipeline.sh` extracts the case ZIP, finds its JSON/NDJSON event file, and calls `1_detect.py`. The detector:

- Invokes the Zircolite executable selected by `ZIRCOLITE_BIN`.
- Uses `--json-input` and Zircolite's bundled default Windows merged ruleset; no external `sigma_rules/` checkout is required by the current command.
- Writes `sigma_detections.json` into the case directory.
- Uses Zircolite 4.9.0 in the Docker image. Updating the version requires updating the Docker build's version and expected SHA-256 together, then reviewing changed detections.

## Evidence Selection: `2_extract.py`

DuckDB reads every raw NDJSON record. Zircolite's matched events supply seed `ProcessGuid` values. The extractor combines three sets:

1. Events whose `ProcessGuid` **or** `ParentProcessGuid` equals a seed GUID.
2. All events with these configured high-priority EventIDs: `1`, `3`, `11`, `400`, `800`, `4103`, `4104`, `4624`, `4625`, `4688`, `4769`, `5140`, `5145`, and `1102`.
3. Up to 10 events for each configured background EventID: `7`, `10`, `12`, `13`, `18`, `23`, `4634`, `4656`, `4658`, `4663`, `4672`, `4703`, `5156`, and `5158`. The current query orders each EventID partition by `@timestamp`, `ProcessGuid`, and `ParentProcessGuid`; it is not the former `seed=42` random sample.

The combined rows are deduplicated and sorted by `@timestamp`. The process selection is a one-hop match against seed GUIDs, not a recursive traversal of arbitrary ancestors/descendants or LogonId correlation. The evidence count is data-dependent and has no fixed 100–500 event target. Record the observed counts and the tool/ruleset version in each case manifest after a run.

## Packaging: `encrypt.sh`

After both JSON outputs exist, `encrypt.sh`:

- Creates `<case_id>_data.7z` containing `<case_id>_evidence.json` and `sigma_detections.json`.
- Uses 7-Zip AES encryption with encrypted archive headers (`-mhe=on`). The default password is `infected`, overridable via `EVIDENCE_ARCHIVE_PASSWORD`.
- Tests the archive before replacing the output archive.
- Writes `<case_id>_data.7z.sha256` as an integrity checksum. SHA-256 is not encryption.
- Allows `run_pipeline.sh` to remove both plaintext JSON outputs after successful packaging.

The default password is widely known and only suitable for public/sample sharing. Use a stronger secret for material needing confidentiality, and do not commit secrets or passwords.

## Truth Data and Participant Separation

Case truth files contain ground-truth indicators and must not be included in participant-visible evidence archives or public case packages. Repository guidance says reviewed analyst-safe case packages belong under `data/scenarios/`, but the current workspace has truth JSON files in case directories. Treat that placement as a policy issue to resolve: move truth data to an access-controlled location outside participant-visible paths, restrict repository access as appropriate, and ensure the archive script never includes truth files. Keep truth data separate from detections/evidence used by participants.

Truth files describe expected scenario behavior; detections and evidence are outputs of the current detector pipeline. A truth IOC or technique should be called observed/verified only when it is supported by retained source evidence. Keep `scenario_id` values consistent with case directory IDs wherever evaluation code joins by ID.

## Requirements and Ownership

`data/pipeline/requirements.txt` contains `duckdb`. In the Docker pipeline image, Python dependencies and 7-Zip are installed from the Dockerfile; host-side venv setup is not required for the Docker runner.

- Cybersecurity/data owners review detection coverage, evidence selection, case manifests, and truth alignment.
- The pipeline must not put truth data into the participant archive.
- Backend tests validate the backend test suite, not by themselves the detection quality or correctness of every scenario truth claim.
