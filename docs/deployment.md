# Environment, deployment and CI/CD plan

**Status** — Stage 2 plan only. Commands below are proposed Stage 3 execution steps after owner approval. No dependency installation, repository initialization, files outside documentation, container builds or deployments were performed in Stage 2.

## Workspace inventory and compatibility decision

Rechecked on 21 December 2026: Windows PowerShell workspace; Python 3.12.4, Node v26.14.0, npm 11.21.3, Git 2.56.1.windows.1. Docker and psql commands not found on PATH. Stage 1 found no selected project Python packages or manifests. Git repository is not initialized.

| Runtime | Recommendation and verification |
| --- | --- |
| Node.js | Keep Node 26 major. Official [release schedule](https://github.com/nodejs/Release) lists 26.x Active LTS (since 28 October 2026). [Vite 8 documentation](https://vite.dev/blog/announcing-vite8.html) lists a Node minimum of 20.19 or 22.12 in its supported ranges. 26.x meets the version floor and is a supported Node line. Package engines, Vite native binaries, React Router, Tailwind, testing tools and actual build remain to verify. Update to patched 26.x during approved setup if needed. Node 24 Maintenance LTS is fallback if a required dependency has a documented Node 26 blocker. Use same major/pinned patch in CI and container. |
| Python | Django 5.2 LTS supports Python 3.12 according to [Django release notes](https://docs.djangoproject.com/en/5.2/releases/5.2/). Installed 3.12.4 is an old patch. Use latest security-patched 3.12 container image for canonical backend after validating availability and wheels. Python 3.12 is security-fix only with source releases per [Python release information](https://www.python.org/downloads/release/python-31210/). Native Windows 3.12.4 can be used for inspection/synthetic development smoke, but release uses patched runtime. If native patched 3.12 cannot be provisioned, use WSL/container or evaluate a supported Windows binary Python line with all ML/API wheels and consistent CI before changing the pin. |
| Django/DB | Proposed Django 5.2 latest patch, DRF stable version supporting it, PostgreSQL 17 latest minor (supported series per [PostgreSQL support policy](https://www.postgresql.org/support/versioning/)). DRF [package metadata](https://pypi.org/project/djangorestframework/) lists Django 5.2. Simple JWT [package metadata](https://pypi.org/project/djangorestframework-simplejwt/) lists Django 5.2, while its getting-started support table is older. Verify installed combination, including revocable session flow, before locking. |
| Docker/Compose | preferred Windows setup uses Docker Desktop Linux containers with WSL 2, check system/virtualization/WSL and organizational permission before installation. [Docker Windows prerequisites](https://docs.docker.com/desktop/setup/install/windows-install/). If unavailable, use native PostgreSQL/Node and WSL or permitted Linux environment for bounded parsing and production-like backend tests. |
| Git | Existing Git executable suitable; initialize main during Stage 3, confirm owner name/email and local-only commit. Push/publish/deploy only after approval. |

## Required dependencies (proposed, no installation yet)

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

Select stable supported releases, inspect compatibility metadata and security advisories, resolve exact pins under same runtime family, run smoke checks, capture backend lock/constraints and frontend package-lock.json. Use npm ci for CI/rebuild. Existing npm 11.21.3 is available, align with selected Node version. Use actual package resolution results, not guessed pins. No extra task broker, vector database or orchestration framework. Evaluation extras separate from web image where possible. Optional OpenAI key absent by default.

## Stage 3 Windows setup sequence

1. Inspect Windows version/architecture, memory/disk/headroom, virtualization/WSL status without changing settings. Check PATH again. Commands to run from PowerShell in workspace after approval.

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

2. Provision Docker Desktop/Compose using official Windows instructions if system meets requirements and installation permitted. Check Linux engine, Compose plugin, WSL and ports. Native PostgreSQL alternative from [official Windows download](https://www.postgresql.org/download/windows/) with dedicated database/user, loopback listener and password securely set. PostgreSQL client is optional on host when container CLI is used. Commands once installed:

```powershell
docker version
docker compose version
docker info --format '{{.OSType}}'
docker run --rm hello-world
```

3. Initialize Git locally after approval. Confirm owner Git name/email without storing personal info in public evidence; choose main branch, configure local identity if supplied, create .gitignore before adding files, first documentation baseline and feature branches for setup/build. No remote push.

```powershell
git init -b main
git status --short --branch
```

4. Create approved application directories, manifests, custom user and config, secret-free .env.example, local ignored .env, Dockerfiles/Compose, database roles and migrations. Verify package metadata, use exact resolved versions. Planned development commands after files exist (working directory root, backend or frontend as indicated):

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

5. Bootstrap repeatable synthetic catalog and test data through planned management command, provision vetted model cache and offline evaluation storage separately after approval. Confirm readiness, Swagger, registration/profile smoke, unit/test commands and frontend build.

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

GitHub Actions on branch/PR after GitHub connection and approval: backend lint, migrations consistency, PostgreSQL service + pytest, frontend npm ci/typecheck/lint/test/build, synthetic evaluation smoke, Playwright core flow, dependency audit and image build. Use least privilege workflow permissions, trusted pinned action revisions, no production secrets on untrusted PRs. Save de-identified artifacts as needed. Separate optional full MLflow evaluation from routine CI. Production deployment is manual approval gated, promotes the same tested images; validate migrations and backup, deploy, run health checks/request smoke, inspect error/latency/fallback/upload cleanup metrics, record actual outcomes. Prefer backward-compatible migrations and image rollback for compatible schema; restore only reviewed backup with deletion suppression when schema/data rollback is required. Define RPO/RTO with owner and test restoration before calling production-ready.

Health endpoints disclose status only. Monitor request count/status/latency, parser failures, fallback rate, deletion backlog, DB availability and audit-safe authentication events. Alerts and operational logs must exclude user input. Record measured p95 warm match, ordinary CRUD and memory/cold-start cost. Stage 3 gate is local startup, DB migrations, API/frontend smoke and dependency checks with actual command outputs.
