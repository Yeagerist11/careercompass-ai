# Environment, deployment and CI/CD plan

**Status** — Stage 3 local setup and Phase 4.3 development migrations were verified on SQLite. Optional MiniLM CPU runtime and local MLflow evaluation are verified on Windows. PostgreSQL/Docker runtime and remote CI verification remain pending. See [README setup instructions](../README.md) and [Phase 4.3 verification](evidence/04-build/phase-4.3-job-matching/verification.md).

Phase 4.1 adds a database-backed session table and profile/catalog migrations. Run `python manage.py migrate` before restarting the backend. For production settings provision the shared database-backed throttling cache with `python manage.py createcachetable` as part of approved deployment setup. Browser authentication uses loopback HTTP cookies in development and Secure cookies with HTTPS in production. The isolated browser suite uses a separate SQLite file and ports 8001/5174; user development records are independent. Use the [README setup instructions](../README.md) for actual startup commands.

Phase 4.2 uses `PRIVATE_RESUME_ROOT` as the dedicated private file location and `RESUME_MAX_BYTES` (upper bound 5 MiB). Ensure the directory is writable only by the service account, never served by static routes, and backed up according to the approved deletion policy. Provision a reverse proxy request-body limit accommodating multipart overhead. Run `python manage.py recover_resume_cleanup` in the production maintenance schedule to recover expired leases and retry pending deletion; scheduling/verification awaits deployment. A separate low-privilege parser worker with restricted network/filesystem access and Linux container resource enforcement remains a release requirement. Current native parser uses a 10-second wall timeout and Windows Job Object memory/process limits; Linux worker uses `resource` limits, unverified in Docker.

Phase 4.3 requires migrating job/match models before startup. The optional [matching runtime](../backend/requirements/matching.txt) and `python -m ml.embeddings.provision` explicitly provision the pinned model in `MODEL_CACHE_ROOT`. Runtime loads local verified files only and uses CPU. Keep model weights, MLflow SQLite DB and artifact directories outside Git and public routes. Containers currently install core dependencies and will run baseline when optional model runtime/cache is absent. To enable hybrid in production, provision platform-appropriate pinned CPU dependencies and read-only model cache, isolate inference workers with memory/time limits, and evaluate worker count and cold-load latency. The actual Windows evaluation uses two Torch threads; no GPU required. The local MLflow UI is loopback-only, independently from the application API.

## Production HTTPS and HSTS

Use HTTPS for the entire production origin. Redirect HTTP at the edge and preserve the secure scheme at Django. If TLS terminates at a proxy, configure trusted scheme forwarding only after the proxy strips client-supplied forwarding headers. Verify redirects, secure cookies and the HSTS header on HTTPS responses before release. Development retains loopback HTTP.

Production sends a one-year HSTS policy. Enable `HSTS_INCLUDE_SUBDOMAINS=true` only after confirming HTTPS for every subdomain. Enable `HSTS_PRELOAD=true` separately after confirming domain eligibility and accepting the long-lived policy. Preload requires subdomain coverage. Both options default to false. Django W005 and W021 remain expected for options left disabled. Enabling the header does not submit a domain for preload. [Django settings](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-hsts-preload) · [Preload requirements](https://hstspreload.org/)

## Actual Stage 3 setup results

| Item | Observed status |
| --- | --- |
| Runtimes | Python 3.12.4, pip 24.0, Node 26.14.0, npm 11.21.3, Git 2.56.1.windows.1. VS Code, winget and WSL launcher on PATH. CIM system queries were access-denied. WSL reports the subsystem is not installed. |
| PostgreSQL | `psql` absent on PATH; no PostgreSQL process/service, uninstall registry entry or standard installation directory observed; psycopg dedicated localhost:5432 connection raised OperationalError. This cannot exclude every possible installation or remote server. |
| Docker | CLI and Compose not detected, no Docker Desktop standard installation directory/service/process found. WSL unavailable. No system installs/settings/PATH changes performed. |
| Native startup | Explicit SQLite in private ignored `.env`. Custom user migration and framework migrations applied before tests. Django and Vite both served their loopback endpoints. Real browser check received both API and DB health responses. |
| Compatibility | Exact backend pins in `backend/requirements/dev.txt` and frontend pins/lock in `frontend/package.json` and `package-lock.json`. `pip check`, Django checks, TypeScript, ESLint and build passed. Optional ML direct pins checked against PyPI Python metadata and selected direct constraints, complete resolution/runtime pending. |
| Tests | 8 backend SQLite tests, 7 frontend tests and 1 real Edge live-browser test passed. PostgreSQL test service and Compose runtime execution pending. |
| Git | Initialized main, owner-supplied author set locally and initial documentation/configuration commit made. Setup branch `setup/stage-3`. No remote/push/deployment. |

No actual career workflow or production services are deployed. Native `.env` uses local generated keys and SQLite. The production settings require PostgreSQL and strong distinct environment keys. The frontend development proxy sends `/api` to 127.0.0.1:8000 by default; Compose redirects it to backend:8000. The two Compose Dockerfiles and YAML/CI structure were statically checked without the Docker CLI or remote GitHub runner.

## Native PostgreSQL test isolation (when provisioned)

With explicit authorization to install/configure PostgreSQL and access to an administrative `psql` session, create the dedicated `careercompass` role/database and separate `careercompass_test` role/database. A typical administration session is:

```sql
CREATE ROLE careercompass LOGIN;
CREATE DATABASE careercompass OWNER careercompass;
CREATE ROLE careercompass_test LOGIN CREATEDB;
CREATE DATABASE careercompass_test OWNER careercompass_test;
```

Use the psql `\password careercompass` and `\password careercompass_test` interactive commands to set different passwords privately. Set matching values in the ignored `.env`, including `DATABASE_ENGINE=postgresql`, `TEST_DATABASE_ENGINE=postgresql`, `TEST_POSTGRES_DB=careercompass_test`, `TEST_POSTGRES_USER=careercompass_test` and separate host/port/passwords. Run development migrations and `pytest` in a new process. The test settings use `test_careercompass_test` as the temporary pytest-created DB and reject a name not ending in `_test` or equal to the development database. CI has its own disposable dedicated test service. Do not point tests at production.

## Workspace inventory and compatibility decision

Stage 2 inspection on 21 December 2026 found Python 3.12.4, Node v26.14.0, npm 11.21.3 and Git 2.56.1.windows.1, without Docker/psql on PATH or project dependency manifests. Stage 3 rechecked those runtimes, created the repository and installed the base dependency sets as recorded above.

| Runtime | Recommendation and verification |
| --- | --- |
| Node.js | Keep Node 26 major. Official [release schedule](https://github.com/nodejs/Release) lists 26.x Active LTS (since 28 October 2026). [Vite 8 documentation](https://vite.dev/blog/announcing-vite8.html) lists a Node minimum of 20.19 or 22.12 in its supported ranges. 26.x meets the version floor and is a supported Node line. Package engines, Vite native binaries, React Router, Tailwind, testing tools and actual build remain to verify. Update to patched 26.x during approved setup if needed. Node 24 Maintenance LTS is fallback if a required dependency has a documented Node 26 blocker. Use same major/pinned patch in CI and container. |
| Python | Django 5.2 LTS supports Python 3.12 according to [Django release notes](https://docs.djangoproject.com/en/5.2/releases/5.2/). Installed 3.12.4 is an old patch. Use latest security-patched 3.12 container image for canonical backend after validating availability and wheels. Python 3.12 is security-fix only with source releases per [Python release information](https://www.python.org/downloads/release/python-31210/). Native Windows 3.12.4 can be used for inspection/synthetic development smoke, but release uses patched runtime. If native patched 3.12 cannot be provisioned, use WSL/container or evaluate a supported Windows binary Python line with all ML/API wheels and consistent CI before changing the pin. |
| Django/DB | Proposed Django 5.2 latest patch, DRF stable version supporting it, PostgreSQL 17 latest minor (supported series per [PostgreSQL support policy](https://www.postgresql.org/support/versioning/)). DRF [package metadata](https://pypi.org/project/djangorestframework/) lists Django 5.2. Simple JWT [package metadata](https://pypi.org/project/djangorestframework-simplejwt/) lists Django 5.2, while its getting-started support table is older. Verify installed combination, including revocable session flow, before locking. |
| Docker/Compose | preferred Windows setup uses Docker Desktop Linux containers with WSL 2, check system/virtualization/WSL and organizational permission before installation. [Docker Windows prerequisites](https://docs.docker.com/desktop/setup/install/windows-install/). If unavailable, use native PostgreSQL/Node and WSL or permitted Linux environment for bounded parsing and production-like backend tests. |
| Git | Existing Git executable initialized main during Stage 3, owner-supplied identity configured locally and setup branch created. Push/publish/deploy only after approval. |

## Required dependencies and approved dependency families

| Group | Packages / purpose |
| --- | --- |
| Backend runtime | Django 5.2 LTS, djangorestframework, djangorestframework-simplejwt (JWT signing), psycopg[binary] (PostgreSQL driver), drf-spectacular (OpenAPI/Swagger), pypdf, python-docx (bounded extraction) |
| ML runtime | spaCy, sentence-transformers (CPU-compatible torch/transformers dependencies), scikit-learn, NumPy; pretrained MiniLM with exact confirmed revision. |
| ML evaluation extras | Pandas, MLflow (offline tracking), optional Parquet reader only if licensed dataset imported. |
| AI optional | openai (server-side adapter only). JSON schema validation via DRF serializers or explicit typed schema, no LLM framework. |
| Backend test / quality | pytest, pytest-django, ruff or existing project lint tooling, pip-audit for dependency audit. |
| Frontend runtime | react, react-dom, typescript, vite, @vitejs/plugin-react, tailwindcss (v4 proposed), @tailwindcss/vite, react-router (v7 library mode), recharts, axios, React type packages. [Tailwind Vite setup](https://tailwindcss.com/docs/installation/using-vite), [React Router library setup](https://reactrouter.com/start/data/installation). |
| Frontend test / quality | vitest, jsdom, @testing-library/react, @testing-library/user-event, @testing-library/jest-dom, @playwright/test, ESLint and TypeScript lint config as needed. |
| Production | gunicorn Linux runtime, reverse proxy/static server (Nginx container), PostgreSQL 17 volume, private resumes volume. |

Stage 3 resolved and installed the base web packages. Use `npm ci` and `pip install -r requirements/dev.txt` for repeatability. Backend locks include Windows-tested versions, with Linux container installation still pending. Optional ML direct pins are separate. Full ML transitive resolution, download and import checks belong to the feature/evaluation environment. Optional OpenAI key remains absent by default.

## Stage 3 Windows setup sequence and later provisioning reference

1. Inspect Windows version/architecture, memory/disk/headroom, virtualization/WSL status without changing settings. The runtime probes and WSL check were run in Stage 3. Windows CIM queries were access-denied. Recheck before infrastructure installation.

```powershell
python --version
py -0p
node --version
npm.cmd --version
git --version
wsl --status
wsl --version
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
Get-Command docker,psql -ErrorAction SilentlyContinue
```

2. Provision Docker Desktop/Compose using official Windows instructions if system meets requirements and installation permitted. This remains pending. Check Linux engine, Compose plugin, WSL and ports. Native PostgreSQL alternative from [official Windows download](https://www.postgresql.org/download/windows/) uses dedicated database/user, loopback listener and password securely set. PostgreSQL client is optional on host when container CLI is used. Commands once installed:

```powershell
docker version
docker compose version
docker info --format '{{.OSType}}'
docker run --rm hello-world
```

3. Git initialization and baseline commit were completed, using the supplied identity in repository-local config only. The working branch is `setup/stage-3`. No remote push. Do not repeat initialization in the existing repository.

```powershell
git init -b main
git status --short --branch
```

4. Approved directories, manifests, custom user, settings, secret-free .env.example, ignored local .env, Dockerfiles/Compose and initial migration now exist. The native SQLite commands were verified. These container commands remain planned (from root after Docker provisioning):

```powershell
# Root: compose config and start database / API / frontend (after files created)
docker compose config --quiet
docker compose up -d db
docker compose exec db pg_isready -U careercompass -d careercompass
docker compose build backend frontend
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py check
docker compose up -d backend frontend
docker compose ps
```

For native Windows frontend use npm.cmd to avoid PowerShell script execution policy changes. Native backend development only with an approved compatible patched runtime or synthetic smoke path (Linux container release checks still required).

```powershell
# In backend after requirements files are created and resolved
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
# In frontend after package.json and lockfile are created
npm.cmd ci
npm.cmd run dev
```

5. Confirm readiness, Swagger/schema, unit/test commands and frontend build. The Stage 3 health/schema and browser smoke checks passed. Bootstrap synthetic catalog, authentication/profile behavior and vetted model cache separately during approved feature/evaluation stages.

```powershell
# Root, compose development environment with tests enabled
docker compose run --rm backend python -m pytest
# In frontend
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run test -- --run
npm.cmd run build
npm.cmd exec playwright -- install chromium
```

Commands reflect intended Stage 3 file/service/script names, to be adjusted based on actual scaffolding. Do not assume they work until files exist and results are observed. Document local startup once verified.

## Compose and release topology

| Service | Dev | Release |
| --- | --- | --- |
| db | postgres:17 patched tag, named volume, pg_isready, loopback published only if native client needs it | Private network, encrypted/backed-up volume, no public port |
| backend | Patched Python 3.12 base, gunicorn in release, Django development server locally, 8000 internal/loopback | Non-root image, managed migrations before rollout, readiness using DB connection (baseline available without model) |
| frontend | Node 26 Vite dev on 5173, proxy /api to backend | Multi-stage build → Nginx static and reverse proxy /api. SPA history fallback excluding API routes, TLS through chosen HTTPS termination |
| mlflow | Optional Compose profile / local CLI tracking store, loopback only | Offline private experiment tracking independent of serving, no user data |
| Volumes | postgres_data, private_resumes, non-personal model_cache, optional mlflow results | Persistent backup and restore procedures, strict permissions, private upload paths |

Configure .env.example with names DJANGO_SECRET_KEY, JWT_SIGNING_KEY, DJANGO_DEBUG, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, DATABASE_HOST, DATABASE_PORT, PRIVATE_RESUME_ROOT, MODEL_ID, MODEL_REVISION, MODEL_CACHE_ROOT, AI_PROVIDER, AI_ENABLED, OPENAI_API_KEY, OPENAI_MODEL, MLFLOW_TRACKING_URI, API_BASE_URL (frontend public path /api/v1 only). Never put server secrets in VITE_ variables. Local .env ignored, container/env secrets injected outside image. Enforce resource limits and document storage/deletion. Initial deployments can use one modest Linux host with sufficient RAM/storage after measuring resource usage. Host/account/cost/TLS and backup selection pending owner approval.

## CI/CD and monitoring

GitHub Actions on branch/PR after GitHub connection and approval: backend lint, migrations consistency, PostgreSQL service + pytest, frontend npm ci/typecheck/lint/test/build. The Stage 3 workflow uses read-only contents permission and pinned release commit SHAs from official [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1), [setup-python v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0) and [setup-node v7.2.0](https://github.com/actions/setup-node/releases/tag/v7.2.0). The PostgreSQL runner is a disposable isolated service. Workflow structure was statically validated and remote execution is pending. Later add synthetic evaluation smoke, Playwright core flow, dependency audit and image build. Keep production secrets away from untrusted PRs and save de-identified artifacts as needed. Separate optional full MLflow evaluation from routine CI. Production deployment is manual approval gated, promotes the same tested images; validate migrations and backup, deploy, run health checks/request smoke, inspect error/latency/fallback/upload cleanup metrics, record actual outcomes. Prefer backward-compatible migrations and image rollback for compatible schema; restore only reviewed backup with deletion suppression when schema/data rollback is required. Define RPO/RTO with owner and test restoration before calling production-ready.

Health endpoints disclose status only. Monitor request count/status/latency, parser failures, fallback rate, deletion backlog, DB availability and audit-safe authentication events. Alerts and operational logs must exclude user input. Record measured p95 warm match, ordinary CRUD and memory/cold-start cost. Stage 3 gate is local startup, DB migrations, API/frontend smoke and dependency checks with actual command outputs.
