# Stage 3 — observed setup and verification

**Date:** 21 December 2026 (local time +05:30). Environment inspection at 19:51:04, final implementation check recorded at 20:25:16. The owner approved Stage 2 and requested setup only. [Exact prompt](project-prompt.txt), SHA-256 `98545a5e043ea7039ccb6aed4adf9e1b5e73538849d77548c10f6b7541397d10`.

## Environment and dependencies

| Item | Actual result |
| --- | --- |
| Python / pip | Python 3.12.4 / pip 24.0, project-local backend/.venv created. |
| Node / npm / Git | v26.14.0 / 11.21.3 / 2.56.1.windows.1. |
| WSL | Launcher available, wsl --status, --list --verbose and --version reported subsystem not installed. CIM hardware/OS queries were access-denied. |
| Docker / Compose | CLI not detected on PATH, standard Docker installation path absent and no matching service/process or uninstall registry entry observed. No OS installation/change requested. |
| PostgreSQL | CLI absent on PATH, standard installation path absent, no matching service/process/registry evidence. psycopg dedicated loopback connection probe raised OperationalError. PostgreSQL runtime/connectivity remains pending. |
| Database fallback | Explicit SQLite setting in ignored local environment; actual development and isolated in-memory test DB verified. Production settings require PostgreSQL. |
| Frontend | 26 direct dependencies pinned exactly in [package.json](../../../frontend/package.json); resolved [npm lock](../../../frontend/package-lock.json). npm ls --depth=0 returned installed packages and direct manifest pins matched lock. Includes React 19.3.1, Vite 8.4.5, React Router 7.18.8, TypeScript 5.9.3, Tailwind 4.3.5, Recharts 3.11.3, Axios 1.22.0, Lucide React 0.500.0, ESLint 10.17.0, Prettier 3.10.3, Vitest 4.1.12 and Playwright 1.66.1. |
| Backend | [33 exact installed pins](../../../backend/requirements/dev.txt), including Django 5.2.20, DRF 3.18.3, Simple JWT 5.5.1, psycopg 3.3.10 (binary wheel), drf-spectacular 0.30.0, pypdf 6.21.4, python-docx 1.2.0, pytest 9.2.0 and pytest-django 4.14.0. pip check reported no broken requirements. |
| Optional ML | [Seven direct pins](../../../backend/requirements/ml.txt) checked for compatible published Python 3.12 metadata and selected direct dependency constraints, no direct conflicts. Full transitive resolution/install, runtime import, models and evaluation are pending. No dataset or model download, no MLflow experiment executed. |

Compatibility research consulted the [Node release schedule](https://nodejs.org/en/about/previous-releases), [Vite guide](https://vite.dev/guide/), [Django 5.2 release notes](https://docs.djangoproject.com/en/5.2/releases/5.2/), [DRF metadata](https://pypi.org/project/djangorestframework/), [Simple JWT metadata](https://pypi.org/project/djangorestframework-simplejwt/), [Tailwind Vite guide](https://tailwindcss.com/docs/installation/using-vite) and [Docker Windows prerequisites](https://docs.docker.com/desktop/setup/install/windows-install/). Optional package metadata was checked via official PyPI JSON and published dependency constraints. Installed frontend package engines/peers inspected via node package.json.

## Actual verification matrix

| Check | Execution / result | Status |
| --- | --- | --- |
| Frontend startup | npm run dev -- --host 127.0.0.1, Vite v8.4.5 ready, GET /app 200 | Pass |
| Backend startup | manage.py runserver 127.0.0.1:8000 --noreload, actual health request returned HTTP 200 | Pass |
| Django configuration | manage.py check: no issues (0 silenced) | Pass |
| Initial migration | makemigrations accounts (0001_initial User), migrate: 19 business/framework migration operations shown as OK, makemigrations --check --dry-run: no changes detected | Pass on SQLite |
| Database | GET /api/v1/health/ready/ executed SELECT 1 and returned {status:ready,database:sqlite,temporary_fallback:true} | Pass on SQLite |
| API communication | Direct Django and Vite proxy requests returned {status:healthy,service:CareerCompass API} and real readiness JSON. Browser observed both network responses and matching rendered status. | Pass |
| Backend tests | pytest -q: 8 passed in 2.95s (final rerun). Custom UUID/email user, health/startup, readiness/failure, schema and scoring config tests | Pass (SQLite only) |
| Backend lint/lock | ruff check . ../scripts: all checks passed, pip check: no broken requirements | Pass |
| Frontend formatting/lint/type | Prettier --check, ESLint and tsc --noEmit exited 0 | Pass |
| Frontend tests | Vitest 2 files, 7 tests passed, including routing, theme, API client and error state | Pass |
| Real browser smoke | Playwright 1 test passed in 20.8s with existing Edge headless; live health/readiness, placeholder navigation, dark theme and mobile dialog | Pass |
| Frontend production build | Vite 8.4.5 built 1,676 modules; dist generated; final build completed in 4.13s | Pass |
| Ignore and staged file checks | git check-ignore confirmed .env, venv, node_modules, SQLite DB, dist, test output, model/MLflow and private files; reviewed staged path allowlist and common secret signature check | Pass |
| Docker/CI static | YAML parsed, database/backend/frontend service names, health checks, internal proxy, PostgreSQL selection, Dockerfiles and two CI jobs checked. Official action release commit SHAs selected for the final pinned workflow. | Pass static structure |
| Documentation and evidence | Final check at 20:29:21: 25 Markdown files, 89 valid relative links, balanced fences. All three copied prompts matched supplied attachments and initial Git blobs byte-for-byte. Ten Django app configs and scoring total verified. | Pass |
| PostgreSQL migration/test | Dedicated PostgreSQL connection unavailable | Not executed |
| Compose CLI validation / image build / stack execution | Docker/Compose missing | Not executed |
| ML runtime / model evaluation | Optional dependency resolution and model/evaluation work deferred; scoring percentages and invalid total tested | Config passed; runtime not executed |
| Remote GitHub Actions | Workflow authored, no remote or push | Not executed |

No skipped tests in the final executed local suites. PostgreSQL, Docker and remote CI checks above remain explicitly unexecuted. The browser screenshot below is from the actual successful live test. It uses only setup status and planned feature labels, with no personal data.

![Live setup dashboard captured by Playwright](live-dashboard.png)

## Problems encountered and recovery

- Restricted registry calls returned npm EACCES and pip could not resolve Django. Retried approved public metadata/package installs with scoped elevated execution, project-local virtual environment/cache/node_modules, and recorded versions. No OS or PATH changes.
- Git .git/config and index writes denied in managed session; elevated local write initially reported dubious ownership because sandbox initiated repository. Used command-local `git -c safe.directory=<workspace>` for this owner-approved repository. Configured supplied author locally, staged only approved files, reviewed and committed. No global Git config change. Existing Markdown hard-break whitespace noted on initial staging; preserve original docs. Exact prompt bytes retained via .gitattributes.
- Initial frontend install selected deprecated ESLint 9. Peer metadata for typescript-eslint and react-hooks supported ESLint 10, so resolved and pinned ESLint 10 and installed browser runner locally. No system browser installed.
- First frontend test run had 7 failures from Node 26's disabled global localStorage; added explicit synthetic browser storage in test setup and used window.localStorage in app. React hooks lint detected effect-triggered synchronous state updates; made initial health request asynchronous with cleanup. Final formatting, lint, typecheck, unit and browser tests passed.
- Docker/WSL/PostgreSQL unavailable for required runtime checks. Retained PostgreSQL Compose/CI configuration and explicitly selected SQLite smoke fallback. No system installation attempted.

## Local commits

| Commit | Purpose |
| --- | --- |
| `83a2e62f449042720ae9783925ceb6ba8c163471` | Original approved documentation and project configuration baseline on main (29 files). |
| `34ddbdbb6aa1022b59b5282f7242b17bf65107cd` | Tested frontend, backend, dependency locks, configuration and development infrastructure on setup/stage-3 (91 changed files). |

Verification and documentation updates follow on that branch. A commit cannot contain its own eventual hash; final log/report identifies the preceding code/baseline commits, and the final evidence commit is shown by local Git history. No remote or production deployment.

## Human verification required

Review scope and the live screenshot/dashboard. Confirm Stage 3 fallback and remaining infrastructure checks. The selected Codex model and reasoning effort are unavailable through the inspected session tools; owner can record them from the interface. Owner approval required before Stage 4 and before any system-level installation, push or deployment.
