# CareerCompass AI

**Intelligent Career and Skill-Gap Analysis Platform**

*Understand your skills. Discover your gaps. Build your career.*

CareerCompass AI is a proposed career development platform for students, fresh graduates and job seekers. It turns a resume and job requirements into an editable candidate profile, explains role compatibility, identifies skill gaps and recommends practical ways to improve readiness. Its skill evidence and simulator are intended to help users evaluate progress over time.

This is a solo project for the OpenAI x GeeksforGeeks Build with Codex competition. The development plan records authentic Codex contributions across the software development lifecycle.

## Project status

Stages 1–3 are owner-approved. Stage 4 Phase 4.1 implements authentication, candidate profile management, read-only role/skill catalogs, guided onboarding and genuine profile dashboard information. Other career modules remain labeled as planned. PostgreSQL and Docker runtime checks remain pending because the corresponding services/tools were unavailable on this workstation. The explicitly selected local SQLite fallback is used for development and verification. Phase 4.2 begins after owner approval.

## Proposed MVP

- JWT-authenticated accounts and editable career profiles.
- PDF/DOCX resume upload, extraction, correction and deletion.
- Manually entered job descriptions, ranked matches and transparent compatibility breakdowns.
- Required/preferred skill gaps, a small curated assessment flow and a personalized learning plan with progress tracking.
- A career simulator using the same compatibility calculation as real matches.
- A responsive dashboard and a lightweight application tracker. The tracker is a stretch deliverable if the core workflow is stable early enough.

Full AI mock interviews, arbitrary code execution, rich application analytics, automated reminders and advanced personalization are follow-on features.

## Proposed stack

| Layer | Proposed technology |
| --- | --- |
| Web | React, Vite, TypeScript, Tailwind CSS, React Router, Recharts, Axios, Lucide |
| API | Python, Django, Django REST Framework, JWT, OpenAPI documentation |
| Data | PostgreSQL and private resume storage |
| ML/NLP | Scikit-learn, Pandas, NumPy, spaCy, Sentence Transformers, cosine similarity, MLflow |
| AI | Provider-independent service with optional OpenAI integration, structured responses and supported deterministic fallbacks |
| Delivery | Git, GitHub, Docker, Docker Compose, GitHub Actions, Pytest and frontend tests |

The verified Windows environment has Python 3.12.4, pip 24.0, Node.js v26.14.0, npm 11.21.3 and Git 2.56.1.windows.1. The local backend uses Django 5.2.20 and the frontend uses React 19.3.1 and Vite 8.4.5. Exact installed versions appear in the [backend lock](backend/requirements/dev.txt) and [frontend lock](frontend/package-lock.json). Python 3.12.4 is an old security patch; use the selected patched container/runtime for release. See the [environment plan](docs/deployment.md).

## Local Windows development

Prerequisites are Python 3.12, Node 26, npm and Git. PostgreSQL 17 and Docker with Compose are the preferred infrastructure; on a workstation without them the local SQLite option supports infrastructure smoke tests only.

From the repository root, create the ignored environment if absent. The script generates local secret keys without printing them and preserves any existing `.env`.

```powershell
# Temporary local SQLite (explicit opt-in)
python scripts/init_env.py --sqlite
python -m venv backend/.venv
```

In the first terminal:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements/dev.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
```

In a separate terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). Register a synthetic account or sign in to an existing development account. New users can save personal information, then add optional education, skills, experience/projects and career goals in onboarding. Review and confirm recorded evidence if applicable. My Profile supports editing/deleting individual records, and Settings supports password changes and password-confirmed account deletion. The protected Dashboard shows actual saved target role, profile milestones and skill count. The same-origin Vite proxy continues to fetch genuine [API health](http://127.0.0.1:8000/api/v1/health/) and [database readiness](http://127.0.0.1:8000/api/v1/health/ready/) indicators. [Swagger UI](http://127.0.0.1:8000/api/v1/docs/) documents implemented operations. Readiness explicitly reports SQLite as a temporary fallback.

### PostgreSQL and Docker

For a fresh PostgreSQL environment, run `python scripts/init_env.py` without `--sqlite`, or edit the existing local `.env` to set `DATABASE_ENGINE=postgresql`, dedicated DB name/user/password and host/port. With an approved native PostgreSQL installation, provision the dedicated development role/database and separate test role/database described in [deployment.md](docs/deployment.md). Then apply migrations using the backend command above. SQLite data is independent and is not automatically transferred.

With Docker and Compose installed and running, from the root:

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs backend
docker compose down
```

Compose uses PostgreSQL regardless of the host's selected SQLite fallback. Its database, private storage volume, internal service DNS and health probes are configured. Builds and runtime health remain unverified locally. `down` preserves named volumes.

### Tests and build

Backend commands (from `backend/`):

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest
```

Pytest defaults to its independent in-memory SQLite test database. A PostgreSQL test run requires `TEST_DATABASE_ENGINE=postgresql` and separate `TEST_*` credentials. CI is configured with a disposable PostgreSQL service.

Frontend commands (from `frontend/`):

```powershell
npm.cmd run format:check
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
# With Edge available (browser runner starts isolated servers on 8001/5174):
$env:PLAYWRIGHT_CHANNEL='msedge'
npm.cmd run test:browser
```

The browser tests now use separate synthetic accounts and a fresh ignored `phase41-e2e-*.sqlite3` database on port 8001, with a Vite test server on port 5174. Stop an already-running Vite server for the same project before launching the isolated suite, because Vite prevents competing dev-server instances. If automatic server teardown hangs in a managed Windows environment, use the isolated external-server commands in the [Phase 4.1 verification report](docs/evidence/04-build/phase-4.1-authentication/verification.md). The [Stage 3 setup verification](docs/evidence/03-setup/verification.md) remains historical evidence. Actual PostgreSQL, Docker and remote CI runs remain pending.

### Environment and optional ML foundation

The [.env.example](.env.example) lists the public development settings, private server keys, DB settings, separate test database settings, optional provider/model and MLflow configuration. Keep actual `.env` private. `DJANGO_SETTINGS_MODULE` selects development, production or test settings. `VITE_API_BASE_URL` is public, and `API_PROXY_TARGET` is the local proxy destination. PostgreSQL is the default unless SQLite is explicitly selected.

The [ML scoring config](backend/ml/scoring/weights.json) stores the approved 55/15/20/10 percent weights. Heavy ML/NLP and optional AI dependencies have metadata-verified direct pins in [requirements/ml.txt](backend/requirements/ml.txt). They are optional and their complete dependency resolution, runtime import and model provisioning remain pending. The [experiment foundation](experiments/README.md) includes local MLflow tracking configuration. No model weights or datasets were downloaded.

### Troubleshooting

- **API offline** — Start Django on `127.0.0.1:8000`, then use the dashboard refresh button. Check `API_PROXY_TARGET` if a different development port is selected.
- **Database unavailable** — Confirm the dedicated PostgreSQL service/credentials. For setup smoke tests only, explicitly set `DATABASE_ENGINE=sqlite` in `.env` and run migrations against the local SQLite file.
- **PowerShell npm script restrictions** — Use `npm.cmd` as shown; no change to the execution policy is needed.
- **Docker unavailable** — Use the native development commands above. Provision Docker/Desktop WSL or native PostgreSQL only after owner authorization.
- **Package resolution** — Use the provided lockfiles and matching Python/Node runtime families. If the registry is restricted, request approved network access for dependency installation.

## Documentation

- [Requirements](docs/requirements.md) — users, scope, functional requirements and acceptance criteria.
- [Architecture](docs/architecture.md) — detailed modular monolith, components and data flow.
- [Roadmap](docs/roadmap.md) — one-month milestone plan, risks and lifecycle gates.
- [Database design](docs/database-design.md), [API design](docs/api-design.md) and [ML design](docs/ml-design.md) — detailed proposed contracts and model pipeline.
- [Scoring design](docs/scoring-design.md) and [dataset strategy](docs/dataset-strategy.md) — formula, hypothetical examples and evaluation plan.
- [UI design](docs/ui-design.md), [wireframes](docs/diagrams/wireframes.md), [system diagram](docs/diagrams/system-architecture.md), [ER diagram](docs/diagrams/entity-relationships.md) and [workflows](docs/diagrams/application-workflows.md).
- [Testing strategy](docs/testing-strategy.md), [security](docs/security.md) and [deployment](docs/deployment.md) — planned tests, controls and Windows-compatible provisioning instructions.
- [Architecture decisions](docs/decisions/0001-approved-mvp-and-monolith.md) — approved scope and proposed Stage 2 choices.
- [Codex evidence log](docs/evidence/codex-usage-log.md) — actual development evidence.
- [Standing development rules](AGENTS.md).

## Development lifecycle

Understand → Plan → Set Up → Build → Test → Debug → Review and Ship → Automate.

Each stage has evidence and completion criteria. Stage 3 established the tested local foundation on `setup/stage-3`. Phase 4.1 uses the local `feature/authentication-profiles` branch. The owner must approve Phase 4.2 before resume-analysis implementation begins.

## Compatibility and privacy

Career compatibility compares demonstrated and reported capabilities with role requirements. Scores represent documented matching factors and are not hiring probabilities. Uploaded personal data must remain private, with user ownership checks, controlled deletion and optional AI processing subject to disclosed data handling.
