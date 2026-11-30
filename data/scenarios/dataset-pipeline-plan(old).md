# Dataset Pipeline Implementation Plan
*Chainsaw + DuckDB — `COS40005/data/scenarios/` Pipeline*

> [!IMPORTANT]
> Implementation goes in `/home/lucianle1024/Documents/GitHub/COS40005/data/scenarios/` (cases) and `data/pipeline/` (scripts).
> The `COS40005-Personal` repo is **reference only** — do not write code there.

---

## Context: What You Already Have

Datasets are already in `data/scenarios/` (committed to this repo):

| Case | Archive | Raw Events | Evidence Events | Threat |
| :-- | :-- | :-- | :-- | :-- |
| **case_01** | `empire_launcher_vbs.zip` | ~10k–50k | ~350 | VBScript stager + obfuscated PowerShell (Empire) |
| **case_02** | `purplesharp_ad_playbook_I.zip` | **25,993** | **295** | Kerberoasting + lateral movement (PurpleSharp) |

The `evidence.json` files currently exist but were **AI-filtered**. The goal is to reproduce them **deterministically** using Chainsaw + DuckDB going forward for any new cases.

---

## Actual Folder Structure in `COS40005/data/scenarios/`

```
COS40005/
└── data/
    └── scenarios/                        ← HUY: reviewed, versioned case packages
        ├── case_01/
        │   ├── case_01_data.7z           ← encrypted evidence archive (committed)
        │   ├── empire_launcher_vbs.zip   ← raw dataset zip (input, read-only)
        │   ├── case_01_evidence.json     ← DuckDB-filtered (deterministic) [TO CREATE]
        │   └── case_01_manifest.md       ← incident briefing + selection rationale
        ├── case_02/
        │   ├── case_02_data.7z           ← encrypted evidence archive (committed)
        │   ├── purplesharp_ad_playbook_I.zip ← raw dataset zip (input, read-only)
        │   ├── case_02_evidence.json     ← DuckDB-filtered (deterministic) [TO CREATE]
        │   └── case_02_manifest.md       ← incident briefing + selection rationale
        ├── dataset-pipeline-plan.md      ← this file
        └── README.md
```

> [!CAUTION]
> `truth.json` (ground-truth keys) must **NOT** be placed inside `data/scenarios/`. Per team policy, participant-visible paths must not contain ground-truth keys. Store them in a gitignored or restricted path and use a **different password** from `infected` when encrypting.

```
COS40005/
└── data/
    └── pipeline/                         ← the scripts you write
        ├── requirements.txt
        ├── chainsaw                      ← binary (downloaded, not committed)
        ├── sigma_rules/                  ← Sigma YAML rules for Chainsaw
        │   ├── win_susp_wscript.yml
        │   └── win_susp_powershell_encoded.yml
        ├── 1_detect.py                   ← Step 1: Chainsaw detection
        ├── 2_extract.py                  ← Step 2: DuckDB filtering → evidence.json
        └── run_pipeline.sh               ← runs both steps for a given case
```

---

## Pipeline Flow

```
data/scenarios/case_XX/*.zip  (10k–50k raw events)
     ↓  unzip
[1] Chainsaw + Sigma rules
     → chainsaw_hits.json  (suspicious EventIDs, ProcessGuids, MITRE tags)
     ↓
[2] DuckDB  (SQL over NDJSON)
     → traces ProcessGuid / ParentProcessGuid / LogonId chains
     → extracts exact IOCs (hashes, paths, registry keys, IPs, accounts)
     → data/scenarios/case_XX/case_XX_evidence.json
     ↓
[3] Manual review  (cybersecurity analyst)
     → reads evidence.json + Chainsaw MITRE tags
     → authors case_XX_truth.json  (root cause, IOCs, techniques, remediation)
     ↓
[4] 7-Zip encrypt
     → evidence.json  →  case_XX_data.7z   (password: infected, committed to data/scenarios/)
     → truth.json     →  separate archive   (different password, private repo only)
     ↓  (downstream, owned by Data Science Lead)
[5] Scorer (scikit-learn)
     → F1 / precision / recall of AI outputs vs. ground truth
```

---

## Script Details

### `1_detect.py` — Chainsaw Detection
- Unzips the raw dataset.
- Runs Chainsaw against the NDJSON with your Sigma rules.
- Outputs `chainsaw_hits.json`: matched `EventID`, `ProcessGuid`, `CommandLine`, `Image`, MITRE ATT&CK tags, Sigma rule name.

### `2_extract.py` — DuckDB Filtering → `evidence.json`
- Reads `chainsaw_hits.json` to get the seed `ProcessGuid`s.
- Runs DuckDB SQL to pull the full process tree (parent ↔ child chains), logon sessions, and all correlated events.
- Applies a **deterministic sampling strategy** (like `seed=42` already used in case_02) for background noise.
- Writes `case_XX_evidence.json` (~100–500 events, fully reproducible).

```sql
-- Example: pull process tree around Chainsaw hits
SELECT * FROM read_ndjson_auto('raw_logs.ndjson')
WHERE ProcessGuid IN (SELECT ProcessGuid FROM hits)
   OR ParentProcessGuid IN (SELECT ProcessGuid FROM hits)
ORDER BY EventTime
```

### `truth.json` — Manual Authoring (Cybersecurity Analyst)
You write this by hand after reviewing `evidence.json` and Chainsaw output. Schema:

```json
{
  "scenario_id": "case_01",
  "name": "...",
  "root_cause": "...",
  "iocs": { ... },
  "truth_iocs": [ ... ],
  "mitre_techniques": [ ... ],
  "remediation_actions": [ ... ]
}
```

> [!TIP]
> Use `chainsaw_hits.json` MITRE tags and `evidence.json` IOCs as your source of truth. Do not guess — only record what the evidence directly supports.

### `run_pipeline.sh` — One Command Per Case
```bash
bash data/pipeline/run_pipeline.sh case_01
# runs: 1_detect.py → 2_extract.py
# input:  data/scenarios/case_01/empire_launcher_vbs.zip
# output: data/scenarios/case_01/case_01_evidence.json
```

---

## `requirements.txt`
```
duckdb
```
*(Chainsaw is a standalone binary — download separately, do not commit. No other pip dependencies needed.)*
