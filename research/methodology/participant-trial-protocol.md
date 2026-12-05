# SCRUM-59 - Participant trial protocol

Date: 2026-12-05. Status: proposal for student, team and supervisor review. No recruitment or participant testing authorised by this document. Baseline: main `a8f8980`.

## 1. Objective and design

Assess whether AI assistance changes analyst IOC detection accuracy and investigation time in the SOC workbench. Condition A is human-only; C is human with AI assistance. Condition B is an automated model baseline, not a human participant or a paired observation.

Proposed design: randomly allocate eligible consenting participants to A or C, using the same approved Case 1 version, task instructions, time limit and environment. This avoids revealing the same case to a participant twice. Record the allocation method and prior experience category. If the team instead approves a paired design, use comparable case assignments with balanced case/condition/order and address carryover and case effects. Do not run the existing synthetic paired ANOVA on independent groups. Final design, sample size, eligibility, case selection and duration limit are pending approval before recruitment.

## 2. Readiness gate (all required)

- [ ] Supervisor confirms research ethics requirements, recruitment, participant information and consent process; any required institutional approval is obtained before recruitment or collection.
- [ ] Huy and Nhat freeze the case version, private reference hash, rubric and exclusions (SCRUM-124). The reference is kept separate from the participant environment and AI prompt.
- [ ] Tin and Phi integrate typed `findings.reported_iocs` with evidence IDs for A/C (SCRUM-126). An explicit empty list is a completed report with no IOCs; a missing list is unavailable.
- [ ] SCRUM-125 HTTP telemetry and server-owned submit implemented; SCRUM-78/61 integration ready.
- [ ] SCRUM-127 synthetic end-to-end pilot verifies event delivery, timing, pause/resume, retry, finalisation, AI exposures/decisions and export. Verify no A access to AI advice. Resolve or document the legacy Case 1 contract-test skip.
- [ ] Confirm B v2 and C model/prompt configuration and case equivalence. B SHA-1 support exists on main; live/persisted scoring still needs validation. Keep model settings fixed per comparison.
- [ ] Agree statistical design, metrics, missing-data rules, sample-size rationale, storage/access and retention with supervisor/team. Record approvals and dates in Jira or the approved study record.

Current evidence: 15 Condition B tests, 24 adapter tests and 23 session/telemetry tests passed on `a8f8980`; one legacy telemetry contract test skipped. This is automated verification, not trial readiness.

## 3. Participant instructions (draft)

Investigate the supplied security alert using the assigned workbench. Review evidence, decide a classification, explain your reasoning and report supported IOCs with evidence references. In Condition C, you may accept, revise or reject AI advice; verify its claims against evidence. In Condition A, do not use AI assistance. Follow the same approved task limits and permitted resources. Do not enter personal information or secrets into the workbench. You may stop or withdraw according to the approved consent procedure. The task evaluates the system, not your personal performance.

## 4. Trial procedure

1. Confirm eligibility and voluntary informed consent using the approved process. Assign a random study ID; keep consent/identity mapping separately with restricted access.
2. Allocate the condition before the task. Record case/version, application revision, condition, setup and model/prompt (if applicable). Provide equal neutral instructions and a separate practice case if approved.
3. Start a new session. Verify assigned permissions and record the start boundary. Observe without coaching or revealing answers. Record interruptions or technical failures using the agreed timing rules.
4. Ask the participant to submit a final structured report. Verify successful finalisation, accepted server submit, and stable persisted session ID. Do not manually invent timestamps or missing events.
5. Export authorised researcher-only session/report/telemetry records and record completion, withdrawal or failure. Run the adapter with the approved private reference. Retain unavailable metrics as null; log exclusion reasons. Do not expose answer keys or raw reports in public evidence.
6. Run B separately with the identical approved scenario and a fixed model/prompt configuration; use its session/run ID and separate provider runtime. No fabricated participant events. Repeat baseline runs only according to the agreed model evaluation plan.

## 5. Data collection and analysis

Suggested private data collection fields (one record per attempt; no real data in this draft):

| Field | Purpose |
|---|---|
| study_id, session_id, condition | Pseudonymous allocation and traceability |
| scenario_id, scenario_version, reference_sha256, rubric_version | Versioned scoring provenance |
| app_commit, model, prompt_version | Configuration and reproducibility |
| completion_status, exclusion_reason | Distinguish valid, incomplete and failed trials |
| tp, fp, fn, precision, recall, f1 | Approved exact-match IOC scores |
| duration_seconds, first_triage_seconds | A/C timing from validated events |
| ai_runtime_seconds | B runtime, separate from human timing |
| exposure/decision trace availability | C AI assistance audit; acceptance alone is not proof of contamination |

Primary proposed metric: per-session IOC F1. Secondary: precision, recall, human investigation duration and first triage. Report counts, missingness, mean, median, sample SD and appropriate uncertainty. Keep case/version/reference/rubric/model strata distinct. Do not count missing outcomes as zero. Use an analysis method appropriate to the approved design: independent A/C groups require an independent-group method with assumptions checked (for example Welch's ANOVA); paired observations require an approved paired/repeated-measures method. The current paired ANOVA demonstration in SCRUM-60 is synthetic-only. Report B separately, not as a human participant. No real outcomes have been collected or analysed for this draft.

## 6. Consent, privacy and safety

Before recruitment, have the supervisor confirm the applicable ethics and consent process, information sheet, voluntary participation, withdrawal procedure and any approval requirements. Explain the purpose, tasks, AI use, recorded interactions, data access, risks and retention. Do not collect names or contact details in evaluation exports; keep any necessary consent records separately. Restrict access to research records and private truth; do not commit participant records, secrets or plaintext private answer keys. Use approved datasets in the controlled environment. Agree retention/deletion rules and stop criteria before trials.

## 7. Decisions to record

- Design (independent A/C or paired with comparable cases), participant eligibility, sample size and time limit.
- Case/version/reference/rubric, allocation method, approved environment and model/prompt.
- Supervisor/ethics and consent requirements, data handling and withdrawal rules.
- Readiness gate sign-off, final analysis method and exclusion rules.

Related: [SCRUM-59](https://cos40005hngroup5.atlassian.net/browse/SCRUM-59), [SCRUM-124](https://cos40005hngroup5.atlassian.net/browse/SCRUM-124), [SCRUM-125](https://cos40005hngroup5.atlassian.net/browse/SCRUM-125), [SCRUM-126](https://cos40005hngroup5.atlassian.net/browse/SCRUM-126), [SCRUM-127](https://cos40005hngroup5.atlassian.net/browse/SCRUM-127), [SCRUM-60](https://cos40005hngroup5.atlassian.net/browse/SCRUM-60). See `research/evaluation/statistical-analysis-plan.md` and `report-adapter-contract.md`.

AI assistance: ChatGPT, 2026-12-05, drafted a protocol proposal from the project contracts and readiness discussion. Student must critically review, modify and justify the design, record actual verification and AI use in the assessment log, and discuss intended AI use with the supervisor/client under the unit guideline. This is not a final student declaration or an approved consent document.
