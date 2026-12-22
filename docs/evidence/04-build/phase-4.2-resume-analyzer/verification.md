# Phase 4.2 — Intelligent Resume Analyzer verification

**Date** — 22 December 2026, UTC+05:30. The owner approved Phase 4.1 and requested Phase 4.2 only. The clean baseline was `53b8b3de0907198cd08089aeeaabd757236d32c9` on `feature/authentication-profiles`. The requested local branch `feature/resume-analyzer` was created from it. Phase 4.3 awaits approval.

## Objective, prompt and Codex capabilities

Implement an authenticated PDF/DOCX analyzer with private storage, bounded local extraction, canonical skill recognition, user-editable drafts, transparent quality checks, selected candidate profile import with real provenance, history and safe deletion. Retain Phase 4.1 account/profile workflows and the Stage 3 local foundation.

- [Exact supplied phase prompt](project-prompt.txt), SHA-256 `b929d7abb837f140aa4032b7cb58407fdc12d57639b9ded06b344483e7f8782f`.
- Codex capabilities used include repository and documentation inspection, Git branch creation, framework and parser reference research, architecture/security design, Python and TypeScript implementation, migrations, synthetic PDF/DOCX generation and manual fixture labeling, deterministic evaluation, unit/API/browser automation, debugging, screenshot evidence, documentation and local Git commits.
- Exact selected model and reasoning effort are unavailable from the observable tool results. Owner confirmation remains pending. Routine implementation and test work benefit from moderate effort; parsing resource boundaries, deletion, cross-module provenance and selection/revision logic justify higher effort. These recommendations do not establish the actual chosen settings.
- [ADR 0006](../../../decisions/0006-resume-analysis-phase.md) documents the contract and implementation choices. The existing virtual environment already contained pypdf 6.21.4, python-docx 1.2.0 and lxml 6.2.1. No dependency installation, system software installation, remote model loading or external resume data transmission was needed. MLflow/spaCy optional runtimes were unavailable; regex, taxonomy and section-based NLP provide the required deterministic functionality.

## Implemented features and methodology

| Area | Implementation | Principal files |
| --- | --- | --- |
| Upload and file lifecycle | Authenticated PDF/DOCX, configurable size up to 5 MiB, streaming size handler, signature check, random private storage and integrity verification, owner-scoped history and deletion | `backend/apps/resumes/storage.py`, `models.py`, `services.py`, `views.py`, `urls.py`, `serializers.py` |
| Text extraction | pypdf page text and python-docx paragraph/table order; bounded isolated subprocess, archive validation and typed errors for unsupported/malformed/encrypted/empty/image-only files | `backend/ml/preprocessing/documents.py`, `worker.py` |
| NLP and skills | NFKC, whitespace/bullet/heading preservation, regex email/phone, uncertain name and typed section rules, context-aware technical token boundaries, canonical alias normalization and evidence excerpts; 72 canonical skills, including 28 new skills | `backend/ml/preprocessing/resume.py`, `backend/ml/skills/extraction.py`, `backend/apps/skills/migrations/0004_resume_taxonomy.py` |
| Database and integration | Resume and ExtractionSlot, five new migrations, profile record and summary source FKs, manual/resume skill evidence constraints and grouped canonical summaries, revision/idempotence-aware confirm and independent-entry duplicate handling | `backend/apps/{resumes,profiles,skills,accounts}/`, `backend/config/settings/base.py` |
| Document checklist | Nine deterministic pass/review indicators; display passed count out of nine; corrections recalculate checks. Suggestions concern missing or unclear truthful descriptions and measurable outcomes, rather than hiring or ATS prediction. | `backend/ml/preprocessing/resume.py` and [ML design](../../../ml-design.md) |
| Frontend | Drag/drop and file input, progress, review and warnings, skill evidence and correction, candidate information/record selection, recommendation list, profile synchronization, history/reprocessing/deletion, account cleanup notices and mobile layout | `frontend/src/features/resumes/`, `frontend/src/features/profiles/ProfileForms.tsx`, app routes, dashboard and stylesheet |
| Evaluation and regression | Fixture generator, labeled corpus, reproducible metrics, API and component tests, browser workflow with isolated storage and database | `backend/ml/evaluation/`, `backend/tests/test_phase42_resumes.py`, `experiments/datasets/synthetic-resumes-v1/`, `frontend/tests/resume.test.tsx`, `frontend/e2e/resume.spec.ts` |

The validated OpenAPI schema contains **six resume paths and eight operations**: GET/POST `resumes/`, GET `resumes/limits/`, GET/PATCH `resumes/{id}/analysis/`, POST `resumes/{id}/extract/`, POST `resumes/{id}/confirm/`, DELETE `resumes/{id}/`. Current user/account and profile routes remain available. [API design and examples](../../../api-design.md) and [database design](../../../database-design.md) record the changes. The implementation commits contain the exact file manifests.

### Quality indicators and skill evidence

For a document the nine boolean checks cover important sections, summary length/clarity proxy, email and phone presence, skill organization, sufficient project description, sufficient experience description, complete education, repeated long descriptions and measurable outcomes. Count `sum(passed)` over nine; each check has a concrete suggestion when unmet. It is a document completeness aid, with optional experience or projects legitimately absent. The observed demo met eight checks, with experience absent. Canonical skill extraction uses exact boundaries including `C++`, `C#`, `.NET`, `Node.js`, and short-token context guards. Confirmed resume claims have reported strength 0.75, unconfirmed claims 0.50, and no assessment score. Confidence labels describe extraction, independent of competence. Existing manual/independent claims remain available and grouped by canonical ID.

## Actual synthetic skill evaluation

Corpus: [synthetic-resumes-v1](../../../../experiments/datasets/synthetic-resumes-v1/README.md), four PDF and four DOCX, six role-targeted held-out synthetic documents plus two development documents. Labels in [manifest](../../../../experiments/datasets/synthetic-resumes-v1/manifest.json) were manually assigned in fixture definitions before the successful evaluation. The split is project-authored in the same session as the rules; there is no independent human annotation or real-world test set. Metrics compare distinct canonical IDs per document. Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = harmonic mean of precision and recall, micro-averaged by split.

| Split | Documents | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 2 | 11 | 0 | 1 | 100.00% | 91.67% | 95.65% |
| Held-out synthetic | 6 | 33 | 0 | 0 | 100.00% | 100.00% | 100.00% |

The development miss was Statistics, which occurred in an education qualification outside the skill-search sections. It is retained in the results. No labels were changed to improve metrics. Held-out results are limited to these six curated documents and 33 positive labels. They do not establish real-world accuracy. Evaluation is deterministic and repeatable; actual per-document predictions and labels are in [evaluation-results.json](evaluation-results.json). [Evaluation screenshot](evaluation-results.png) is a real Edge browser capture of a rendered table derived directly from that JSON. MLflow is unavailable in the installed optional runtime, so JSON records the run. No training or matching evaluation occurred.

## Actual command results

Final local checks on 22 December 2026 use the existing virtual environment and Node installation. Development SQLite was migrated before live verification. Fresh browser-test databases and isolated private storage were used for each recorded run.

| Verification | Command or method | Observed result |
| --- | --- | --- |
| Git branch | `git status --short --branch`, `git log -4 --oneline`, `git switch -c feature/resume-analyzer` | Clean approved Phase 4.1 baseline; new feature branch created. |
| Models and migrations | Backend `manage.py makemigrations resumes profiles skills`, `manage.py migrate` and fresh test migrations | Five Phase 4.2 schema/seed migrations applied successfully, including two extraction slots and 28 skills. |
| Django checks | Backend `.\.venv\Scripts\python.exe manage.py check` and `manage.py makemigrations --check --dry-run` | 0 issues, no changes detected. |
| Python checks | Backend `.\.venv\Scripts\python.exe -m ruff check .`, `-m pip check` | All checks passed; no broken requirements. |
| Backend regression | Backend `.\.venv\Scripts\python.exe -m pytest -q` | **41 passed in 13.95 s**, 0 failed, 0 skipped (24 Phase 4.1 and earlier, 17 new cases). |
| OpenAPI validation | Backend `manage.py spectacular --validate --file "$env:TEMP/careercompass-42-schema.yaml"` | Exit zero, final schema no warnings/errors; six resume paths/eight HTTP operations. |
| Frontend format, TS and lint | Frontend `npm.cmd run format:check`, `npm.cmd run typecheck`, `npm.cmd run lint` | All passed. |
| Frontend regression | Frontend `npm.cmd test` | **18 passed in 4 test files**, 0 failed, 0 skipped, 15.17 s. |
| Production build | Frontend `npm.cmd run build` | TypeScript/Vite passed, 1,684 modules transformed, 2.38 s bundle build. |
| Live browser tests | Frontend `npm.cmd run test:browser` with Edge and isolated external servers | **3 passed in 44.4 s**, 0 failed, 0 skipped. Prior auth/profile journey, live health/theme journey and resume journey. |
| Dataset generation | Backend `.\.venv\Scripts\python.exe -m ml.evaluation.synthetic_resumes` | Four PDFs and four DOCX generated, manifest recorded, PDF producer pypdf and DOCX author python-docx. |
| Skill evaluation | Backend `.\.venv\Scripts\python.exe -m ml.evaluation.resume_metrics ..\experiments\datasets\synthetic-resumes-v1 --output ..\docs\evidence\04-build\phase-4.2-resume-analyzer\evaluation-results.json` with development settings | 8 documents, 72 canonical skills; observed metrics above; repeated final evaluation reproduced values. |
| Development preview | `curl.exe` loopback requests through Vite 5173 | `/`, health, readiness and auth CSRF HTTP 200; unauthenticated `/api/v1/resumes/limits/` HTTP 401, as expected. |
| Documentation and artifact verification | Python pathlib/re/hashlib and `git show` byte comparison | 30 Markdown files, 142 relative links, balanced code fences; exact original prompt byte match and all eight committed PDF/DOCX fixture files identical to evaluated workspace bytes. |
| Staged implementation review | `git diff --cached --check`, `git diff --cached --stat`, staged file review and common secret signature scan | Passed after marking generated PDF/DOCX binary; no matching common secret signatures, no real resumes or runtime DB/artifact directories staged. |

**62 automated tests passed.** Backend tests include valid PDF/DOCX extraction, invalid/oversized/empty upload, malformed/encrypted/blank/scanned files, unsafe archive entity declarations, oversized archive entry count, table extraction, aliases and false positives, cross-user endpoints, profile confirmation and duplicate preservation, revision/idempotence, deletion, cleanup failure/recovery and account deletion. Frontend tests cover selected-file validation, loading, errors, result rendering, edits, confirmation and deletion. The browser resume journey signs in, uploads synthetic DOCX, sees actual extracted skills and recommendations, corrects the institution, confirms import, verifies persisted education and five resume-reported skills in My Profile, checks 375px width and deletes the resume, then verifies removal of imported data. Original Phase 4.1 workflows also pass.

### Reproduce isolated browser run

Normal Playwright config launches servers automatically. The recorded Windows run used external servers because of the managed runner teardown issue documented in Phase 4.1. Stop the existing Vite project server first. In separate terminals:

```powershell
# backend directory
$env:DJANGO_SETTINGS_MODULE='config.settings.development'
$env:DATABASE_ENGINE='sqlite'
$env:SQLITE_DATABASE_PATH='phase42-e2e-' + [guid]::NewGuid().ToString('N') + '.sqlite3'
$env:ALLOWED_HOSTS='127.0.0.1,localhost'
$env:DJANGO_DEBUG='true'
$env:CSRF_TRUSTED_ORIGINS='http://127.0.0.1:5174'
$env:CORS_ALLOWED_ORIGINS='http://127.0.0.1:5174'
$env:DJANGO_SECRET_KEY=[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:JWT_SIGNING_KEY=[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
.\.venv\Scripts\python.exe -m config.browser_test_server
```

```powershell
# frontend directory, terminal 2
$env:API_PROXY_TARGET='http://127.0.0.1:8001'
$env:VITE_API_BASE_URL='/api/v1/'
npm.cmd run dev -- --host 127.0.0.1 --port 5174
```

```powershell
# frontend directory, terminal 3
$env:PLAYWRIGHT_CHANNEL='msedge'
$env:PLAYWRIGHT_EXTERNAL_SERVERS='true'
npm.cmd run test:browser
```

The backend helper sets a separate ignored `private_resumes/<test-db-stem>` file root. The browser fixture is the committed `dev-data-science.docx`. After final tests both isolated servers were stopped, and the standard Vite frontend on 5173 and existing Django backend on 8000 were verified.

## Errors and verified corrections

| Observed issue | Cause and fix | Rerun result |
| --- | --- | --- |
| PDF fixture generation initially failed with `AttributeError: PdfWriter.add_object` | Installed writer exposes the page's `replace_contents` API. Corrected fixture generation. | PDF generation and parser tests passed; four PDFs evaluated. |
| Initial schema validation warning on delete response | Used a raw `DictField` override; replaced with a typed pending-deletion serializer and improved nested evidence schema. | Final OpenAPI generation passed without warnings. |
| Initial frontend test typecheck failed | Testing Library role query does not accept `exact`; removed the unnecessary option. | Final typecheck, lint, Vitest and build passed. |
| First complete browser run had one failure after import/profile verification | Mobile document scrolled to 377 px at 375 px viewport due to intrinsic fieldset/grid width. Added min-width/min-inline-size and constrained mobile inputs/grid. | Complete second browser run 3 passed, including mobile width and deletion. |
| Staged Git whitespace check flagged valid PDF xref table spaces | Git text autodetection treated ASCII PDF fixtures as text and could normalize line endings. Marked PDF/DOCX as binary in `.gitattributes`, restaged and verified. | Staged check passed; document bytes preserved. |
| Evaluation screenshot special punctuation rendered as question marks | PowerShell-to-Node standard-input encoding. Re-rendered the actual results with ASCII separators. | Updated observed screenshot. |

## Security and remaining verification

The [Phase 4.2 security review](../../../security.md) documents boundaries and actual behavior. Parser subprocess uses sanitized environment, Windows Job Object committed-memory/active-process limits or POSIX resource limits, and wall timeout. DOCX archive count/expansion, XML entities and traversal are checked; PDF page/text/decompression bounds apply. API bearer authentication, owner-scoped lookups, size limits and per-user throttling apply. No public binary route. Selected imports are revision-bound and atomic, with independent data preserved. Resume and account cleanup handle failed filesystem operations and incomplete work.

Production Linux worker/container and separate OS identity/network/filesystem isolation, actual memory-exhaustion adversarial test, malware scanning, PostgreSQL multi-worker/concurrency locking, ingress caps and TLS/proxy settings, production cache and cleanup scheduling, backup/restore suppression, full vulnerability and accessibility audits remain unexecuted. Raw extraction has known limitations for nested tables, headers/footers, complex multi-column/diagram layouts and dates; scanned PDFs need OCR. Local extraction is English-heading oriented. External AI consent/provider runtime is pending, with no external AI transmission in this phase. A crash between filesystem write and database registration can leave an orphan file for operator reconciliation. Later scoring, matching, gaps and assessments remain outside this phase. Owner verification pending.

## Observed screenshots

The six UI captures came from the passing live Edge journey against the synthetic test account and isolated DB/private storage on 22 December 2026. The uploaded resume and its imported profile evidence were deleted before the scenario completed. No actual personal information, keys or tokens are shown.

- [Resume upload page](resume-upload.png)
- [Completed analysis and quality indicators](resume-analysis.png)
- [Extracted skills and supporting evidence](extracted-skills.png)
- [Improvement recommendations](improvement-recommendations.png)
- [Profile import confirmation](profile-import-confirmation.png)
- [Responsive mobile resume page](resume-mobile.png)
- [Evaluation results rendered from the measured JSON](evaluation-results.png)

## Local commits

| Commit | Scope |
| --- | --- |
| `468ff921ab71e60e43b51c8719561ff0fb3bd23d` | Private upload, bounded extraction, NLP and taxonomy, resume/provenance models, profile import and cleanup, backend regression tests and synthetic fixture/evaluation code and data |
| `1188ac702a88c62146608e1fe7b0f96f1aafe4cc` | Functional resume workspace, evidence display, account cleanup notice, responsive frontend and tests |

The final documentation/evidence commit follows on this feature branch. Its full hash is available from `git log`. No push, merge, publication or later module work was performed.
