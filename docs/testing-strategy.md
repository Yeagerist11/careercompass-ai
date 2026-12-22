# Testing strategy

**Status** — Phase 4.2 verification passed 41 backend tests on isolated SQLite, 18 frontend unit/component tests and 3 live Edge browser integration tests (62 total). Includes Phase 4.1 regression coverage, PDF/DOCX upload/parse, malformed/unsupported files and limits, canonical extraction, corrections, private storage and deletion, idempotent owner-scoped import and retryable cleanup. Eight synthetic documents were evaluated for canonical skill extraction. PostgreSQL concurrency, full deployment security checks and later domain/evaluation tests remain pending. See [Phase 4.2 results](evidence/04-build/phase-4.2-resume-analyzer/verification.md) and [Phase 4.1 results](evidence/04-build/phase-4.1-authentication/verification.md).

## Test layers and proposed tooling

| Layer | Tools | Purpose / fixtures |
| --- | --- | --- |
| Backend units | pytest, pytest-django, Python stdlib mocks | Pure functions (extraction rules, aliases, scoring, evidence merge, duration, template ordering, grade calculation), no database unless needed |
| API and integration | DRF APIClient, pytest-django, PostgreSQL test database | Actual migrations, auth/CSRF/JWT, ownership, CRUD, revision conflicts, parser/storage integration and atomic writes |
| Frontend units/components | Vitest, React Testing Library, user-event, jsdom | Accessible interactions, form validation, route guard, Axios service behavior (mock network), upload status, correction, score display, errors |
| Browser E2E | Playwright against local/test Compose | Register → profile/resume → match → gaps → quiz → roadmap → simulation → logout; cross-user API verification and responsive screen sizes |
| ML/NLP evaluation | pytest for deterministic fixtures, offline CLI with Pandas/scikit-learn/MLflow | See [dataset-strategy.md](dataset-strategy.md). Baseline and semantic comparison on identical groups, quality and latency evidence. No external provider dependencies in routine tests. |
| Security/release | Dependency audit, Django check --deploy, OWASP-derived adversarial fixtures, Playwright keyboard checks | Authorization, upload resource constraints, secrets, prompt injection, token lifecycle and accessible rendering. |

Use synthetic accounts, short generated text PDFs and DOCX, target-role fixtures, malformed files generated safely with strict sizes and a temporary private file root. Mock provider and model for most deterministic tests; separately run a real pinned model evaluation after consent for download. Use fixed clock for experience current duration and JWT expiry. PostgreSQL integration validates real constraints, no SQLite substitutes for transactions or JSONB. Clean fixture data and temp files by test isolation. Keep test accounts and data isolated from development/production.

## Acceptance test matrix

| Requirement | Planned tests and expected result |
| --- | --- |
| FR-01 / US-01 | Valid/invalid registration, case-insensitive duplicate email, wrong password, no profile before onboarding, profile uniqueness, education/work/projects/certification CRUD, role selection, known zero vs unknown experience, If-Match conflict and transaction rollback. JWT signature/type/expiry, refresh rotation, concurrent refresh/replay, CSRF including login/refresh/logout, session revocation and account deletion. |
| FR-02 / US-02 | Valid text PDF/DOCX, parser field/section gold comparison, empty/scanned/encrypted/malformed/zip expansion and resource cap, unsupported MIME, filename traversal and 5 MiB boundary. Parse draft no implicit mutation, confirmation with selected/retained/corrected evidence, stale confirmation 409 and retry idempotence. Delete file + resume-derived records + match snapshots while retaining manual data, simulate storage failure and retry. |
| FR-03 / US-03 | Manual job create/edit/confirm, required vs preferred vs unspecified, aliases ReactJS/Postgres, negated/ambiguous tokens, rank two or more with stable ties. Known score worked examples, bounds and factor sum, required dominance, no duplicate/related-skill credit, missing profile/JD 422, explicit fallback and common-mode ranking, revisions/concurrency conflict and current cache. |
| FR-04 / US-04 | Fixtures for missing, partial, confirmed and demonstrated, required-before-preferred, priority rank and explanation, stale result label. UI text/value equivalent of charts. |
| FR-05 / US-05 | Curated active bank, unsupported skill empty catalog, start and freeze question order, correct keys excluded from public responses, wrong/duplicate/foreign answers rejected, atomic grade and evidence update, repeat identical submit, different resubmission 409, concurrent submit one result. Pass/partial/failed evidence thresholds and no arbitrary execution. |
| FR-06 / US-06 | Prioritized task generation, hours/week limits, day/week schedule, completion idempotence and reload, replan with changed profile/job preserves complete history, stale match rejected, roadmap no gaps gives clear empty state, retired tasks excluded from progress. |
| FR-07 / US-07 | Later interview requirements documented, no active unsupported route pretending to work. |
| FR-08 / US-08 | Stretch: CRUD and six statuses, required interview date, date validation, owner filters and status counts. No automatic reminder claim. |
| FR-09 / US-09 | Current vs hypothetical shared scoring config/mode, hypothetical strength max(actual,0.75), same applicability, nonnegative delta, multiple job comparison, clearing inputs, database snapshot unchanged after simulation, foreign job 404, concurrent profile change 409. |
| FR-10 / US-10 | Dashboard real current profile/job/gap, attempts, roadmap summary, optional tracker; null readiness/no target, old score marked stale, comparable ordering and no cross-user aggregate. |
| FR-11 / US-11 | Keyboard traversal, drawer focus trap and return, accessibility labels/status, contrast in both themes, chart text view, responsive 375/768/1440, 200% zoom, reduced motion, loading/empty/error/retry flows and safe route guards. |
| US-12 / NFR-02–05,13 | Cross-user list/detail/child/action tests for every private route, token and CSRF cases, password-confirmed delete with retry, provider missing key/timeout/injection rejected and templates used, no score/profile mutation by AI, identity-only paired score invariance, redacted logs, example secret-free config. |

## Regression, performance and release gates

- Backend CI runs pytest with PostgreSQL service, migration check, project system checks, deterministic ML fixture smoke. Frontend CI installs locked packages, typecheck, lint, Vitest, production build. Browser CI runs Playwright core journey after service health checks; store de-identified failure traces only. Full model evaluation may be a separately initiated job, pinned model cache safe and no private data.
- Test score examples using exact rational/decimal expectations and tolerance for floating operations, ensure stored decimal/display rounding. Document test query sizes, hardware and elapsed times. Benchmark typical CRUD p95 <=1s and warm single-job match p95 <=5s (targets only). Measure cold model loading and bounded parser behavior separately. Record actual sample count, machine and limits.
- For each reproduced bug record scenario/steps, failing output, root cause, minimal fix, regression test and rerun affected checks. A bug is closed after verified correction, not merely code change.
- Release gate: all critical core acceptance, auth/ownership/CSRF, scoring and deletion invariants pass; no unresolved critical security issues; evaluation report with actual metrics, fallback and limitations; accessibility smoke complete; no real personal data in fixtures/evidence; deployment and CI status observed. Any non-critical failing or skipped cases are documented with owner-approved release disposition. Do not claim production or test coverage before actual runs.
