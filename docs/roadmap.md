# Development roadmap

**Planning horizon:** One month, approximately 20 focused working days from Stage 1 approval. Estimates assume one developer with Codex assistance, text-based resumes and a small initial role/assessment catalog. Stage 2 is owner-approved. Stage 3 native foundation and smoke checks are complete, with Docker/PostgreSQL runtime verification pending infrastructure availability. Confirm contest deadline and remaining hours before Stage 4.

## Release scope

The proposed release centers on the journey from a resume or manually created profile to a matching result, prioritized gaps, assessment evidence, an actionable roadmap and a career simulator. A dashboard presents these results and progress. Application tracking is a stretch increment after the end-to-end core journey passes checks.

| Priority | Deliverables |
| --- | --- |
| Core | Auth/profile, text-based PDF/DOCX analyzer, editable manual job requirements, baseline and semantic scoring with a fallback, skill-gap report, curated MCQ verification, template-based learning roadmap, simulator, dashboard, responsive design and privacy/deletion controls |
| Stretch | Basic application tracker with all requested statuses, manual interview/follow-up dates and status totals |
| Later | AI mock interviews, generated assessments, isolated coding execution, scanned PDF OCR, job-description uploads, job sourcing, richer Kanban, automated reminders, adaptive scheduling and interview/application analytics |

Core acceptance criteria are defined in [requirements.md](requirements.md). Avoid adding later features within the month at the expense of working integration, safe data handling, evidence and regression checks.

## Estimated milestones

| Period | Work | Completion gate |
| --- | --- | --- |
| Week 1, days 1–5 | Owner review of Stage 1, Stage 2 Plan, then Stage 3 Set Up. Design API/database/ML contracts, select compatible versions, establish Git and testing/environment foundation, skeleton navigation, authenticated profile flow. | Approved scope and architecture, reproducible local startup, authenticated health/profile flow and a passing smoke check. |
| Week 2, days 6–10 | Stage 4 Build. Resume parsing and editing, private data operations, manual job descriptions, normalized skill extraction, baseline/semantic matching and gap reports. Initial versioned evaluation fixtures. | Real resume-to-match journey demonstrated, explained scores, corrected extraction, ownership and fallback tests pass. |
| Week 3, days 11–15 | Continue Stage 4 and Stage 5. Curated assessments, roadmap and progress, simulator, dashboard and responsive/accessibility work. Stretch tracker only if earlier core gates pass. | Complete core journey using real test data, matching and simulator consistency, assessment and progress persistence, actual ML evaluation run recorded. |
| Week 4, days 16–20 | Stage 5 Test, Stage 6 Debug, Stage 7 Review and Ship and Stage 8 Automate. Complete integration/E2E, defect regressions, security and usability review, CI, documentation and release candidate. | Validated results, recorded known limitations, evidence complete, CI checks, owner-reviewed release. Any push, publication or deployment follows explicit owner approval. |

Testing, debug evidence and automation may begin as soon as relevant implementation exists. Their formal reviews remain distinct lifecycle gates. Production deployment and supporting environments depend on owner approval, infrastructure access and release readiness. Days 18–20 should absorb unexpected setup, evaluation or integration work before taking on stretch features.

## Lifecycle and evidence plan

| Stage | Expected outputs | Verification | Suggested reasoning effort |
| --- | --- | --- | --- |
| 01 Understand | Requirements, personas, stories, acceptance criteria, scope and documentation | Owner approves problem, assumptions and MVP | Medium for scope and trade-offs |
| 02 Plan | Architecture/detail decisions, DB schema, API contract, ML protocol, security plan and task backlog | Design review and traceability to acceptance criteria | High for scoring/privacy and cross-module architecture |
| 03 Set Up | Git, compatible environment, Docker/PostgreSQL configuration, frontend/backend/test foundation | Local environment, smoke checks and actual tool versions | Medium for integration and dependency troubleshooting |
| 04 Build | Incremental implemented modules with meaningful commits | Feature-level verification and integration | Medium routinely, high for matching and data integrity |
| 05 Test | Unit/API/frontend/integration/E2E checks and reproducible evaluation | Actual reports, commands, baseline comparisons and known failures | Medium, high for evaluation design |
| 06 Debug | Bug reproductions, root cause notes, targeted fixes/regressions | Re-run failing case and affected checks | Medium, high for complex failures |
| 07 Review and Ship | Review findings, release documentation, deployment plan | Test evidence, security, performance, release approval | High for security and release readiness |
| 08 Automate | CI, evaluation automation, monitoring and approved deployment automation | Recorded workflow runs and monitoring behavior | Medium for pipelines, high for operational failure modes |

Use low effort for small routine edits when appropriate. These are recommendations for future tasks, independent of the actual model or reasoning setting used for any particular run. Record the actual settings only when observable or supplied by the owner.

## Risk register

| ID | Risk | Impact / likelihood (estimated) | Mitigation and release consequence |
| --- | --- | --- | --- |
| R-01 | Ten modules overwhelm a one-month solo schedule | High / high | Prioritize the core journey and limit curated role coverage. Keep tracker stretch and postpone mock interviews, advanced assessment and analytics. Recheck at each milestone. |
| R-02 | Resume formatting, ambiguous skills and requirement extraction produce errors | High / high | Editable extraction, provenance, narrow supported formats, validation fixtures and clear parse failures. Manual profile and requirement entry are release requirements. |
| R-03 | Semantic similarity misranks jobs or implies hiring certainty | High / medium | Transparent baseline, versioned evaluation data, component explanations, documented limitations and no hiring-probability language. Allow explicit fallback if semantic service/model is unavailable. |
| R-04 | Insufficient assessment and evaluation evidence | High / high | Curate a manageable supported role/skill set, review questions and labels, record coverage. Use held-out examples and measure actual metrics. Never equate assessment success with certification. |
| R-05 | Privacy leakage or malicious uploaded content / prompt injection | High / medium | Private storage, ownership tests, parser constraints, sanitized output, deletion, minimal data in model requests and optional external processing. Release only after relevant security checks. |
| R-06 | Runtime and dependency compatibility | Medium / medium | Validate Python/Node versions and ML library compatibility in Stage 2, choose reproducible versions during Stage 3. Docker and PostgreSQL tooling must be provisioned or an approved environment chosen. |
| R-07 | Local embedding download, model size or LLM costs | Medium / medium | Select and evaluate a practical pretrained model, cache only safe model resources, document latency and limits. Keep deterministic functions and avoid unnecessary training. |
| R-08 | Arbitrary code execution or sandbox escape | High / low within MVP | No executable assessments in MVP. Future code execution requires a separately reviewed isolated sandbox before availability. |
| R-09 | Competition rubric or infrastructure differs from assumptions | High / medium | Owner confirms current rubric, schedule and available services. Adapt proposed stages and record decisions and evidence before release. |
| R-10 | Unverified claims in competition evidence | High / medium | Capture exact prompts, commands, results, actual screenshots if relevant, commit IDs and human verification. Mark missing entries pending until confirmed. |
| R-11 | Data deletion leaves stale derived results | High / medium | Explicit provenance and referential deletion/invalidation design, transactional updates and tested ownership/deletion paths. |
| R-12 | Unavailable external AI provider blocks the user journey | Medium / medium | Use optional server-side AI adapter and supported deterministic fallbacks. Test without a provider key and disclose supported coverage. |

## Stage 2 implementation backlog and dependencies

| Order / task | Estimated focus days | Depends on | Acceptance trace / output |
| --- | ---: | --- | --- |
| P0 — Approve Stage 2, Git and runtime/Compose foundation | 2 | Owner approval, compatible runtime access | Lock dependencies, custom User before migration, DB/API/web startup, local docs commit, smoke; NFR-12 |
| P1 — Accounts, shell, profile and taxonomy/catalog seeds | 2 | P0 | US-01, US-11, role/skill IDs, profile revision, secure auth/owner flow |
| P2 — Resume validation, extraction, correction and deletion | 2 | P1 | US-02, US-12, synthetic PDF/DOCX fixtures and parser budgets |
| P3 — Jobs, classification, baseline and explained gaps | 2 | P1, P2 | US-03, US-04, deterministic scoring examples, confirmed requirements |
| P4 — Semantic model and comparable ranking | 1.5 | P3, approved model provisioning | US-03, baseline fallback, weighted factors, versioned local encoder |
| P5 — Curated MCQ bank and evidence | 1.5 | P1, P3 | US-05, objective marking and revision change |
| P6 — Roadmaps, simulator and dashboard | 3 | P3–P5 | US-06, US-09, US-10, real end-to-end data and responsive UI |
| P7 — Evaluation, security, accessibility, regression and CI | 4 | Core flow, began fixtures earlier | Stage 5–8 reports, actual metrics, checked release candidate |
| Buffer / P8 stretch tracker only if core gates stable | 2 | P0–P7 gates sufficient, time remains | US-08 or integration/debug buffer |

Total estimate 20 focus days, including overlapping planning and testing checkpoints. Task-level estimates are planning estimates, not measured effort; the one-month milestone dates remain subject to owner-confirmed deadline. Create synthetic/labeled data and test fixtures alongside each feature rather than waiting for the final week. If infrastructure or evaluation slips, use buffer and defer stretch. The core scope remains approved.

## Stage 2 handoff

Stage 1 has owner approval, and Stage 2 provides the detailed system, database, API, ML, scoring, dataset, UI, testing, security and deployment plans along with diagrams and decision records. Review outstanding assumptions below and the proposed [decision records](decisions/0001-approved-mvp-and-monolith.md).

Stage 3 was owner-approved and the development foundation was created. See [actual setup verification](evidence/03-setup/verification.md). Docker, WSL and PostgreSQL runtime provisioning remains pending separate approval, the local SQLite smoke fallback is explicit, and optional ML runtimes remain pending feature/evaluation provisioning. Stage 4 begins only after owner approval. Confirm competition deadline/rubric, initial role/assessment coverage, retention/hosting and optional AI consent as work reaches those features. Planned performance and model metrics are still unmeasured.
