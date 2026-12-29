# CareerCompass AI | Codex Evidence Pack

29 December 2026. Local release preparation. The [usage log](../codex-usage-log.md) records prompts, capabilities, decisions and verification by stage. The [submission checklist](submission-checklist.md) separates completed work from owner decisions.

| Stage | Prompt and evidence | Git history |
| --- | --- | --- |
| 1 Understand | [Prompt](../01-understand/project-prompt.txt) ? [Requirements](../../requirements.md) | 83a2e62 |
| 2 Plan | [Prompt](../02-plan/project-prompt.txt) ? [Architecture](../../architecture.md) ? [Roadmap](../../roadmap.md) | 83a2e62 |
| 3 Set up | [Prompt](../03-setup/project-prompt.txt) ? [Verification](../03-setup/verification.md) | 34ddbdb, d78b74c |
| 4 Build | [Phase prompts, tests and screenshots](../04-build/) ? [Dashboard](../04-build/phase-4.8-dashboard/verification.md) | 45fb02c through 8db0fe1 |
| 5 Test | [Prompt](../05-test/project-prompt.txt) ? [Testing report](../05-test/testing-report.md) | ad2a320, 51fcdca |
| 6 Debug | [Prompt](../06-debug/project-prompt.txt) ? [Debugging report](../06-debug/debugging-report.md) | f3fe929, e21be1d |
| 7 Review and ship | [Review](../07-review-ship/review.md) ? [Release notes](../07-review-ship/release-notes.md) | 3ef339d, 3f47580 |
| 8 Automate | [Prompt](project-prompt.txt) ? [Monitoring](monitoring.md) ? [CI](../../../.github/workflows/ci.yml) ? [Evaluation](../../../.github/workflows/evaluation.yml) | See final usage entry and ZIP revision |

The first two stages share the baseline commit because Git was initialized in Stage 3. Stage 7's request is summarized in the usage log. Stage 8's exact request is included here. The actual model identifier and reasoning effort are unavailable in the session. Owner confirmation is pending.

## Local verification

| Check | Result |
| --- | --- |
| Python 3.12.4, Windows, SQLite | `python -m pytest -q -ra` passed 89 tests with MiniLM. Ruff and pip check passed. |
| Node 26, npm | 39 tests passed. ESLint, TypeScript, Prettier and Vite production build passed. Fixed formatting in the modified browser fixture before rerunning Prettier. |
| Edge | One worker, zero retries, four passed. Axe 4.11.1 found zero violations across nine states. Windows teardown hung. Stopped the two isolated servers after the journeys passed. |
| Dependencies | pip-audit 2.10.1 against the core development environment and npm audit returned zero findings. The optional evaluation environment retains the [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). |
| Automation | actionlint 1.7.12 and YAML parsing passed. GitHub-hosted execution pending. Docker and PostgreSQL tools unavailable locally. |

The browser runner pins baseline scoring to avoid model startup delays. It checks registration and extraction responses before UI assertions. The ten-second parser budget remains in place. The earlier [intermittent failures](../07-review-ship/review.md) warrant continued monitoring.

## Synthetic evaluation

From backend, `python -m ml.embeddings.provision` verified all 11 pinned files. `python -m ml.evaluation.run` migrated isolated SQLite, evaluated both datasets and checked the stored ranking metrics against four FINISHED MLflow runs. No fallback queries. Development and held-out resume F1 were 0.956522 and 1.000000. The 16 development and 72 held-out matching pairs reproduced the earlier results. Held-out NDCG@3 was 0.920895 baseline and 0.936072 hybrid. These fixtures measure synthetic ranking only. Local outputs stay in .cache/evaluation and the ignored MLflow store.

## Release automation

CI runs the PostgreSQL service, tests, audits, static checks and Chromium on code changes and weekly. Docker smoke checks on code changes build both production images, migrate, create the cache table, check private storage and probe Caddy with its disposable local CA. Successful main checks generate a ZIP and SHA-256 sidecar. Full CPU evaluation is manual on main. Artifacts expire after 14 days. No secrets, model weights, raw browser traces or local databases are included in the source release. The release script reads committed files and checks the ZIP revision and integrity.

The Git history retains personal author and committer email. Public disclosure requires owner confirmation. No new push, hosted CI run, deployment or competition submission was performed in this stage.
