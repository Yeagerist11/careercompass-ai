# Stage 5 — CareerCompass AI test report

28 December 2026, UTC+05:30. [Owner request](project-prompt.txt). Stage 4 baseline `8db0fe16d86df34e9f360e7d69aa125a304e405b`. Test commit `ad2a3202c04f32d41e000dee736738eabffc545a`. Windows, Python 3.12.4, SQLite, Edge. Synthetic data only. Application changes deferred to Stage 6.

## Final runs

| Suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| Django/pytest | 81 | 1 | 0 |
| React/Vitest | 39 | 0 | 0 |
| Playwright/Edge | 4 | 0 | 0 |
| Total | 124 | 1 | 0 |

The initial 79 backend and 39 frontend regressions passed. Three additional backend cases checked real encoder and disabled-mode consistency, private storage and expired-session access. The original API suite covered CSRF, rotation, replay, logout, password changes, owner isolation, malformed uploads, empty profiles, invalid submissions and stale data. The added test confirmed private DOCX storage, foreign-owner 404, public-media 404 and expired-session 401 on six protected routes.

The full browser journey registered one account, saved a profile, imported a DOCX, confirmed requirements, matched and ranked jobs, inspected gaps, submitted five answers (4 correct), completed a roadmap task, simulated evidence and returned to the dashboard. [Desktop](dashboard-desktop.png), [768 px](dashboard-768.png), [375 px](dashboard-375.png), [final dashboard](completed-workflow.png). Width assertions passed. Tab focus, skip link, mobile dialog Enter/Escape and focus return passed. Initial test setup needed a profile with safe semantic phrases, deterministic assessment answers and a fresh page for keyboard focus. Those harness corrections did not change application behavior.

## Defects for Stage 6

| ID and severity | Reproduction | Expected | Observed |
| --- | --- | --- | --- |
| T5-01 · Low | Run `pytest -q tests/test_stage5_integration.py -k configured-fallback`. With the encoder disabled, compare one confirmed job in auto mode across matching, preview and simulation. | Same explanation for the disabled semantic factor. | Match and preview use `semantic_disabled`. Simulator substitutes `ranking_common_baseline` even for one job. Numerical scores, weights, gap status, combined gain and database state agree. The final assertion fails intentionally to preserve the discrepancy. |
| T5-02 · Serious accessibility impact | Open a dashboard with current matches. Run axe on desktop and mobile or inspect `.dashboard-chart` containing the Recharts SVG. | Hidden content is excluded from keyboard focus, or the interactive chart is exposed to assistive technology. | The chart is focusable inside an `aria-hidden` wrapper. Axe flagged `aria-hidden-focus` on both dashboards. |

[Accessibility results](accessibility.json) cover nine states with axe-core 4.11.1 and WCAG 2.0/2.1 A and AA tags. Two occurrences of one rule. Contrast needs manual review on the match chart and two dashboard views. These checks are a smoke test.

## Dependency and configuration findings

[Audit summary](dependency-audit.json). npm audit reported zero advisories across 375 dependencies after a registry retry. pip-audit reported 14 records on 140 installed packages. Deduplication by advisory ID leaves eight findings across three packages. The checks identify affected versions. No exploit or malicious file was run.

| Severity | Reproduction and expected result | Actual finding |
| --- | --- | --- |
| High | Audit the installed PDF reader. Expect no affected version on the upload path. | pypdf 6.21.4 is affected by excessive memory use in CMap parsing. The worker has a 256 MiB limit. The advisory lists 7.2.0 as patched. [CVE-2026-150312](https://github.com/advisories/GHSA-vxwm-8m4v-3m2w) |
| Moderate | Audit the installed image library. Expect no affected version. | Pillow 13.0.0 has an ImageMath hardware exception advisory with no patched version listed. No ImageMath use was found in the resume pipeline. [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) |
| Five moderate, one low | Audit the installed package manager. Expect no affected installer. | pip 24.0 has six distinct installation and package handling advisories. The latest listed fix is 26.2.0. [Advisories and versions](dependency-audit.json) |
| Configuration review | Run Django `check --deploy` under production settings with isolated temporary keys. | W005 and W021 flag disabled HSTS subdomain coverage and preload. Domain suitability remains unverified. |

Docker and PostgreSQL runtime tests were blocked. No Docker CLI, engine pipe, PostgreSQL tools or services were found. The local 5432 probe failed and WSL reported unavailable. No system software was installed. Production behavior and PostgreSQL concurrency remain unverified.

## Reproducible evaluation

[Resume metrics](resume-results.json) reproduced development F1 0.9565 (2 documents) and held-out F1 1.0000 (6 documents). [Job metrics](matching-results.json) used 13 synthetic candidates, 12 jobs and 88 pairs. Held-out classification F1 was 0.9684. Baseline versus hybrid NDCG@3 was 0.920895 versus 0.936072. NDCG@5 was 0.948243 versus 0.970733. All four ranking metric sets matched Phase 4.3. Zero fallback queries in this evaluation. Synthetic fixtures do not establish real-world accuracy.

[MLflow verification](mlflow-verification.json) checked all four new local runs for FINISHED status, split, approach, dataset, model revision, 15 metrics per run and both artifacts against the report and original fixture. MLflow 3.19.0 stored the pre-tracking JSON and dataset in the existing local experiment.

## Commands

- Backend environment under `backend/` with `.venv/Scripts/python.exe`. Ran `-m pytest -q -ra --tb=short`, `-m ruff check .`, `-m ruff format --check .`, `-m pip check`, `manage.py check`, `manage.py makemigrations --check --dry-run` and `manage.py spectacular --validate --fail-on-warn --file <temp-schema>` using test settings. Fresh SQLite migrations passed. All checks except the documented assertion and audit findings passed.
- Frontend ran `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run format:check`, `npm.cmd test`, `npm.cmd run build` and `npm.cmd audit --audit-level=low --json`. Browser command `npm.cmd run test:browser -- --workers=1` used [isolated servers](../04-build/phase-4.3-job-matching/verification.md), Edge and `STAGE5_AXE_PATH` pointing at an ignored-cache copy of `axe-core@4.11.1/axe.min.js`.
- Python audit used `python -m pip_audit --path .venv/Lib/site-packages --format json` with pip-audit 2.10.1 isolated in the ignored cache. The audit exited 1 on findings.
- In development settings with fresh SQLite and semantic inference enabled, ran `python -m ml.evaluation.resume_metrics ../experiments/datasets/synthetic-resumes-v1 --output ../docs/evidence/05-test/resume-results.json` and `python -m ml.evaluation.job_matching_metrics ../experiments/datasets/synthetic-job-matching-v1/fixtures.json --output ../docs/evidence/05-test/matching-results.json --track`.
