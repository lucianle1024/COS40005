# SCRUM-60 - Statistical analysis draft

Date: 2026-12-03. Reviewed main: `08c06ef7f4d55ad61dac7b198a670d5d11ea2a3b`. Status: synthetic validation only; not an approved analysis protocol.

## Data flow

The approved future pipeline is SQLite session/telemetry export plus a separate Condition B model report, through the structured report adapter (SCRUM-126), to per-run scores and statistical summaries. This draft reads adapter-shaped scores without importing the unmerged PR #28. The current database does not reliably provide typed reports and accepted submit events, and the approved reference is not yet frozen. The read-only `--db` mode reports coverage counts, not F1 scores; it neither creates a database nor reads ground-truth files. Presence of a typed list or submit event does not establish validity. Extraction and verified scoring from real SQLite records remain pending.

## Input and descriptive analysis

- Input: JSON object containing `synthetic_only: true` and a nonempty `scores` array. Each row has a unique session/run ID, scenario ID/version, reference SHA-256, rubric version, condition, and nullable metrics using the adapter output names. The sample reference digest is a synthetic placeholder, not a real dataset hash. Real scores must originate from validated, approved references and the adapter, not this sample.
- Summarise precision, recall and F1 for A/B/C. Summarise human duration and first triage for A/C, and automated runtime for B separately. Group by case/version/reference/rubric/condition and available model/prompt version. Record setup metadata for actual C runs before grouping or comparing them.
- Report total, valid count, missing count, mean, median and sample standard deviation. Undefined or unavailable values remain null (blank in CSV); no missing score or duration is replaced by zero. An actual F1 of zero is a valid value. One valid observation cannot establish a sample standard deviation.
- All exported summary rows carry `synthetic_only`. Never relabel examples as participant results. Keep real exports and private truth outside tracked files. No participant names, raw findings or private answer keys are output by this draft.

## Inferential analysis - proposal only

The Jira methodology ticket SCRUM-45 names F1 and recall; SCRUM-60 requests ANOVA. The reviewed Jira descriptions do not establish the participant allocation, case balancing, order, or exact ANOVA design. Confirm with Huy/supervisor before collecting or analysing real outcomes.

If the same independent participants complete A and C under an approved comparable case/block and counterbalanced protocol, two-level repeated-measures ANOVA for a prespecified metric is equivalent to squaring the paired t statistic: F = t^2, df = (1, n - 1). The optional synthetic demonstration requires explicit `design: paired_ac`, one reference/rubric stratum and at most one result per participant per condition. It counts incomplete pairs and does not silently treat them as zero. It reports no F statistic for fewer than three complete pairs (a demo guard, not a sample-size recommendation) or zero difference variance. SciPy is optional for the F-distribution p-value. A real analysis needs a justified sample size, appropriate assumptions, order effects and exclusion checks, uncertainty intervals and an approved treatment of missingness. A/C independent groups or multi-case repeated observations need a different method; do not use this paired demo in those designs. Condition B is an automated baseline, not a human participant, and is excluded from this human paired ANOVA. No research hypotheses or conclusions have been tested here.

## Local verification

Run from the repository root, using the existing backend Python environment if available:

```cmd
python -m unittest discover -s research/evaluation -p "test_statistical_analysis.py" -v
python research/evaluation/statistical_analysis.py --scores research/evaluation/sample-synthetic-scores.json --csv research/evaluation/exports/synthetic-summary.csv --paired-anova
```

The 17 tests use synthetic values and temporary SQLite files. The sample has three complete pairs, one missing A result, and one independent B run. Expected synthetic F1 means A=0, B=0.5, C=0.5; paired F=12, df=(1,2), p approximately 0.07418 if SciPy is installed. Without SciPy, p is null and status is `scipy_required_for_p`; the default descriptive pipeline does not require SciPy. Do not install new dependencies merely to complete the basic tests.

Optional local database coverage, only if the named database already exists:

```cmd
python research/evaluation/statistical_analysis.py --db src/backend/investigation-sessions.sqlite3
```

The path is the default documented backend database, not necessarily the actual database in every setup. This command reports counts only; a missing database is not a failed analysis.

## Remaining work

- Approve rubric/reference and report schema, merge reviewed adapter, and validate telemetry (SCRUM-124/126/127).
- Confirm protocol, participant matching, case allocation, sample size and consent before SCRUM-59. Record approved analysis design and metric choices before examining outcomes.
- Implement verified researcher-only extraction using the reviewed adapter; reconcile unavailable runs and actual source metadata before aggregation. Then enable reviewed real-data analysis and report actual results, limitations and reproducible evidence. Keep SCRUM-60 In Progress until these are completed.
