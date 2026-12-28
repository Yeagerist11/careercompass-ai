# Stage 7 release review

28 December 2026. Reviewed local main at 3ef339d and prepared the [release candidate](release-notes.md). Review covered the API, frontend, dependencies, deployment and evidence. No live deployment or remote changes.

## Security and architecture

- Session-backed JWT authentication checks revocation, expiry and account status. Refresh cookies use CSRF checks. Private uploads use ownership checks, randomized keys and an isolated parser with a ten-second limit. Matching, gaps and simulation reuse scoring. Synthetic evaluation stays separate from the runtime.
- Production rejects demo seeding. The regression test rejected a test JWT signed with an independent test key. Browser credentials belong to isolated SQLite accounts. Use a fresh production database and independent keys. Public registration can accept a chosen password for a new account. The tests establish no preconfigured production access.
- Reviewed the 26-commit history with git rev-list and cat-file, including 519 distinct blobs. Pattern checks found no live credentials or private resume paths. Reviewed synthetic PDF/DOCX fixtures and screenshot samples. Test-only assignments and fictitious contact details remain. No exhaustive OCR or proof of absence. Personal author and committer email remains public if history is published. Obtain consent first.
- The [ImageMath advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) covers integer division and modulo failures through Pillow 13.0.0. No patched version listed. No call found in application code or resume parsing. Installed package metadata showed MLflow ? Matplotlib ? Pillow. Separated evaluation dependencies from matching and production. Clean runtime imports confirmed PIL, Matplotlib, MLflow, Torch and pytest absent. Optional inference transitive dependencies require their own audit. Keep evaluation offline with trusted inputs.
- Production uses a separate Compose definition, Caddy TLS and same-origin routing, Gunicorn, PostgreSQL and private storage. Added opt-in proxy trust and a separate runtime lock. Development HTTP remains available. The [runbook](release-notes.md) covers elevated bootstrap privileges, storage and network isolation.

## Verification

| Check | Result |
| --- | --- |
| pytest -q -ra | 89 passed with MiniLM, including seven production/security tests |
| npm test and npm run build | 39 passed, TypeScript and Vite passed |
| Ruff, ESLint, Prettier | Passed. Set Prettier endOfLine to auto after 53 Windows CRLF warnings |
| Fresh Python runtime | pip check, SQLite migration, seed_demo, makemigrations --check and spectacular --validate --fail-on-warn passed |
| pip-audit --path | Zero findings in clean runtime. Optional environment had one Pillow advisory, CVE-2026-137940 |
| npm audit --audit-level=low | Zero findings after retry with registry access |
| Django check --deploy | W005 and W021 for optional subdomain HSTS and preload. Domain decision pending |
| Compose | YAML parsed. Docker and PostgreSQL tools absent. No container, database service or TLS verification |

Edge with one worker initially passed one of four journeys during concurrent checks. Registration and matching showed API errors. Resume analysis timed out. The isolated rerun with PLAYWRIGHT_EXTERNAL_SERVERS=true passed three of four. The resume-only retry passed in 38.7 seconds. All journeys passed across runs. No clean four-test run in this stage. Recheck server performance and parser latency before deployment. The first runner hung on teardown and its isolated servers were stopped after the retries.

The source archive is generated with git archive from the local commit. The included locks require package access. The archive excludes local environment files, databases, model weights and test traces. See the README for startup instructions.
