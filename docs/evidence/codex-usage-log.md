# Codex usage and lifecycle evidence log

Record actual activity as development proceeds. Evidence files should contain reproducible observations, de-identified or synthetic test data, and truthful results. Leave unverifiable fields explicitly pending and update them only when confirmed.

## 2026-12-21 — Stage 01 Understand

| Field | Record |
| --- | --- |
| Date | 2026-12-21, workspace inspection recorded at 14:26:12 +05:30 |
| Lifecycle stage | 01 Understand |
| Objective | Inspect the workspace and development environment, define problem, personas, requirements, user stories, acceptance criteria, one-month MVP, risks, high-level architecture and milestones. Create Stage 1 documentation and evidence without application setup. |
| Prompt used | [Exact supplied project prompt](01-understand/project-prompt.txt), copied directly from the owner's pasted-text attachment. Section 10 specifies the initial Stage 1 task and approval gate. |
| Codex capability used | Local workspace inspection through PowerShell commands, environment/dependency inventory, requirements analysis, scope and architecture proposal, document authoring and documentation verification through local tools. |
| Model used | Exact selected model identifier unavailable in the session's observable tool results. Owner to record the model shown in the Codex interface, if available. |
| Reasoning effort | Actual selected reasoning effort unavailable. Owner to record the interface setting, if available. |
| Model/effort rationale | Medium effort is recommended for requirements analysis and scope trade-offs. Higher effort is reserved for detailed scoring, security and architecture in later stages. This recommendation does not establish the actual selected settings. |
| Files changed | `AGENTS.md`, `README.md`, `docs/requirements.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/database-design.md`, `docs/api-design.md`, `docs/ml-design.md`, `docs/testing-strategy.md`, `docs/security.md`, `docs/deployment.md`, `docs/evidence/codex-usage-log.md`, `docs/evidence/01-understand/project-prompt.txt`. Created the decisions directory and eight lifecycle evidence directories. Six detailed design/test/deployment documents are reserved stubs for later stages. |
| Commands executed | See the inspection and documentation commands below. |
| Tests performed | Workspace inventory, runtime/dependency probes, documentation structure, relative links, requirements identifiers, exact prompt preservation and file-type inventory. No application, ML or integration tests exist at this stage. |
| Actual results | Workspace started empty with no Git repository, dependency manifests or project code. Stage 1 documents and exact prompt artifact created. All documentation checks passed (13 nonempty files, 9 requested subdirectories, 18 relative links, 11 FRs, 13 NFRs and 12 user stories). No application code, installed dependencies, trained model, experiment metrics, Git commit, push or deployment. |
| Human verification | Owner explicitly approved Stage 1 on 21 December 2026 in the [Stage 2 prompt](02-plan/project-prompt.txt), directing retention of MVP scope, stack and modular monolith. |
| Associated Git commit | `83a2e62f449042720ae9783925ceb6ba8c163471` (documentation baseline created at Stage 3). |

### Workspace and environment inspection

| Probe | Commands or method | Observed result |
| --- | --- | --- |
| Workspace | `Get-Location`, `Get-ChildItem -Force`, `Get-ChildItem -Force \| Measure-Object`, `rg --files --hidden -g '!**/.git/**'`, search for `AGENTS.md` | Workspace root `geek_for_geeks` contained zero items. No pre-existing files or instructions were found. `rg` exited 1 because no files matched. |
| Git | `git rev-parse --is-inside-work-tree`, `git status --short --branch`, `git --version`, `git config --get init.defaultBranch`, `git config --get user.name`, `git config --get user.email` | No Git repository (repository-specific commands returned fatal errors). Git 2.56.1.windows.1, configured default branch `master`, user name/email not configured according to the probes. |
| Runtime | `Get-Command` for `python`, `py`, `node`, `npm`, `docker`, `git`, `uv`, `psql`, followed by `python --version`, `python -m pip --version`, `node --version`, `npm.cmd --version` | Python 3.12.4, pip 24.0, Node.js v26.14.0 and npm 11.21.3. Python launcher available. Docker CLI, `uv` and `psql` not found on PATH. No claims about installations outside PATH. |
| Python packages | Python `importlib.metadata.version()` probes for Django, djangorestframework, psycopg, PyJWT, scikit-learn, pandas, numpy, sentence-transformers, spacy, mlflow, pytest, openai, pypdf and python-docx | All listed packages unavailable in the inspected Python interpreter. No packages installed during inspection. |
| Inspection time | `Get-Date -Format 'yyyy-MM-dd HH:mm:ss K'` | `2026-12-21 14:26:12 +05:30` |
| Documentation creation | PowerShell `New-Item -ItemType Directory -Force` for the documentation/evidence hierarchy, `Copy-Item -LiteralPath` for the supplied prompt, Codex `apply_patch` to write Markdown | Documentation paths created, original prompt copied without editing. |
| Documentation verification | Inline `python -` via PowerShell here-string (standard-library `pathlib`, `re`, `hashlib`), `Get-ChildItem -Recurse -Force`, `git rev-parse --is-inside-work-tree` | Python verification exited 0. All 13 required files exist and are nonempty, all 9 requested subdirectories exist, 18 relative Markdown links resolve, all requirement/story identifiers are present, and all workspace files are Markdown or text. Original prompt byte-for-byte matches the preserved copy. Git still reported no repository, as expected for Stage 1. |

The SHA-256 digest of the preserved prompt is `9d52be052a715ea178b2d6afd93db8bfa148ba31df31672100d742002be5f5a7`. This records preservation of the exact supplied text, not a Git commit identifier.

### Decisions proposed for human review

- Core scope covers profiles, resume analysis, job matching, gaps, curated MCQs, roadmap, simulator and dashboard. Application tracker is stretch and mock interview and executable assessments are later.
- Keep the requested stack and use a modular monolith with a shared local scoring engine, optional semantic extension and an optional AI provider adapter. Details and versions are pending Stage 2.
- Create documentation paths for later stages with clearly labeled reserved content. Repository initialization and dependency setup remain Stage 3 activities.
- Evidence contains no fabricated experiments, metrics, screenshots, commit hashes, model IDs or reasoning settings. The owner should add the exact model and effort, if observable, and verify Stage 1 before authorizing the next stage.

## 2026-12-21 — Stage 02 Plan

| Field | Record |
| --- | --- |
| Date | 2026-12-21, workspace/runtime recheck at 14:34:45 +05:30, later documentation inventory at 14:52:06 +05:30 |
| Lifecycle stage | 02 Plan |
| Objective | Preserve approved MVP and stack, define implementation-oriented architecture, models, API, ML pipeline, transparent scoring, dataset/evaluation, UI, tests/security, Windows environment, milestones and decision records. Stop for owner approval before Stage 3. |
| Prompt used | [Exact Stage 2 owner prompt](02-plan/project-prompt.txt), copied from the supplied attachment. |
| Codex capability used | Workspace inspection, requirements/contract analysis, documentation editing, web research for official runtime/package/model documentation and dataset publisher/license information, Mermaid flow/sequence/ER diagrams, low-fidelity text wireframes, cross-document consistency and arithmetic/contrast verification. |
| Model used | Exact selected model identifier unavailable from observable session settings. Owner to record model shown in UI if available. |
| Reasoning effort | Actual effort setting unavailable. Owner to record setting if available. |
| Model/effort rationale | High effort recommended for architecture, score correctness, authorization and data lifecycle trade-offs; medium for routine documentation and scaffolding. Recommendation is not a claim about actual selected effort. |
| Files updated | AGENTS.md, README.md, requirements.md, architecture.md, database-design.md, api-design.md, ml-design.md, testing-strategy.md, security.md, deployment.md, roadmap.md and this evidence log. Paths other than root files are under docs/. |
| Files created | docs/scoring-design.md, docs/dataset-strategy.md, docs/ui-design.md; docs/diagrams/system-architecture.md, entity-relationships.md, application-workflows.md, wireframes.md; docs/decisions/0001-approved-mvp-and-monolith.md, 0002-data-and-scoring.md, 0003-auth-and-privacy.md, 0004-runtime-and-evaluation.md; docs/evidence/02-plan/project-prompt.txt. |
| Commands executed | See inspection, research and authoring record below. |
| Tests performed | Standard-library Python inline validation of documentation inventory, relative links, Markdown fences, model/ER correspondence, API rows, diagram/decision paths, seven hypothetical score/delta calculations, 30 theme contrast token pairs and exact prompt preservation. Application tests, real model evaluation, dependency resolution and rendered Mermaid preview remain pending. |
| Actual results | Owner-approved scope retained. Environment recheck observed Python 3.12.4, Node v26.14.0, npm 11.21.3, Git 2.56.1.windows.1, Docker/psql absent on PATH. Documentation verification exited 0: 25 files, 12 design/requirements docs, 56 relative links, 24 model entries in design/ER, 77 business/API operations (grouped methods counted individually), 4 diagram/wireframe files, 4 decision records, 7 hypothetical score/delta calculations correct, 30 planned contrast pairs met applicable thresholds, both prompts byte-identical. No app code, package installation, dataset download, trained model, measured ML metric, Git commit, push or deployment. |
| Human verification | Stage 1 approval confirmed, and owner explicitly approved Stage 2 in the [Stage 3 prompt](03-setup/project-prompt.txt) on 21 December 2026. |
| Associated Git commit | `83a2e62f449042720ae9783925ceb6ba8c163471` (documentation baseline created at Stage 3). |

### Actual commands and source review

| Activity | Tool or command | Outcome |
| --- | --- | --- |
| Read requested inputs | `Get-Content -Raw -Encoding UTF8` for prompt, AGENTS.md, README.md and existing docs, `rg --files --hidden` | Reviewed Stage 1 requirements, architectural overview, roadmap, reserved docs and evidence. |
| Runtime inventory | `Get-Date -Format 'yyyy-MM-dd HH:mm:ss K'`, `node --version`, `npm.cmd --version`, `python --version`, `git --version`, `Get-Command docker,psql -ErrorAction SilentlyContinue` | Recheck values recorded above. Command with unavailable tools returned exit 1; interpreted as absent from PATH only. |
| Git / diagram tool check | `Get-Command mmdc -ErrorAction SilentlyContinue`, `git rev-parse --is-inside-work-tree` | No standalone Mermaid renderer found on PATH. Git reported no repository. |
| Official runtime research | Web search/open [Node release schedule](https://github.com/nodejs/Release), [Vite 8](https://vite.dev/blog/announcing-vite8.html), [Django 5.2](https://docs.djangoproject.com/en/5.2/releases/5.2/), [Python release](https://www.python.org/downloads/release/python-31210/), [PostgreSQL version policy](https://www.postgresql.org/support/versioning/), [Docker Windows setup](https://docs.docker.com/desktop/setup/install/windows-install/) and package official metadata | Node 26 active LTS, Vite version floor documented, Django 5.2 supports Python 3.12 and PostgreSQL 17 is supported. Actual selected package versions/engine compatibility remain untested. |
| Dataset/model research | [Synthetic matching dataset card](https://huggingface.co/datasets/michaelozon/candidate-matching-synthetic/blob/main/README.md), [SkillSpan](https://github.com/kris927b/SkillSpan), [O\*NET license](https://www.onetcenter.org/license_db.html), [ESCO download](https://esco.ec.europa.eu/en/use-esco/download), [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [MPNet](https://huggingface.co/sentence-transformers/all-mpnet-base-v2) | Publisher metadata consulted, limitations and conditional license checks documented. No download or evaluation. |
| Security research | [OWASP file upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html), [OWASP prompt injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html), Django/DRF/Simple JWT docs | Proposed safeguards and tests, no verified operational controls yet. |
| Document authoring | `New-Item -ItemType Directory -Force` for docs/diagrams, `Copy-Item -LiteralPath` for Stage 2 prompt, Codex `apply_patch` for documents (initial duplicate-path patch rejected; used single update plus separate adds), `rg -n` for selected contract fields | Created documentation and source diagrams. No dependency/environment changes. |
| Final documentation verification | Inline `python -` via PowerShell here-string, using `pathlib`, `re`, `fractions`, `decimal`, `hashlib` and a WCAG contrast formula | Exit 0. Score/delta check results (two-decimal display): 76.38, 80.47, 28.65, 59.90, 31.25, 68.33, 75.00. Lowest tested contrast ratio was 3.56:1 (all 30 pairs passed their text or control threshold). This verifies proposed token pairs, not implemented accessibility. Mermaid source/fence and ER correspondence inspected, but no standalone renderer was available. |

Stage 2 prompt SHA-256 is `b1347f84f0c33aaa854d3dd5a82c7c7bc2d3f173515727138044ab900be4ed52`. This is a file digest, not a commit hash. Stage 2 ends with owner review before environment setup.

## 2026-12-21 — Stage 03 Set Up

| Field | Record |
| --- | --- |
| Date | 2026-12-21, initial runtime 19:51:04 +05:30, implementation check 20:25:16 +05:30 |
| Lifecycle stage | 03 Set Up |
| Objective | Initialize local Git, create a reproducible React/TypeScript shell and Django/DRF foundation with custom user and health checks, PostgreSQL/Compose and ML configuration, verification and CI. Preserve approved scope and wait for Stage 4 approval. |
| Prompt used | [Exact Stage 3 owner prompt](03-setup/project-prompt.txt), preserved byte-for-byte. |
| Codex capability used | PowerShell workspace inspection, public official web/package metadata research, project setup and code generation, scoped dependency installs, Git local commits, test execution/debugging, actual live HTTP and headless Edge browser verification, screenshot inspection, documentation and evidence. |
| Model used | Exact selected model identifier unavailable from observable tools. Owner can record interface selection. |
| Reasoning effort | Actual setting unavailable. Owner can record interface selection. |
| Model/effort rationale | Medium recommended for setup and test/debug, higher for auth/privacy/DB boundaries where necessary. This is a recommendation, not verified actual settings. |
| Files changed | [Verification report](03-setup/verification.md) details setup outputs. Created frontend/, backend/, experiments/README.md, scripts/init_env.py, Dockerfiles, docker-compose.yml, .env.example, .gitignore/.gitattributes, .github/workflows/ci.yml, three dependency manifests/locks with optional ML pins, test suites, exact prompt and actual browser screenshot. Updated README, AGENTS and approved design/deployment/testing/roadmap/decision status docs. Ignored local .env, venv, SQLite DB, node_modules, cache and build/test artifacts are not committed. |
| Commands executed | See [verification report](03-setup/verification.md); environment probes, git init/config/add/diff/commit/switch with local safety setting, python -m venv, pip install/freeze/check, npm install/package-lock-only/ls, Django makemigrations/migrate/check/runserver, pytest/ruff, npm formatting/lint/typecheck/test/build/dev, Playwright Edge browser test, direct HTTP and static YAML checks, git check-ignore and secret-signature scan. |
| Tests performed | Django checks/migration and 8 pytest smoke tests on isolated SQLite, 7 frontend unit/component tests, 1 browser test against real loopback services, frontend production build, package lock checks, git ignore/staged file checks and static Compose/CI checks. Optional ML direct metadata and scoring percentages checked. |
| Actual results | Final local suites all pass (8 + 7 + 1). Django and Vite started, health endpoints reached directly and through proxy, live screenshot recorded. Final documentation check at 20:29:21 +05:30 passed 25 Markdown files, 89 relative links, balanced fences, all three prompt byte matches for source and committed blobs, 10 app configs, scoring total and pinned workflow action/Compose static checks. PostgreSQL/Docker unavailable, SQLite temporary fallback explicitly disclosed; runtime/remote CI checks unexecuted. Optional heavyweight ML runtime not installed; no model/dataset downloads, measured ML results or deployment. Initial registry/Git permissions, React lint and Node 26 storage test problems corrected as recorded in report. |
| Human verification | Stage 2 approved. Stage 3 subsequently approved in the [Phase 4.1 prompt](04-build/phase-4.1-authentication/project-prompt.txt). Owner supplied Git author identity for repository-local use, not included in evidence text. |
| Associated Git commits | Baseline `83a2e62f449042720ae9783925ceb6ba8c163471`; tested setup `34ddbdbb6aa1022b59b5282f7242b17bf65107cd`; evidence `d78b74c2d0cd24be5555dbabb15b17f4ff42d9fd`, branch `setup/stage-3`. No push. |

Stage 3 [actual screenshot](03-setup/live-dashboard.png) is an observed browser capture, not mock analytics. Prompt SHA-256 `98545a5e043ea7039ccb6aed4adf9e1b5e73538849d77548c10f6b7541397d10`. See [verification](03-setup/verification.md) for actual version lists, constraints and error recovery.

## 2026-12-21–22 — Stage 04 Build, Phase 4.1

| Field | Record |
| --- | --- |
| Date | 21–22 December 2026, local time UTC+05:30. Final browser and regression verification on 22 December. |
| Lifecycle stage | 04 Build, Phase 4.1 Authentication and Candidate Profile Management |
| Objective | Implement secure revocable JWT sessions, owner-scoped candidate profile models and APIs, accessible auth forms, guided onboarding, editable profile sections, accurate dashboard and automated verification while preserving the Stage 3 foundation. |
| Prompt used | [Exact Phase 4.1 prompt](04-build/phase-4.1-authentication/project-prompt.txt). SHA-256 `ecc70352a73d61cc0f2ea4808da2f52de1c4c6ac7e36437db15ba99c9e1c76ab`. Owner also directed continuation. |
| Codex capability used | Local workspace and Git inspection, official framework documentation research, contract refinements, Django/DRF and React/TypeScript implementation, migrations, automated tests and debugging, browser automation, screenshots, documentation, local Git commits. |
| Model used | Exact selected model identifier unavailable from observable tool results. Owner confirmation pending. |
| Reasoning effort | Actual setting unavailable. Owner confirmation pending. |
| Model/effort rationale | Routine implementation and verification benefit from moderate reasoning; higher effort is recommended for token lifecycle, ownership and concurrency decisions. Actual selected settings are unverified. |
| Architecture decision | [ADR 0005](../decisions/0005-auth-profile-phase.md), recorded before implementation. Existing stack and modular monolith retained; no additional dependencies or system software installed. |
| Files changed | Account/session, profile, jobs and skills catalogs, API config/settings/URLs, migration and seed files, backend tests, auth/profile frontend features, protected routes, dashboard/settings, stylesheet, unit and E2E tests, Playwright config, README, AGENTS and domain/security/test/deployment documentation. Detailed path inventory in the verification report and commit manifests. |
| Commands executed | See [verification report](04-build/phase-4.1-authentication/verification.md) for actual commands, observed failures and corrections, test results and isolated browser reproduction commands. |
| Tests performed | Django migrations/check, migration check, Ruff, pip check, pytest, OpenAPI validation, frontend format/typecheck/lint/Vitest/build, live Edge Playwright isolated-server tests, development proxy probes and staged Git inspection. |
| Actual results | 24 backend + 13 frontend + 2 browser tests passed (39 total, 0 final failures and 0 skips). Validated schema contains 21 Phase 4.1 paths and 40 operations. Real browser journey includes signup, login, onboarding, CRUD, logout/protected routes, password change and account deletion. Screenshots captured from real synthetic browser data. SQLite local verification only; PostgreSQL concurrency, Docker, remote CI, production/HTTPS verification, dependency vulnerability audit and full accessibility audit pending. |
| Human verification | Stage 3 approved; Phase 4.1 subsequently approved in the [Phase 4.2 prompt](04-build/phase-4.2-resume-analyzer/project-prompt.txt). Owner to confirm actual interface model and reasoning effort if available. |
| Associated Git commits | Branch `feature/authentication-profiles`, baseline `d78b74c2d0cd24be5555dbabb15b17f4ff42d9fd`; backend `45fb02cfcd24f4c2ca001acb334ba0233ba308b9`; frontend `08dd21ab64846b11f0e4f1a5864d1202ee916d3f`; evidence `53b8b3de0907198cd08089aeeaabd757236d32c9`. No push or merge. |

[Authenticated dashboard](04-build/phase-4.1-authentication/authenticated-dashboard.png), [desktop profile](04-build/phase-4.1-authentication/profile-desktop.png), [mobile profile](04-build/phase-4.1-authentication/profile-mobile.png). Phase 4.2 was subsequently owner-approved.

## 2026-12-22 — Stage 04 Build, Phase 4.2

| Field | Record |
| --- | --- |
| Date | 22 December 2026, local time UTC+05:30. |
| Lifecycle stage | 04 Build, Phase 4.2 Intelligent Resume Analyzer |
| Objective | Implement authenticated private PDF/DOCX upload, bounded local text processing, canonical skill extraction, document quality checks, correctable analysis, user-confirmed profile import with provenance, history and safe deletion. Preserve approved Phase 4.1 functionality. |
| Prompt used | [Exact Phase 4.2 prompt](04-build/phase-4.2-resume-analyzer/project-prompt.txt), SHA-256 `b929d7abb837f140aa4032b7cb58407fdc12d57639b9ded06b344483e7f8782f`. |
| Codex capability used | Workspace/repository inspection, official parser/OS/framework reference research, architecture and security design, Django/DRF/Python and React/TypeScript implementation, migrations, synthetic PDF/DOCX generation, manually defined labels, deterministic evaluation, unit/API/E2E debugging, browser screenshots, local commits and documentation. |
| Model used | Exact selected model identifier unavailable from observable tools. Owner confirmation pending. |
| Reasoning effort | Actual selected reasoning effort unavailable. Owner confirmation pending. |
| Model/effort rationale | Moderate effort for typical implementation and verification; higher effort for parser limits, private storage/cleanup and transactional provenance design. Actual settings unverified. |
| Architecture decision | [ADR 0006](../decisions/0006-resume-analysis-phase.md). Existing pypdf/python-docx dependencies and stack retained. Deterministic offline analyzer; no new packages, external model or provider transfer. |
| Files changed | Resume domain model/services/storage/API/migrations/recovery command, profile and skill provenance/model/API changes, account cleanup, shared parser/NLP/taxonomy and tests, synthetic corpus and metrics scripts, resume frontend and evidence UI, browser and component tests, settings, README/AGENTS and design/security/deployment/evidence docs. See the detailed verification report and Git manifests. |
| Commands executed | [Verification report](04-build/phase-4.2-resume-analyzer/verification.md) records actual commands, errors/corrections and final test results, isolated browser reproduction and evaluation. |
| Tests performed | Migrations, Django check, migration consistency, Ruff/pip check, backend pytest, OpenAPI validation, frontend format/typecheck/lint/Vitest/build, live Edge tests, canonical skill evaluation, real development proxy requests and staged file review. |
| Actual results | 41 backend + 18 frontend + 3 browser tests = 62 passed, 0 final failures and skips. Six resume paths and eight operations validated. Eight synthetic documents (2 development, 6 held-out synthetic); development TP/FP/FN 11/0/1, precision/recall/F1 100%/91.67%/95.65%; held-out 33/0/0, 100%/100%/100%. These limited fixture metrics do not establish general accuracy. Successful browser journey verified review, profile import, mobile width and deletion. MLflow unavailable; actual JSON metrics and screenshots saved. PostgreSQL concurrency, Docker/production and full security/accessibility checks still pending. |
| Human verification | Phase 4.1 approved; Phase 4.2 subsequently approved in the [Phase 4.3 request](04-build/phase-4.3-job-matching/project-prompt.txt). Owner confirmation of actual interface model/reasoning effort requested if visible. |
| Associated Git commits | Branch `feature/resume-analyzer`; baseline `53b8b3de0907198cd08089aeeaabd757236d32c9`; backend/evaluation `468ff921ab71e60e43b51c8719561ff0fb3bd23d`; frontend `1188ac702a88c62146608e1fe7b0f96f1aafe4cc`; evidence `2f8be784e049800c784cc2767aa48a07eae7eb43`. No push or merge. |

[Upload capture](04-build/phase-4.2-resume-analyzer/resume-upload.png), [analysis](04-build/phase-4.2-resume-analyzer/resume-analysis.png), [skill evidence](04-build/phase-4.2-resume-analyzer/extracted-skills.png), [recommendations](04-build/phase-4.2-resume-analyzer/improvement-recommendations.png), [import confirmation](04-build/phase-4.2-resume-analyzer/profile-import-confirmation.png), [mobile](04-build/phase-4.2-resume-analyzer/resume-mobile.png), [evaluation results](04-build/phase-4.2-resume-analyzer/evaluation-results.json) and [evaluation screenshot](04-build/phase-4.2-resume-analyzer/evaluation-results.png). Phase 4.3 was subsequently owner-approved.

## 2026-12-22–23 — Stage 04 Build, Phase 4.3

| Field | Record |
| --- | --- |
| Date | 22–23 December 2026, UTC+05:30. Evaluation and unit verification on 22 December; final successful browser verification on 23 December. |
| Lifecycle stage | 04 Build, Phase 4.3 ML/NLP and Explainable Job Matching |
| Objective | Implement owned job text CRUD, classified and reviewable requirements, identity-free candidate representation, overlap-safe duration, versioned rule/hybrid scoring, actual local Sentence Transformer, explanation snapshots/consistent rank, synthetic evaluation and MLflow. Preserve Phase 4.2. |
| Prompt used | [Exact Phase 4.3 prompt](04-build/phase-4.3-job-matching/project-prompt.txt), SHA-256 `bff189cfe68292bf275c5ee9186642da44fe2c494245bafb6bf94f49e356d0f1`. Owner subsequently requested continuation. |
| Codex capabilities | Workspace/source/design review, official model reference research, model/dependency dry run and approved provisioning, architecture, Python and TS/React code, shared scoring/privacy design, manually specified synthetic labels, migrations, genuine CPU embeddings/evaluation, MLflow local tracking/UI, automated tests, browser automation/screenshots, error recovery, Git commits and documentation. |
| Codex model used | Exact selected interface model identifier unavailable from observable tools; owner confirmation pending. The local application embedding model is independently verified MiniLM, as recorded below. |
| Reasoning effort | Actual interface effort unavailable. Owner confirmation pending. |
| Model/effort rationale | Higher effort recommended for shared compatibility math, data minimization, experience and concurrency/version invariants. Moderate effort for routine implementation and verification. Actual selected settings remain unverified. |
| Architecture decision | [ADR 0007](../decisions/0007-explainable-matching.md). Immutable Apache-2.0 all-MiniLM-L6-v2 revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`, publisher safetensors SHA-256 verified, all 11 model files checked, CPU and local only. Optional Sentence Transformers 5.7.0, Torch 2.16.0, MLflow 3.19.0 installed; no system software or customer data transferred. |
| Files changed | Job/requirements/matching models/services/API/migrations, taxonomy, shared scorer/representation/encoder/provisioning, optional dependency pins, synthetic fixtures/evaluation/MLflow scripts and backend tests, job management/review/charts/ranking frontend and browser/component tests, README/AGENTS and relevant design/privacy/deployment/evidence docs. Exact manifest in commits and verification report. |
| Commands executed | [Detailed verification report](04-build/phase-4.3-job-matching/verification.md) records real provisioning, migration, testing, evaluation, observed errors/fixes, browser reproduction and proxy checks. |
| Tests performed | Django migration/check/schema, Ruff/pip check, pytest (including real encoder), TypeScript/format/lint/Vitest/build, full live Edge suite, actual synthetic skill/ranking evaluation, paired identity invariance, deletion/stale and ownership, real proxy and local MLflow checks. |
| Actual test results | 56 backend + 24 frontend + 4 browser tests = 84 passed, 0 final failures or skips. Three migrations applied, 9 job/match paths and 12 operations validated. Actual hybrid E2E example stored 37.1417 and second job 9.7937, ordered in same semantic mode. Prior auth/resume workflows pass. |
| Evaluation results | 13 candidates, 12 jobs, 88 pairs, 86 skills. Development skill TP/FP/FN 20/1/0, F1 97.56%; held-out 46/3/0, F1 96.84%. Held-out baseline vs hybrid NDCG@3 .920895/.936072 and NDCG@5 .948243/.970733; top-1 unchanged. Genuine hybrid covered all 13 queries; four actual MLflow runs. Fixed weights, one no-relevant query excluded from recall/NDCG, synthetic-only limited evaluation. [Raw measured results](04-build/phase-4.3-job-matching/evaluation-results.json). |
| Human verification | Phase 4.2 approved, Phase 4.3 owner review pending. Owner to confirm actual interface model/effort if visible. |
| Associated Git commits | Branch `feature/explainable-job-matching`; baseline `2f8be784e049800c784cc2767aa48a07eae7eb43`; backend/evaluation `6f678c99f554624fb4a7740989f607be4d3efe86`; frontend `33f228c2dfb792d6983b3924cdf1bd101ba3ec85`; evidence commit follows. No push/merge. |

[Job submission](04-build/phase-4.3-job-matching/job-submission.png), [reviewed requirements](04-build/phase-4.3-job-matching/extracted-requirements.png), [actual hybrid report](04-build/phase-4.3-job-matching/compatibility-report.png), [factor contributions](04-build/phase-4.3-job-matching/factor-contributions.png), [skill evidence](04-build/phase-4.3-job-matching/matched-missing-skills.png), [ranked jobs](04-build/phase-4.3-job-matching/ranked-jobs.png), [mobile](04-build/phase-4.3-job-matching/job-matching-mobile.png), [measured evaluation](04-build/phase-4.3-job-matching/evaluation-results.png), [actual MLflow runs](04-build/phase-4.3-job-matching/mlflow-experiments.png). Phase 4.4 subsequently received owner approval.

## 2026-12-23 — Stage 04 Build, Phase 4.4

- Objective and prompt: [Skill-Gap Analysis owner request](04-build/phase-4.4-skill-gap-analysis/project-prompt.txt).
- Codex capabilities: repository inspection, Python/DRF and React/TypeScript implementation, shared scoring reuse, ownership validation, regression tests, lint correction, documentation and local Git. Reused existing services to preserve scoring consistency without new models or dependencies.
- Changes and commands: [Phase 4.4 verification](04-build/phase-4.4-skill-gap-analysis/verification.md). Matching API and scoring engine, gap page/navigation, focused backend and frontend tests.
- Results: 59 backend and 25 frontend tests passed. Ruff, Django checks, migration consistency, OpenAPI validation, frontend lint, typecheck and build passed. Browser/PostgreSQL verification pending.
- Actual Codex model and reasoning effort unavailable; owner confirmation requested if visible. Human verification of Phase 4.4 pending.
- Git: baseline `c42857d8d57d1aa7ed1da843783d8225a9af5eed`; associated local Phase 4.4 commit contains this entry. No push or merge.

## 2026-12-28 — Stage 04 Build, Phase 4.5

- [Owner prompt](04-build/phase-4.5-skill-verification/project-prompt.txt) approved Phase 4.4 and requested skill verification.
- Codex used repository inspection, Django migrations, curated MCQ authoring, Python and React implementation, tests and Git. Reused canonical evidence and profile revisions for consistent scoring and stale detection. No new dependencies.
- [Verification and commands](04-build/phase-4.5-skill-verification/verification.md) cover the assessment app, profile and match integration, UI, tests and design docs. SQLite migrated successfully. 65 backend and 28 frontend tests passed, with lint, type, schema and build checks passing.
- Model and reasoning effort unavailable. Owner confirmation requested if visible. Human review of Phase 4.5 pending.
- Local branch `feature/skill-verification`, implementation `5ed71b2bd09a7818526c60fa22e4412efe2a0fe8`. No push or merge.

## 2026-12-28 — Stage 04 Build, Phase 4.6

- [Owner request](04-build/phase-4.6-learning-roadmap/project-prompt.txt) approved Phase 4.5 and requested a personalized learning roadmap.
- Codex inspected existing services, implemented Django models, APIs and a React page, authored local practice briefs, ran tests and committed changes. Reused current match gaps and assessment availability for deterministic recommendations without new dependencies.
- [Verification and commands](04-build/phase-4.6-learning-roadmap/verification.md) cover scheduling, progress, regeneration, ownership and assessment links. SQLite migration applied. 70 backend and 32 frontend tests passed, along with lint, types, schema and build checks.
- Codex model and reasoning effort unavailable. Owner confirmation requested if visible. Human review pending.
- Local branch `feature/learning-roadmap`, implementation `d032b904e0cfcb45fd69acba22ef3556196df8f6`. No push or merge.

## 2026-12-28 — Stage 04 Build, Phase 4.7

- [Owner prompt](04-build/phase-4.7-career-simulator/project-prompt.txt) approved Phase 4.6 and requested the career simulator.
- Codex inspected the shared scorer and gap preview, implemented a read-only Django API, React comparisons and roadmap links, ran tests and committed changes. Shared coverage math prevents double counting.
- [Verification and commands](04-build/phase-4.7-career-simulator/verification.md) record 75 backend and 36 frontend tests passing, plus lint, type, schema and build checks.
- Codex model and reasoning effort unavailable. Owner confirmation requested if visible. Human review pending.
- Local branch `feature/career-simulator`, implementation `113d638abd6f010bdbc7396c3507a715bc89e999`. No push or merge.

## 2026-12-28 — Stage 04 Build, Phase 4.8

- [Owner prompt](04-build/phase-4.8-dashboard/project-prompt.txt) approved Phase 4.7 and requested dashboard integration.
- Codex inspected existing services, built the authenticated summary and React dashboard, connected workflow links, implemented demo seeding, ran tests and captured browser evidence. Existing services supplied all metrics and grades.
- [Verification, commands and captures](04-build/phase-4.8-dashboard/verification.md) record 79 backend, 39 frontend and four Edge tests passing. Lint, types, schema, migration consistency and build passed.
- Exact Codex model and reasoning effort unavailable. Owner confirmation requested if visible. Human review pending.
- Local branch `feature/dashboard-integration`, implementation `a70d2cd3e8e083a2bfd1f9c8a31fd63434c77921`. No push or merge.

## 2026-12-28 — Stage 05 Test

- [Owner prompt](05-test/project-prompt.txt) approved Stage 4 and authorized tests only. Codex extended pytest and Playwright coverage, ran regressions, inspected accessibility, audited dependencies and verified local MLflow records. Isolated scanner tools preserved the application environment.
- [Testing report](05-test/testing-report.md) records commands, results and reproduction steps. Final counts were 81 backend passes and one diagnostic failure, 39 frontend passes and four browser passes. No skips. Eight distinct dependency advisories and one accessibility rule recorded. PostgreSQL and Docker blocked.
- Exact Codex model and reasoning effort unavailable. Owner confirmation requested if visible. Human review pending.
- Local branch `test/stage-5-regression`, test commit `ad2a3202c04f32d41e000dee736738eabffc545a`. No application fixes, push, deployment or merge.

## 2026-12-28 — Stage 06 Debug

- [Owner prompt](06-debug/project-prompt.txt) approved Stage 5 and authorized fixes. Codex reproduced the findings, checked advisories, updated Python pins, scoped fallback explanations, corrected chart focus and added explicit production HSTS controls.
- [Debugging report](06-debug/debugging-report.md) records commands, regression changes, browser measurements and remaining limitations. 88 backend, 39 frontend and four Edge tests passed. Pillow remains affected. PostgreSQL and Docker verification blocked.
- Model and effort unavailable. Owner confirmation requested if visible. Human review pending.
- Local branch `fix/stage-6-debug`, fix commit `f3fe9294199c98533e88508f7723d05ca2db437e`. No push, merge or deployment.

## 2026-12-28 — Local publication preparation

- Owner requested a public repository review, preservation of history and preparation of local main pending URL and push approval. Codex inspected Git history, tracked content, synthetic documents, screenshots, ignore rules and setup instructions. Model and reasoning effort unavailable. Owner verification pending.
- Reviewed all 25 existing commits with `git rev-list --objects --all` and `git cat-file --batch`. No live credentials or private resumes detected. Personal Git email remains visible in metadata. The Stage 6 Pillow advisory remains open.
- Updated README.md, .gitignore and the optional MiniLM test in backend/tests/test_stage5_integration.py for fresh checkouts. Pytest passed three integration cases with the model. Without it, one fallback passed, two model cases skipped and 15 were deselected. Ruff lint, formatting and pip check passed.
- This local preparation commit includes the evidence entry. Publication awaits explicit approval.

## 2026-12-28 ? Stage 7 Review and Ship

- Owner approved Stage 6 and requested local release preparation, security review, runnable fallback and deployment guidance. Codex inspected Git objects, dependency metadata and production boundaries, separated runtime and evaluation dependencies, prepared HTTPS configuration, tests and README. Model and effort unavailable. Owner verification pending.
- [Review and commands](07-review-ship/review.md) ? [Release notes](07-review-ship/release-notes.md). Backend 89 and frontend 39 passed. Four browser journeys passed across retries. Optional Pillow advisory, Git email exposure and infrastructure checks remain open.
- The local release commit contains this entry. No push or deployment.

## 2026-12-29 ? Stage 8 Automate

- [Exact owner request](08-automate/project-prompt.txt) approved Stage 7 and authorized local automation. Codex inspected existing workflows, verified action pins, edited CI and test fixtures, ran local checks, validated MLflow and packaged committed source. Model and effort unavailable. Owner review pending.
- [Eight-stage evidence pack](08-automate/evidence-pack.md) ? [Monitoring](08-automate/monitoring.md) ? [Submission checklist](08-automate/submission-checklist.md). The automation commit is `b1136c42e03004b724ee5e1858c29b639a5265e3`. The final evidence revision is embedded in the archive ZIP comment.
- Kept full ML evaluation manual and isolated browser tests from model startup. Local checks passed 89 backend, 39 frontend and four Edge journeys without retries. Nine Axe states had zero violations. Four MLflow records verified. Core audits and actionlint passed. Hosted CI, PostgreSQL, Docker and deployment pending.
- Ran `python scripts/release_archive.py` and verified the candidate sidecar. Extracted the automation commit into a new directory and ran `python scripts/init_env.py --sqlite`, Django check, migrate and seed_demo with the existing clean runtime. Readiness returned HTTP 200 with SQLite fallback. No push or deployment.
- The extracted candidate passed npm ci and npm run build. The final evidence commit updates the log and checklist only. Regenerate the ZIP from that revision.

## 2026-12-29 - Stage 8 hosted frontend regression follow-up

- Owner requested diagnosis, a minimal fix and local verification before push approval. Codex used GitHub Actions job logs, local Chromium layout probes and frontend checks. Session records show gpt-6.2-sol with high effort. Owner review pending.
- [Run 52450812071](https://github.com/Yeagerist11/careercompass-ai/actions/runs/52450812071/job/162256193640) on `1de7663` passed backend and Docker checks. The frontend journey measured 804 px at 768 px. Three browser tests passed, one failed and the archive job was skipped.
- A local resize probe captured the previous 509 px Recharts wrapper inside a 424 px container, yielding 806 px before the resize callback. A separate DejaVu Sans probe found persistent toolbar overflow. Allowed the toolbar actions to shrink and synchronized the test with the resized SVG. The original width assertion and zero retries remain.
- Chromium passed all four journeys with `npm run test:browser -- --workers=1`. Axe found zero violations across nine states. DejaVu Sans and Liberation Sans fit at 768 and 375 px after layout settled. Formatting, lint, TypeScript, all 39 unit tests and production build passed. This local fix commit awaits push approval and hosted verification.

## 2026-12-29 ? Retrospective Codex evidence export

- The owner requested all project chats, responses, timings, models, effort, tokens and capabilities. Codex inspected the local VS Code session and attachments, extracted completed user and assistant messages and reconciled response usage with turn and thread counters. The [session summary](08-automate/session-summary.md) provides the recovered settings for all eight stages.
- Python generated an offline HTML viewer, Markdown transcript, CSV ledgers and ZIP. Edge verified search, role filters and image loading. The ZIP passed integrity and SHA-256 checks. Detailed files remain in the ignored local cache for owner review. The source revision is 1de7663. Human review is pending. No publication or deployment.

## 2026-12-29 ? Challenge PDF

- The owner requested one sanitized PDF under 10 MB using Understand, Plan, Build, Test, Review, Document, Ship and Automate. The exact request is in the PDF at turn 22. Codex read the project evidence, local session and six prompts, reconciled usage and generated a bookmarked PDF with ReportLab. The settings at the request were gpt-6.2-sol and high effort. The open turn's final usage and duration were unavailable at export.
- Verified 120 pages and 599,324 bytes with PyMuPDF and pypdf. Rendered all pages, reviewed layouts, checked text and confirmed 134 original message headers. The report covers 21 completed turns and the current request, with 29 commits through 1de7663. The detailed PDF is local. Owner review pending. No application changes, publication or deployment.

## 2026-12-29 - Approved push and hosted verification

- The owner approved pushing the frontend fix. Codex verified the remote tip, pushed only dfc9b59 to main, and inspected GitHub Actions job logs and artifact metadata. [Run 52474533340](https://github.com/Yeagerist11/careercompass-ai/actions/runs/52474533340) succeeded. Frontend passed 39 unit tests and all four Chromium journeys without retries. PostgreSQL backend passed 87 tests with two optional MiniLM tests skipped. Docker smoke and archive jobs passed. GitHub listed source artifact 18123953757.
- Hosted verification applies to this revision. No deployment was performed. This post-run entry is local. Human review pending.

## 2026-12-29 - Password minimum adjustment

- The owner requested an eight-character minimum on the registration form. Codex aligned registration and password changes in Django and React, updated the security documentation and checked the length boundary. Other password validators remain active.
- The account API suite passed 17 tests, including seven-character rejection, eight-character registration and an eight-character password change. Six frontend authentication and profile tests, Ruff and TypeScript passed. Local edits only. Human verification pending.

## 2026-12-29 - Resume upload repair

- The owner reported an unexpected error on Resume Analyzer. Codex used a synthetic PDF, development API requests, read-only database counts and temporary exception diagnostics. The running Django process returned HTTP 500 at private file creation with PermissionError. No resume row had been saved. Removed diagnostic instrumentation.
- Updated only the ignored development storage setting and restarted the local backend to reload its environment. Preserved the prior directory and its test subdirectories. Added a safe 503 response for unavailable storage and an API regression test.
- A synthetic upload via the frontend proxy returned 201 and extraction returned 200. Account cleanup returned 204. The database retained the two original accounts, zero resume rows and no occupied extraction slots. All 18 resume API tests, five frontend resume tests and Ruff passed. The original document was not inspected. Owner verification pending. Local changes only.
