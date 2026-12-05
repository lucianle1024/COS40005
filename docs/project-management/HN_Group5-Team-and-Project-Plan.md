

# Team and Project Plan

Unit code: COS40005  
Unit name: Computing Technology Project A  
Assessment 3 \| Semester September 2026  
Submission date: To be confirmed against Canvas

Evaluating Human-AI Collaboration for  
Cybersecurity Incident Investigation  
Hanoi Group 5 \| HN\_Group5

Nguyen Trong Tin \| 105555327  
Do Khac Phi \| 105560253  
Hoang Trong Quang \| 105557200  
Nguyen Huyen Minh Nhat \| 105550225  
Le Tuan Huy \| 105557145

Combined draft for team review  
Prepared 24 October 2026

## ACKNOWLEDGMENT OF COUNTRY

We acknowledge the Traditional Owners of the lands on which Swinburne's Australian campuses stand and pay respect to Elders past and present. Tin worked in Vietnam; other members' locations require confirmation before submission.

### Plan status

We will build a read-only investigation workbench to compare human-only, AI-only and human-AI workflows. The immediate priority is one integrated case, addressing the client's 20 October feedback \[1\].

This draft records Tin's selected stack, documented responsibilities and proposed research/working arrangements. It contains no new experimental results. Whole-team approval and the unresolved decisions in Appendix A remain outstanding; Jira status alone does not verify integration or sign-off.

Before submission, every member must review and understand the plan, complete the signed cover sheet and supply an honest AI Usage Log. IEEE referencing is required \[2\]; Appendix B records assistance provided.

## PART 1 TEAM CODE OF CONDUCT

1. ## TEAM PROFILE

Our five members bring software, AI, cybersecurity and data-science experience. Profiles are self-reported \[3\]; paired work and review will address gaps.

Nguyen Trong Tin, 105555327 — Software Development. Has used Python, C\#, Java, HTML/CSS, SQL, Vue, Vite and React. Previously built frontend components and connections for an anti-phishing app, with teammates supporting the backend. Strengths: concrete interface examples and requirements discussion. Development needs: Jira, focused stakeholder questions and deadline management. His role spans application development, integration and testing.

Do Khac Phi, 105560253 — AI. Reports Python, AI methods, database/API design and FastAPI/SQLite experience, including recognition and spam-email projects. Identifies timely delivery as a strength; behavioural evaluation and realistic security scenarios are learning priorities.

Hoang Trong Quang, 105557200 — AI. Reports Python, models, API integration and telemetry parsing, including handwritten-character research. Owns the automated baseline and controlled-error work. Soft-skill strengths and learning priorities still require his input.

Nguyen Huyen Minh Nhat, 105550225 — Data Science. Has hands-on experience with Python, SQL, KNIME, data preparation, basic statistical analysis and visualisation through academic coursework and personal projects. Has also worked with React, Vite and Supabase while developing web applications, gaining practical experience in frontend development, database integration and technical problem-solving. Strengths include adaptability, organising technical work and documentation. Currently working to strengthen statistical inference, cybersecurity knowledge and backend integration skills.

Le Tuan Huy, 105557145 — Cybersecurity and team lead. Reports Python, PowerShell, ATT\&CK, malware analysis and Windows Server/Active Directory projects. Strengths: leadership, resilience and quality control. Development needs: consistent communication, dataset familiarity and Jira.

Table 1: Team profile summary

| Student name | Technical skills | Soft skills | Communication | Teamwork | Other |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Nguyen Trong Tin | Web apps, several languages, component links | Examples and clear needs | Flexible; shares previews | UI needs and integration | Jira and time planning |
| Do Khac Phi | Python, AI methods, API and database design | Self-reported reliable delivery | Zalo and Google Meet | AI service and API owner | Develop HCI and scenario knowledge |
| Hoang Trong Quang | Python, AI models, APIs and parsers | Noting and keeping track | Text, calls and screen sharing | Automated baseline and error cases | Confirm learning needs |
| Nguyen Huyen Minh Nhat | Python, SQL, preparation, statistics and visualisation | Analytical and organised | Written updates; direct technical discussion | Metrics, telemetry and evaluation | Develop inference and security expertise |
| Le Tuan Huy | Python, PowerShell, ATT\&CK and Windows environments | Leadership and quality control | Zalo, Messenger, Meet and campus discussion | Team coordination and scenario owner | Improve message follow-through |

2. ## TEAM ROLE

Table 2: Role ownership and justification

| Student name | Team role | Justification |
| :---- | :---- | :---- |
| Nguyen Trong Tin | Software developer; Full Stack Developer | SCRUM-47 links verification research to evidence views, review controls and API/telemetry integration; previous web work provides a starting point. |
| Do Khac Phi | AI Copilot Lead; API and model service | SCRUM-42/48/50 connect his AI, API and database preparation to infrastructure, context handling and structured responses. |
| Hoang Trong Quang | Automated AI baseline and controlled error cases | AI experimentation and parsing experience support repeatable B runs and explicit error variants reviewed with Huy. |
| Nguyen Huyen Minh Nhat | Data Science Lead; evaluation and telemetry | SCRUM-45/49, analytical skills and documentation support measurable outcomes, telemetry and reproducible scoring. |
| Le Tuan Huy | Team and Cybersecurity Lead | Security-environment experience and prior leadership support scenario realism, ground truth and coordination. |

Proposed review pairs: Tin-Phi for UI/API; Phi-Quang for AI configuration; Nhat-Tin/Phi for telemetry; Huy-Quang/Nhat for cases and scoring. Assign backups during sprint planning; reviewing does not automatically imply backup ownership. Huy coordinates workload changes.

3. ## TEAMWORK ROADMAP

Hold two weekly team meetings of 30-40 minutes, separate from client/supervisor meetings. Channels remain flexible: Zalo for routine updates, Meet/campus discussion for complex issues. Jira records tasks, GitHub code/reviews and Drive shared documents \[3\]. Copy decisions from calls/chat into the relevant issue or decision log.

Proposed rules: one meeting plans/unblocks work; the other reviews demonstrations, tests and next actions. Post progress beforehand. A rotating recorder captures decisions, owners, deadlines and open questions. Acknowledge task messages within one working day; announce absences and dependency-threatening blockers early. Confirm meeting slots and implementation capacity.

Possible meeting window: weekdays 20:00-21:00 Vietnam time. Reported availability: Nhat 13:00-16:00/20:00-21:30 weekdays, normally no weekends; Phi restricted to evenings Wednesday-Friday; Quang about 19:00-21:00; Huy 19:00-24:00; Tin to confirm \[3\]. These are scheduling inputs, not committed hours.

Plan issues with an owner, dependency, acceptance criteria and evidence link. Estimate relative complexity jointly with story points; record actual effort separately. Use To Do → In Progress → Review → Done, separating design from implementation where needed. Apply the Quality Plan's Definition of Done. Verify live Jira access; the export is supporting evidence only \[4\].

Resolve disagreements against research validity, safety, integration effort and time; record the team's decision. Escalate unresolved ethics, assessment or validity questions to the supervisor. For delays, assess dependencies, reassign with a handover or remove stretch scope; persistent participation issues follow the unit process \[2\]. Aim for a full draft 48 hours before submission and all-member review; agree a realistic shorter review if necessary.

Table 3: Proposed delivery roadmap using official teaching weeks

| Stage | Teaching period | Deliverable and review evidence |
| :---- | :---- | :---- |
| Sprint 0 | Weeks 1-6, beginning 14 September to 19 October | Combined plan, requirements, case/API/schema designs and prioritised backlog; resolve outstanding approvals. |
| Sprint 1 | Weeks 7-9, beginning 26 October to 9 November | One Case 1 flow through UI, API, AI and SQLite; A/C controls and independent B runner; contract/integration tests and a reproducible demo. |
| Sprint 2 | Weeks 10-12, beginning 16 to 30 November | Extend three cases, scoring and reliability tests; approved pilot only if permissions are ready; resolve critical defects and prepare alpha. |
| Week 13 | Beginning 7 December | Project A alpha, video, evidence, limitations and handover for continuation. |
| Project B | Dates to be confirmed | Beta hardening and the approved main evaluation if not feasible in A; analysis, documentation and client handover. |

Official teaching weeks follow the syllabus \[2\]. Reconcile later repository dates and its proposed Project A trials with actual recruitment, approval and capacity.

4. ## DOCUMENT MANAGEMENT

Use https\://github.com/lucianle1024/COS40005 for src, tests, docs, research, evidence, ai-usage and handover. Drive holds shared reports, designs and meeting notes; Jira links each task to its canonical artefact. Verify repository/live-board access; the export is a dated snapshot \[4\].

Name artefacts with issue ID and description; version released reports, datasets and protocols. Use branches, pull requests and reviewed tests for code, contracts, schemas and scorers. Drive version history supports drafting; retain approved PDF releases and a source/decision index.

Preserve original case files; version transformations with source, licence, checksum and time zone. Keep truth/error labels out of participant assets and AI inputs. Restrict consent, participant data and identity keys to approved storage; never commit API secrets. Back up code/data manifests before releases and test restoration. Agree custodians, permissions and retention before collection.

5. ## RISK MITIGATION

Table 4: Proposed risk register

| Risk and impact | L / I | Owner | Prevention and fallback |
| :---- | :---- | :---- | :---- |
| Disconnected components or incompatible IDs invalidate the first increment | Medium / High | Tin and Phi | Agree example payloads and shared IDs first; integrate one case early. If blocked, use clearly labelled fixtures for development, not study results. |
| Incorrect or incomplete answer keys mis-score valid findings | Medium / High | Huy and Nhat | Independent case walkthrough and rubric review. Exclude unresolved cases from formal scoring. |
| Long logs exceed context or preprocessing drops decisive evidence | High / High | Phi | Measure actual token counts and test retained evidence. Reduce case size or document chunking; do not silently truncate or select using hidden answers. |
| API outages, drift or costs disrupt comparable runs | Medium / High | Phi and Quang | Version configuration, bounded retries and spending approval. Pause or use a pre-approved frozen protocol; never silently switch model. |
| Missing exposure, save or timing records make reliance results unusable | Medium / High | Nhat and Tin | End-to-end tests and backend acknowledgements. Flag incomplete sessions and follow predeclared exclusion rules. |
| Recruitment or ethics approval arrives late | Medium / High | Huy and Nhat | Confirm review route early. Deliver technical alpha and defer participant research rather than collect without approval. |
| Repeated cases or case difficulty confound mode effects | Medium / High | Nhat and Huy | Counterbalance A/C with different or matched case variants. If matching is weak, report exploratory case-specific comparisons. |
| Constructed errors are implausible or confounded with case difficulty | Medium / High | Quang and Huy | Review and calibrate advice variants, subject to approval. Report constructed probes separately from natural AI errors; revise protocol before data collection. |
| Sensitive records, credentials or answer keys leak | Low / High | Huy and Phi | Minimise data, enforce access and check outgoing payloads. Stop processing, restrict access and follow institutional incident guidance. |
| Missed messages, absence or deadline pressure overload one person | Medium / Medium | Huy and all owners | Written decisions, early dependency checks and explicit backup assignments. Reallocate must-have work and remove stretch work. |

L / I \= initial likelihood/impact judgement. Review active risks when blockers change, at sprint reviews and before participant work; record action owners/deadlines and evidence for closure.

## PART 2 PROJECT OVERVIEW AND PLAN

1. ## PROBLEM STATEMENT

SOC analysts must correlate evidence and justify conclusions. AI can reduce effort but introduce unsupported claims and omissions. Incident-summary research reports both benefits and weaknesses \[5\], while wider evidence shows collaboration does not necessarily beat the stronger standalone baseline \[6\].

We aim to establish when AI assistance improves investigation and when analysts carry incorrect advice into final findings. A bounded, auditable workbench will compare the three workflows without executing real containment actions, addressing the client brief \[1\], \[7\].

Main research question: How do human-only, AI-only, and human-AI workflows compare in the speed, accuracy, and reliability of security operations centre (SOC) incident investigation, and how does AI assistance influence analysts' reliance on correct and incorrect AI recommendations? \[8\]

Objectives: prepare three reviewed cases; implement comparable evidence access and findings; preserve advice/revisions; record timing, exposure and outcomes; and evaluate accuracy, reliability and reliance using predefined scores. Project A targets a tested alpha and protocol, not an assumed performance benefit.

2. ## SCOPE

The baseline uses bounded, static JSON/CSV evidence, not a production SIEM or autonomous response service. The three selected cases follow Huy's scope \[7\]; source files, variants and answer keys remain to be frozen.

Table 5: Case specification

| Case | Investigation task | Preparation still required |
| :---- | :---- | :---- |
| 1 Phishing and obfuscated PowerShell | Trace a suspicious attachment/process chain, relate endpoint/network evidence and identify supported findings | Reviewed Sysmon/Zeek excerpts, provenance, benign context and a solvable root-cause rubric |
| 2 Credential access and lateral movement | Correlate authentication, credential-access and remote-service evidence | Reviewed Windows/Sysmon records; avoid treating an event ID or PowerShell presence alone as proof of attack |
| 3 Ambiguous administration | Distinguish authorised activity from malicious explanations and evaluate responses to controlled wrong advice | Benign ground truth, separately versioned correct/error advice and institutional permission for constructed-error research |

Case 3 is an ambiguous/benign case, not necessarily a third attack category. Its primary reliance probe changes displayed advice, not evidence; prompt-injection testing is separate.

A: evidence and findings, no AI. B: automated AI report, no participant correction. C: A's evidence tools plus AI advice, references and review controls \[9\], \[10\]. Lock each measured session's mode; demonstration mode-switching is not study data.

In scope: case preparation, workbench, structured advice, review/finalisation, telemetry, B runner, scoring, tests and feasible approved evaluation. Exclude live enterprise connectors, malware execution, raw PCAP, unrestricted threat feeds, automated remediation, production SSO and certification claims. Local models, fine-tuning, Sigma generation and elaborate agents are stretch work \[1\].

3. ## STAKEHOLDER

Table 6: Stakeholders and engagement

| Stakeholder | Need and influence | Planned engagement |
| :---- | :---- | :---- |
| ISC2 Vietnam Chapter and mentor Robert Leyba | Practical comparison, credible failure cases and a demonstrable investigation workflow | Client reviews with running examples, questions and recorded decisions; confirm deliverable acceptance |
| Academic supervisor Dr Van Dai Pham | Feasible research, ethical practice and assessable contributions | Supervisor meetings; review study protocol, scope and methodological changes |
| Unit convenor and teaching team | Correct assessment format, integrity and contribution evidence | Confirm Canvas details, signed cover sheet, AI permissions and five-member workload expectation |
| Five student members | Clear ownership, dependencies and sustainable workload | Two weekly team meetings, Jira updates and cross-component review |
| SOC analysts as intended users | Evidence inspection, useful assistance and control over findings | Client-informed workflow review; user feedback only through the applicable approved route |
| Recruited participants | Voluntary participation, privacy and fair instructions | Approved information, consent, withdrawal and debriefing; recruitment not yet confirmed |
| Institution, ethics reviewers and data owners | Appropriate data processing, permissions and safeguards | Review before recruitment, external processing or restricted-data use |
| Dataset maintainers and AI-service providers | Licence/usage conditions and appropriate service use | Record versions, permissions, provider settings and processing terms |

4. ## HIGH-LEVEL REQUIREMENTS

Requirements consolidate client feedback, SCRUM-47 and API/measurement designs \[1\], \[9\]-\[11\]. Must \= proposed minimum for a valid comparison; Should \= deferrable scope. Neither denotes client sign-off.

Table 7: Functional requirements and acceptance checks

| ID / priority | Requirement and source | Check |
| :---- | :---- | :---- |
| FR-01 Must | Open permitted case evidence without changing originals \[9\] | Correct scenario/version and record IDs load; source hashes remain unchanged |
| FR-02 Must | Search, filter and inspect records \[9\] | Known searches match fixtures; clearing filters restores all records; active filters stay visible |
| FR-03 Must | Enforce A/B/C on the server \[10\] | A cannot call AI; B has no human decision path; forbidden cross-session requests are rejected |
| FR-04 Must | Return structured advice with stable item and evidence IDs \[11\] | Valid response is stored; malformed output follows the recorded failure policy; missing references are identifiable |
| FR-05 Must | Accept, revise or reject individual advice without overwriting originals \[9\] | Original suggestion, action and revision remain separately retrievable; actions do not silently finalise findings |
| FR-06 Must | Save drafts and explicitly finalise findings \[9\] | Reopen a saved draft; show saved only after acknowledgement; failed saves retain recoverable input |
| FR-07 Must | Record session, timing, exposure and decision events \[10\] | Demonstration events join to the correct session/suggestion; retries do not create duplicate events |
| FR-08 Must | Run B independently with the approved evidence/configuration \[10\] | One automated case yields an immutable output and run metadata, with no participant correction |
| FR-09 Must | Export scored outputs for all modes \[10\] | Output, scenario version and scoring version are traceable; no answer keys reach participant/model payloads |
| FR-10 Should | Provide pilot feedback or workload questions | Approved questions associate with pseudonymous sessions and remain separate from accuracy scores |

Approve these consolidated IDs and their mapping to Jira's existing FR-01 before baselining.

Table 8: Non-functional and study requirements

| ID | Requirement | Proposed measurable check |
| :---- | :---- | :---- |
| NFR-01 | Preserve evidence, original advice and revision history | All three cases have manifests; all accepted runs resolve their versions and identifiers |
| NFR-02 | Separate sessions, secrets, answer keys and participant identity | All forbidden-route and cross-session tests pass; secret scan and asset inspection show no exposed keys/truth |
| NFR-03 | Make failures visible and prevent misleading success | Timeout, invalid JSON, duplicate event and failed-save tests produce a documented, recoverable or flagged state |
| NFR-04 | Support verification without requiring colour or unexplained controls | Keyboard walkthrough completes the core flow; citations open the correct record; pilot issues are logged |
| NFR-05 | Record configuration and distinguish live from replayed advice | Every accepted AI run records model ID, prompt/version, input manifest, settings, retries and available token/latency data |
| NFR-06 | Avoid silent waiting or unjustified performance promises | Measure UI and model timings on the target machine; set timeout and latency targets after the first feasibility run |
| SR-01 | Approve ground truth, timing, exposure and scoring rules before formal trials | Versioned protocol and reviewer record exist; undefined rates and incomplete sessions follow declared rules |
| SR-02 | Use approved data/services and participant procedures | Licence, privacy, ethics and budget checks are recorded before the affected activity begins |

Set latency/timeout targets from the first integration run; do not promise unmeasured response times or perfect AI accuracy.

5. ## SOLUTION APPROACH

Selected baseline: React/Vite with Tailwind CSS and shadcn/ui; FastAPI/Uvicorn; Pydantic; SQLite; and pandas for evidence processing. It builds on existing UI, API and schema work \[3\], \[7\], \[10\], \[11\]. Tin selected this direction; whole-team review remains required. Streamlit/Gradio is a considered alternative, not a parallel implementation.

Use pytest for backend tests and Vitest with React Testing Library for frontend tests. GitHub, Jira and Drive support collaboration. Test/release criteria are in the Quality Plan.

Run locally first: Vite serves React, Uvicorn runs FastAPI and SQLite stores records. The backend may call one approved hosted model through its Python SDK; provider/model and spending limit remain undecided. Multiple-model routing, vector storage and local GPUs are not initial requirements.

If remote testing/handover requires it, deploy React to Vercel and FastAPI/SQLite to paid Render with persistent storage, subject to budget and data-handling approval. Keep secrets/truth backend-only; back up and restore-test SQLite on its persistent path. Verify the deployed system before participant testing. Otherwise, local hosting may suffice.

Table 9: Component flow and ownership

| Component | Responsibility and boundary | Owner and interface partner |
| :---- | :---- | :---- |
| Versioned case store | Original and normalised evidence plus manifest; truth stored separately | Huy with Phi and Nhat |
| Browser workbench | Evidence views, condition-appropriate advice, review, findings and visible save states | Tin with Phi; Nhat reviews event definitions |
| FastAPI application | Session authorisation, case access, validation, model calls, persistence and finalisation | Phi with Tin and Nhat |
| AI adapter and B runner | Approved prompts/model settings; structured reports and independent automated runs | Phi and Quang |
| SQLite telemetry | Sessions, events, interactions, suggestions, exposure/decisions and findings | Nhat with Phi and Tin |
| Restricted scoring workflow | Join outputs to reviewed truth, adjudicate narrative claims and generate results | Nhat with Huy and Quang |

In C, load the authorised case, store identifiable advice, record displayed items and link reviews/final findings to them. Finalise only after backend validation/storage. B stores its automated output directly; A uses evidence/findings without AI. Ground truth never enters participant assets or model context.

Proposed routes: POST /investigate, GET /scenarios, GET /results/{run\_id}, POST /decisions and GET /health \[11\]. Agree session authorisation, IDs, exposure events, draft saving and finalisation through example payloads/contract tests. Existing API and ten-table designs are not proof of implemented enforcement \[10\].

Select one provider/model using development cases: supported findings, invalid outputs, longest-case tokens, latency, cost and processing terms. Budget/payer remain open. Record model/prompt versions and settings; low temperature or a seed does not guarantee identical answers. Add a local model only if justified by hardware and study needs.

Recommend frozen, versioned advice for the human comparison; live calls support development. Approve the study protocol before collection. Report generation latency separately from replay time; never silently switch models or mix live/replayed trials without a declared analysis policy.

Validate JSON/IDs and retain failures; check claims against evidence and the scoring rubric separately. Structural validity does not prove factual support. Keep approved wrong-advice variants separate from natural errors; validators must not silently repair them or reveal their labels.

Table 10: Alternatives and trade-offs

| Alternative | Benefit | Limitation and selection decision |
| :---- | :---- | :---- |
| React workspace with FastAPI | Control over evidence, review and event capture | More integration work; selected baseline because these interactions are central to the question |
| Streamlit or Gradio | Fast feasibility interface in Python | Considered but not selected for the baseline; reconsider only through an explicit scope/architecture decision |
| Existing SIEM integration | Closer to an operational tool | Access, setup and instrumentation dependencies; defer from the bounded baseline |
| Live conversational AI | Flexible follow-up | Variable exposure and latency; requires a controlled protocol rather than ad hoc chat |
| Frozen AI advice | Repeatable exposure and constructed-error variants | Less realistic; cannot represent runtime AI speed or unrestricted conversation |
| Retrieval or multiple agents | Can support larger evidence collections | Adds omission, provenance and orchestration variables; introduce only if measured case size requires it |

6. ## PRODUCT BACKLOG

The Sprint 0 snapshot lists SCRUM-40-50/65 Done and 66/67 In Progress \[4\]. These are reported states, not integrated-build verification; SCRUM-49's source still records pending review/merge \[10\].

CP items below extend the backlog across A/B; they are planning labels, not Jira tickets. Huy maps them to real issues and confirms estimates. M \= Must; S \= Should; St \= Stretch.

Table 11: Proposed deliverable backlog

| ID / priority / stage | Deliverable and value | Owner / dependencies | Acceptance evidence |
| :---- | :---- | :---- | :---- |
| CP01 M S0 | Agree combined baseline and contracts so members build compatible parts | Huy with all; SCRUM-41,45,47-50,66,67 | Decision log, IDs/payloads, protocol and unresolved items assigned |
| CP02 M S1 | Review Case 1 and truth to enable a valid first flow | Huy with Nhat; CP01, SCRUM-43 | Source/licence manifest and independent solvability/scoring review |
| CP03 M S1 | Scaffold UI/API and session permissions | Tin and Phi; CP01 | Clean setup, health check and A/B/C restriction tests |
| CP04 M S1 | Evidence viewer and findings form, FR-01/02/06 | Tin; CP02/03 | Search/filter, original integrity, draft and save-failure tests |
| CP05 M S1 | AI adapter, structured suggestions and context measurement, FR-04 | Phi; CP02/03 | Stored JSON, IDs, failed-response handling and actual longest-case token measurement |
| CP06 M S1 | Independent B runner, FR-08 | Quang with Phi; CP02/05 | Repeatable command/config, output records and no human correction |
| CP07 M S1 | Telemetry integrated through backend, FR-07 | Nhat with Tin/Phi; CP03-05 | Exposure, decisions, timing and final report join correctly in test records |
| CP08 M S1 | One complete investigation and review flow, FR-03/05 | Tin with Phi/Nhat; CP04-07 | A and C demonstrations plus B output, SQLite records and integration-test report |
| CP09 M S2 | Cases 2/3, comparable variants and reviewed truth | Huy with Nhat; CP02 and pilot feasibility | Three versioned packages and scoring rubrics; ambiguity documented |
| CP10 M S2 | Scoring and export, FR-09 | Nhat with Huy; CP07/09 | Known fixtures reproduce expected scores; narrative disagreements recorded |
| CP11 M S1-2 | Privacy/ethics, recruitment and data-handling protocol | Huy and Nhat with supervisor; CP01 | Documented review route and required permission before participant work |
| CP12 S S2 | Controlled wrong/correct advice and calibration | Quang with Huy; CP05/09/11 | Approved manipulation, versioned labels, debrief and calibration record |
| CP13 M S2 | Whole-system, security and measurement QA | Tin, Phi and Nhat; CP08-10 | Forbidden-path, persistence, restart, timing and failed-run tests pass |
| CP14 S S2 or B | Approved human pilot and protocol revision | Nhat with all; CP11/13 and CP12 if used | Usable records, usability issues, allocation/timing fixes and frozen protocol |
| CP15 M A W13 | Alpha, video and continuation handover | Huy with all; CP08-13 | Reproducible demo, known issues, source/data manifests, test evidence and user setup guide |
| CP16 M B | Beta reliability and remaining protocol defects | Tin and Phi with Nhat; CP15 | Agreed defects fixed, regression tests and release review |
| CP17 M B or approved earlier | Main evaluation and cautious analysis | Nhat with Huy/Quang; CP11/14/16 | Approved dataset, documented exclusions, results with uncertainty and limitations |
| CP18 M B | Final client handover and research synthesis | Huy with all; CP16/17 | Beta, analysis, documentation, licences, storage disposition and acceptance record |
| CP19 St B | Local-model comparison, Sigma or additional UI experiment | Relevant owners; core release and approvals | Separately scoped question, resources and acceptance criteria; no impact on required work |

First increment: Case 1 works end to end with A/C interfaces, independent B output and linked SQLite/export records. Demonstrate mode restrictions, review/finalisation and save/invalid-output failures. The UI preview and Gemini exercise remain design references, not implementation evidence.

Alpha \= demonstrable research platform; beta \= hardened continuation with approved evaluation/analysis. Move CP14/17 into A only through an approved protocol and schedule change.

7. ## QUALITY PLAN

Quality covers software and research validity. Run tests against the integrated build; Nhat's seven reported local tests establish only a schema/scoring starting point \[10\].

Table 12: Proposed quality controls

| Attribute | Target and verification | Reviewer / retained evidence |
| :---- | :---- | :---- |
| Mode isolation | All A no-AI, B no-human and cross-session negative tests pass | Phi with Tin/Nhat; automated results |
| Evidence and advice integrity | All released cases have manifests; original evidence/advice unchanged after reviews | Huy and Tin; checksums and revision tests |
| Persistence and linkage | Known event sequence saves once, survives reopen/restart and joins to correct final report | Nhat with Phi; database fixture and integration report |
| Scoring correctness | Known TP/FP/FN fixtures and undefined-denominator cases match approved policy | Nhat with Huy; unit tests and rubric review |
| Reliability | Capture every attempted run, failure, retry and critical error; report distributions rather than best outputs | Quang and Nhat; run ledger and adjudication |
| Context feasibility | Longest packaged case fits the chosen input/output budget without undocumented evidence loss | Phi with Huy; tokenizer result and transformation manifest |
| Usability | Core flow works by keyboard, references resolve, status is accurate and errors remain recoverable | Tin with security reviewer; walkthrough and approved pilot findings |
| Research readiness | Protocol, ground truth, condition allocation and permissions complete before formal collection | Huy and Nhat with supervisor; versioned review record |

Definition of Done: traceable issue/requirement, reviewed artefact, passing relevant tests with evidence, updated documentation/AI log and no unresolved critical defect affecting the claim. Releases also need fresh setup/run evidence and known limitations. Retain pilot defects and failed attempts.

8. ## RESEARCH AND INVESTIGATIONS

Combine Huy's security/truth work, Phi's AI integration, Quang's baseline/errors, Nhat's measurement and Tin's verification/control research into one protocol \[3\].

### Evidence supporting the design

Kramer et al.'s 18-analyst/50-incident summarisation study reports both reduced collaborative effort and factual omissions/errors \[5\]. Measure time and quality separately, but do not transfer its task-specific error rates to full investigation.

Vaccaro et al.'s 106-experiment meta-analysis found collaboration did not on average outperform the stronger standalone baseline \[6\]. Include both A/B without assuming C wins; cross-task evidence does not predict our SOC results.

Bansal et al. found explanations could increase acceptance without complementary-performance gains \[12\]. Bucinca et al. found cognitive-forcing reduced overreliance but worsened subjective ratings \[13\]. Their non-SOC findings motivate evidence/correction controls while testing burden, not assuming explanation or clicks remove bias.

Oesch et al.'s six-analyst/two-tool SOC study highlights usability and mental-model issues, but its small non-LLM setting limits transfer \[14\]. Zhang et al.'s review supports task-specific evaluation, not a best-provider claim \[15\]. Together these favour understandable evidence navigation, bounded cases and measured feasibility.

NIST guidance informs evidence provenance \[16\] and voluntary AI risk review \[17\]. Apply versioning, measurable harms and reviewable mitigations; neither framework certifies the prototype.

### Dataset and architecture investigation

Candidates are BOTS, OTRF/Mordor and Windows events \[7\]. Verify exact OTRF file licences because repository/README terms differ \[18\]; assess BOTS platform/add-on dependencies \[19\]. Check completeness, conversion effort, privacy, reuse permission and answer-key separation. Synthetic administration cases still need realism/solvability review.

Next checks: case tokens, provider terms, API compatibility and end-to-end saving/export. Use bounded cases and one adapter; add retrieval or local models only if measurements justify them. Hardware capacity and the proposed 600-call workload remain unverified.

### Evaluation design

Propose paired A/C tasks with counterbalanced order and different/matched cases to reduce learning. B is a separate automated baseline \[10\]. The suggested 10-18 participants are unconfirmed; expertise, recruitment and power require review. Pilot case variants and report remaining case/carryover limits; findings from a small convenience sample are exploratory.

Proposed co-primary outcomes: per-trial IOC F1 and start-to-final-submission time. Score narrative correctness, evidence coverage and critical errors separately. Canonicalise/deduplicate IOC tuples: precision \= TP/(TP+FP), recall \= TP/(TP+FN), F1 \= 2TP/(2TP+FP+FN). Apply SCRUM-45's declared empty-set rules \[10\].

Define human start/pause/timeout/finalisation rules and retain incomplete trials. Report B generation/validation time separately. Reliability includes unsupported/contradicted claims, omissions, failed runs and variation across repeated AI runs; repeatable wrong answers are not successful investigations.

In C, independently label advice correctness, log exposure and check each item's uptake/correction in final findings. Define item-level numerators/denominators; no eligible items means an undefined rate. Adjudicate mixed/ambiguous advice and separate constructed from natural errors. Clicks/views do not prove comprehension or causal reliance.

Report participant-level A/C differences, effect sizes, uncertainty, case/order and missingness. Predefine paired-test assumptions and multiplicity handling; do not use a three-arm human ANOVA. Blind scoring where feasible and record disagreements.

The three modes compare the whole workflow, not the causal effect of Tin's evidence links or correction controls \[8\]. Isolating those features requires another controlled UI comparison; otherwise restrict conclusions to observed workflow behaviour.

### Conflicts resolved for this draft

For approval: keep B automated, one interface, explicit live/frozen protocols and separate structural/factual validation. Do not infer total privacy from local models or genuine verification from clicks. Exclude unclear citations and unsupported transfers of published performance gains.

9. ## KOST ANALYSIS

KoST maps Knowledge, Skills and Technology needs to current capability, gaps, owners and learning evidence. Costs sit under feasibility and risks.

Table 13: Capability gaps and proposed learning deliverables

| Need | Available starting point | Gap and action | Owner / evidence of progress |
| :---- | :---- | :---- | :---- |
| SOC evidence and ground truth | Huy's cybersecurity/Windows background; scenario documents | Validate selected logs, benign alternatives and acceptable conclusions through a case walkthrough | Huy with Nhat; reviewed truth and rubric before scoring |
| Application and API integration | Tin's web work; Phi's FastAPI design | Agree IDs, permissions and response states, then connect one case before expanding | Tin and Phi; contract tests and integrated demo in S1 |
| AI context and output handling | Phi/Quang's AI and Python preparation | Measure context, validate schema/references and compare candidate configurations on development evidence | Phi and Quang; run ledger, token result and failure tests |
| Behavioural measurement | Nhat's metrics/schema; research on automation bias | Distinguish exposures, clicks, final uptake and plausible alternative explanations | Nhat with Tin/Huy; approved definitions and complete pilot records |
| Statistical inference | Nhat's basic statistics and documented methodology | Check pairing, case/order effects, small-sample limits and multiple outcomes with supervisor | Nhat; versioned analysis plan and reviewed scorer |
| Ethics and privacy | Literature awareness across reports | Establish review route, consent, storage, provider transfers and retention before collection | Huy and Nhat with supervisor; documented permissions |
| Reproducible teamwork and QA | Existing Jira, GitHub, documents and seven reported local tests | Refresh Jira workflow, review actual commits and automate integration/regression checks | All owners; linked review/test evidence and restored release |

Pairing and reviewed implementations allow roles to grow. Quang should supply missing learning priorities; confirm everyone's capacity. Record actual work and clarify the six-member/400-hour example rather than invent effort.

10. ## ETHICAL CONSIDERATIONS

Key harms: misleading advice, performance monitoring, sensitive evidence and external processing. Read-only execution limits operational harm, not incorrect conclusions or research-data exposure.

### Privacy and applicable rules

Review the Privacy Act/APPs as the template's starting point \[20\], \[21\], alongside Vietnam's Personal Data Protection Law effective 1 January 2026 \[22\]. Huy/Nhat must confirm applicable duties and implementing rules with the institution before recruitment/external processing; this is not compliance certification.

Table 14: Data-handling controls informed by the APPs

| Principle or concern | Project-specific control | Decision or evidence needed |
| :---- | :---- | :---- |
| APP 3 and 5, collection and notice | Collect only necessary experience bands, pseudonymous sessions and approved events; explain logging and purpose before participation | Approved information/consent and minimal data inventory |
| APP 6, use and disclosure | Use records for the stated study; do not publish identifiable rankings or reuse them for employment assessment | Approved access list, reporting and secondary-use rules |
| APP 8, overseas disclosure | Map model provider, storage region and outgoing evidence; keep identity/consent out of model requests | Provider assessment and institutional authorisation before transfer |
| APP 11, security and retention | Restricted storage, separate pseudonym key, controlled exports and a deletion/retention schedule | Named custodian, approved duration and verified controls; do not claim SQLite encrypts itself |
| Evidence privacy and licences | Review actual public/synthetic records and reuse terms; preserve attribution and transformations | Case manifests, permission/licence record and sanitisation review |

Codes are pseudonyms, not guaranteed anonymity. Keep consent, identity keys and raw participant records off public repositories/links. Limit exports/screenshots to authorised purposes and follow approved retention/deletion periods.

### Human participation and incorrect advice

Confirm the Vietnam/course ethics route and required clearance with the supervisor before recruitment/collection \[23\]. Participation must be voluntary, with no grading/employment consequences. Explain consent and withdrawal limits, including after aggregation; client involvement does not guarantee volunteers.

Seek specific approval for deliberate wrong advice/incomplete disclosure, briefing, debriefing and calibration. Use harmless offline cases and protect participants from distress or embarrassment. Without approval, demonstrate technical fixtures and defer human error-exposure research.

### AI accountability and security

Treat logs as untrusted evidence: indirect prompt injection can arrive through external content, and retrieval does not eliminate it \[24\]. Block executable remediation, production credentials and answer-key access. Preserve original advice and human changes; enforce session access server-side.

Use AI RMF to assign harms/owners, measurements and mitigations \[17\]. Evidence links, confidence and explanations are not guarantees of reasoning quality or safety.

Disclose actual AI assistance and retain drafts/commits \[2\]. Verify citations and review the full plan. Do not invent tests, approvals or personal checks; confirm assessment-specific permission and supervisor/client discussion.

## REFERENCES

\[1\] R. Leyba, Week 4 Meeting Notes and Week 4 Group Feedback for Hanoi Group 5, Oct. 20, 2026, private client records supplied by the team.

\[2\] Swinburne University of Technology, COS40005 Computing Technology Project A Unit Outline, Semester September 2026, pp. 4-9. Private course material; not reproduced or uploaded with this plan. Official Team and Project Plan template, assessment description and rubric supplied by the team.

\[3\] HN\_Group5 members, Team and Project Plan questionnaires, accessed Oct. 24, 2026\. [Tin](https://docs.google.com/document/d/1bXW0oUiyAb_SbWkdNsSxXtUyY56Je2J0TW9XxFuA0zM/edit), [Phi](https://docs.google.com/document/d/1cFkZG1HDgc-1OtlM7Pl9aSMQ5irK8QbI8zMPx_gJF_g/edit), [Nhat](https://docs.google.com/document/d/1YSjjvLws7_VV3NCmAeDsJj08XyMOFn4XAweQ9TdcV5w/edit), [Quang](https://docs.google.com/document/d/1ldh413OzpDSF2JB7gwDWGQZrpWY6na0kPtPlpgKAg-8/edit), [Huy](https://docs.google.com/document/d/13qBs-ubLD4iiixLPFPtkH2K8VwV9CKV4PFTbMyneEN0/edit). Self-reported profiles and proposals, not independent verification. Individual research reports by all five members were also reviewed as inputs; their recommendations are not treated as project test results.

\[4\] HN\_Group5, [Sprint 0 backlog export](https://docs.google.com/spreadsheets/d/1mGLTYmTf_Dqm2OhXOpvNZQfCnR1EizjQtwMCwRPoXvs/edit) and [repository and roadmap record](https://docs.google.com/document/d/1qbB0lpqQNFeHldyWa7fcVO1Utu5rbRceRaNsdFhja4w/edit), accessed Oct. 24, 2026\. Snapshot, not a live-board audit.

\[5\] D. Kramer et al., “Integrating large language models into security incident response,” in Proc. SOUPS, 2025, pp. 133-148. [Paper](https://www.usenix.org/system/files/soups2025-kramer.pdf).

\[6\] M. Vaccaro, A. Almaatouq, and T. Malone, “When combinations of humans and AI are useful: A systematic review and meta-analysis,” Nature Human Behaviour, vol. 8, pp. 2293-2303, 2024, doi: 10.1038/s41562-024-02024-1. [Article](https://www.nature.com/articles/s41562-024-02024-1).

\[7\] L. T. Huy, [SCRUM-41 Scope and Conditions](https://docs.google.com/document/d/1TEGpSaagziWcntskl0X18yQWF89MnYJAx545uUxd4RM/edit) and [SCRUM-43 Datasets](https://docs.google.com/document/d/1w0fpsveHL92cpWwE9Osbqej3nV5xs0gUkJTwrww8QuY/edit), team design records, accessed Oct. 24, 2026\.

\[8\] HN\_Group5, [SCRUM-67 Research Questions](https://docs.google.com/document/d/1o_rRjO2hQ1I5bsRunUU-5q42B6eY-p4JNpvQu8Ymog4/edit), accessed Oct. 24, 2026\.

\[9\] N. T. Tin, [SCRUM-47 UI Functional Requirements](https://docs.google.com/document/d/1yCVP-uyvFdtgvaLqjJ5tVADHIJm3xIDxeL5VkkLfAxs/edit), Oct. 14, 2026\.

\[10\] N. H. M. Nhat, [SCRUM-45 and SCRUM-49 Validated Evidence v1.0](https://docs.google.com/document/d/1wJrCf0XTEcXOwZwF4yXrc-fD07BKqIQ0Bc1d6kJImlY/edit), Oct. 14, 2026, accessed Oct. 24, 2026\. Reported local tests; integration/review outstanding in the source.

\[11\] D. K. Phi, [SCRUM-48 LLM Routing and FastAPI Schema](https://docs.google.com/document/d/1DloS2Em-omHwsRd6Q8iGqXj9Vj6GA-ScWg1vqEVQvzs/edit), with [SCRUM-42 Infrastructure](https://docs.google.com/document/d/1jiDzwvol5akaxVELIV0oy9XpjYcEMFDQQ_3uwrkq8eQ/edit) and [SCRUM-50 Context Risks](https://docs.google.com/document/d/1zlyNJX7E_jMQy4ll7ybuCzBNb7A3uC1gqSkMZ5585DE/edit), accessed Oct. 24, 2026\.

\[12\] G. Bansal et al., “Does the whole exc

eed its parts? The effect of AI explanations on complementary team performance,” in Proc. CHI, 2021, doi: 10.1145/3411764.3445717. [Paper](https://aiweb.cs.washington.edu/ai/pubs/bansal-chi21.pdf).

\[13\] Z. Bucinca, M. B. Malaya, and K. Z. Gajos, “To trust or to think: Cognitive forcing functions can reduce overreliance on AI in AI-assisted decision-making,” Proc. ACM Hum.-Comput. Interact., vol. 5, no. CSCW1, art. 188, 2021, doi: 10.1145/3449287. [Paper](https://www.eecs.harvard.edu/~kgajos/papers/2021/bucinca21trust.pdf).

\[14\] S. Oesch et al., “An assessment of the usability of machine learning based tools for the security operations center,” arXiv:2012.09013, 2020, research manuscript. [Paper](https://arxiv.org/pdf/2012.09013).

\[15\] J. Zhang et al., “When LLMs meet cybersecurity: A systematic literature review,” Cybersecurity, vol. 8, art. 55, 2025, doi: 10.1186/s42400-025-00361-w. [Article](https://link.springer.com/article/10.1186/s42400-025-00361-w).

\[16\] NIST, Incident Response Recommendations and Considerations for Cybersecurity Risk Management: A CSF 2.0 Community Profile, SP 800-61 Rev. 3, Apr. 2025, doi: 10.6028/NIST.SP.800-61r3. [Publication](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf).

\[17\] NIST, Artificial Intelligence Risk Management Framework (AI RMF 1.0), AI 100-1, Jan. 2023, doi: 10.6028/NIST.AI.100-1. [Publication](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf).

\[18\] OTRF, Security Datasets, repository and licence documentation, accessed Oct. 24, 2026\. [Repository](https://github.com/OTRF/Security-Datasets).

\[19\] Splunk, Splunk Boss of the SOC version 3 dataset, repository documentation, accessed Oct. 24, 2026\. [Repository](https://github.com/splunk/botsv3).

\[20\] Commonwealth of Australia, Privacy Act 1988, compilation dated June 4, 2026, accessed Oct. 24, 2026\. [Federal Register](https://www.legislation.gov.au/C2004A03712/latest/text).

\[21\] OAIC, Australian Privacy Principles quick reference, accessed Oct. 24, 2026\. [Regulator guidance](https://www.oaic.gov.au/privacy/australian-privacy-principles/australian-privacy-principles-quick-reference).

\[22\] National Assembly of Vietnam, Law No. 91/2025/QH15 on Personal Data Protection, June 26, 2025, effective Jan. 1, 2026\. [Official Gazette record](https://congbao.chinhphu.vn/van-ban/luat-so-91-2025-qh15-45578/57730.htm). Project-specific legal applicability requires institutional review.

\[23\] Swinburne University of Technology, Human research and ethical review guidance, accessed Oct. 24, 2026\. [Institutional guidance](https://www.swinburne.edu.au/research/ethics-integrity/human-research/).

\[24\] OWASP GenAI Security Project, LLM01:2025 Prompt Injection, accessed Oct. 24, 2026\. [Risk guidance](https://genai.owasp.org/llmrisk/llm01-prompt-injection/).APPENDIX A TEAM DECISIONS AND SUBMISSION CHECKS

Record outstanding choices and approvals here; preserve original questionnaires and update affected sections after agreement.

Table 15: Outstanding confirmations

| Decision | Proposed owner | Required before |
| :---- | :---- | :---- |
| Confirm team code, member details/locations and the stakeholder register; reconcile Quang's old questionnaire ID with the cover's 105557200 | All members, coordinated by Huy | Final cover and acknowledgment |
| Verify task label, Canvas deadline/time and submission method; obtain signed cover sheet. User confirms no word limit. | Huy and teaching team | Submission; syllabus says end of Week 6 but exact time remains unverified |
| Reconcile official teaching weeks with the later dates in the repository roadmap | Huy with supervisor | Sprint 1 planning |
| Confirm stack review, provider/model, budget/payer, hardware and need for conditional Vercel/paid Render deployment | Tin, Phi and Quang with team | Before model use or paid deployment; whole-team review before submission |
| Approve frozen versus live advice, case variants, correct/error exposure, allocation and primary outcomes | Nhat, Huy and Quang with supervisor | Protocol freeze and participant work |
| Confirm realistic weekly capacity, meeting slots, response rules and review/backup pairs | All members | Sprint assignments |
| Complete API/telemetry contract, scenario manifests and genuine review/merge status of SCRUM-49 | Phi, Tin, Nhat and Huy | First integrated demonstration |
| Confirm ethics route, recruitment, data custodian, retention and provider transfers | Huy and Nhat with institution | Recruitment or data collection |
| Confirm assessment-specific AI permission and required supervisor/client discussion; complete each member's actual AI record | All members | Submission |
| Clarify the six-member/400-hour example without inventing effort; approve alpha/beta scope | Huy with teacher and team | Final plan approval |

Proposed final checks: Phi—research/API; Tin—document/software requirements; Nhat—metrics/telemetry; Quang—baseline/errors; Huy—scope/dependencies/client alignment. All five review the full PDF and sign the cover sheet; the submitter verifies the receipt. Confirm this allocation before use.

## APPENDIX B AI USAGE LOG

Date: 24 October 2026\. Tool: ChatGPT/Codex.

Purpose: Consolidate team inputs, clarify conflicting decisions and prepare the Team and Project Plan.

Prompt/inputs: request to combine all materials; official template/rubric and outline, project brief, five questionnaires/reports, client notes, SCRUM evidence, backlog and project discussion.

Assistance: ChatGPT/Codex compared inputs, checked selected primary literature/guidance, drafted prose/tables, mapped requirements/backlog/QA and formatted the document. Initial checks covered citations, rubric coverage and rendered layout. No source originals changed, participants contacted, study conducted, money spent or submission made.

Use/checking: AI-assisted draft, not evidence of student verification or team approval. Members must check their details, decisions, sources and contributions, revise as needed and explain the final plan. Add actual personal checks and permission records; no understanding declaration is pre-signed.

Earlier use: questionnaires disclose ChatGPT, Gemini and/or Claude assistance. Members must supply actual dates, inputs and validation actions; this entry does not certify their checks.

Revisions: At Tin's request, Codex recorded the selected stack/local-first and conditional online hosting, then shortened repeated explanations while retaining sections, tables, references and safeguards. Provider/budget, whole-team approval and implementation/testing remain unresolved; no completed work is inferred.