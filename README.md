# CareerCompass AI

**Intelligent Career and Skill-Gap Analysis Platform**

*Understand your skills. Discover your gaps. Build your career.*

CareerCompass AI is a career development platform for students, fresh graduates and job seekers. It turns a resume and job requirements into an editable candidate profile, explains role compatibility, identifies skill gaps and recommends practical ways to improve readiness. Its skill evidence and simulator are intended to help users evaluate progress over time.

This is a solo project for the OpenAI x GeeksforGeeks Build with Codex competition. The development plan records authentic Codex contributions across the software development lifecycle.

## Project status

Stages 1–5 are owner-approved. Stage 6 debugging is complete. The personalized dashboard at `/app` connects resume analysis, job matching, skill gaps, assessments, learning plans and simulation. Django migrations install the assessment banks and roadmap tables. Local verification uses SQLite. PostgreSQL and Docker verification remain pending. See the [release notes](docs/evidence/07-review-ship/release-notes.md) and [debugging report](docs/evidence/06-debug/debugging-report.md) for test results and the remaining Pillow advisory.

## Architecture

React and TypeScript use a same-origin REST API. Django REST Framework checks session-backed JWTs and ownership before accessing profiles, jobs, assessment attempts and roadmaps. PostgreSQL stores application data. Resume bytes live on a separate private volume. Local extraction builds editable evidence. Matching, gap previews and the simulator use one scoring engine. Optional MiniLM inference runs locally on CPU. The default release uses deterministic scoring.

## Screenshots

![Dashboard with compatibility and learning progress](docs/evidence/05-test/dashboard-desktop.png)

[Mobile dashboard](docs/evidence/05-test/dashboard-375.png) ? [Resume analysis](docs/evidence/04-build/phase-4.2-resume-analyzer/resume-analysis.png) ? [Compatibility report](docs/evidence/04-build/phase-4.3-job-matching/compatibility-report.png)

## ML evaluation

The [held-out resume evaluation](docs/evidence/04-build/phase-4.2-resume-analyzer/evaluation-results.json) found 33 of 33 expected skills with no false positives across six synthetic documents. Development F1 was 0.957 on two documents.

The [held-out ranking evaluation](docs/evidence/04-build/phase-4.3-job-matching/evaluation-results.json) compared nine synthetic profiles against eight jobs. Baseline and hybrid precision at rank one were both 0.889. NDCG at rank three increased from 0.921 to 0.936 across eight eligible queries. CPU model cold load took 16.3 seconds on the evaluation machine. These small synthetic samples cannot establish real-world accuracy.

## Competition demo

In the backend directory, after migrations, run `python manage.py seed_demo` with development settings and debug enabled. Choose a password at the hidden prompt or supply `CAREERCOMPASS_DEMO_PASSWORD` via the environment. Sign in as `demo@example.invalid` using that password. The command processes a synthetic DOCX, grades a practice assessment, matches two jobs in baseline mode and records activity progress through existing services. Repeated runs preserve the account and its data. An unrelated account with that address blocks seeding. No password is bundled.

## Implemented features

- JWT-authenticated accounts and editable career profiles.
- PDF/DOCX resume upload, extraction, correction and deletion.
- Manually entered job descriptions, ranked matches and transparent compatibility breakdowns.
- Required/preferred skill gaps, a small curated assessment flow and a personalized learning plan with progress tracking.
- A career simulator using the same compatibility calculation as real matches.
- A responsive dashboard with current match comparisons, skill priorities and learning progress.

The application tracker, AI mock interviews, arbitrary code execution, extended analytics, automated reminders and advanced personalization are follow-on features.

## Technology stack

| Layer | Technology |
| --- | --- |
| Web | React, Vite, TypeScript, Tailwind CSS, React Router, Recharts, Axios, Lucide |
| API | Python, Django, Django REST Framework, JWT, OpenAPI documentation |
| Data | SQLite for local development, PostgreSQL configuration and private resume storage |
| ML/NLP | Scikit-learn, Pandas, NumPy, spaCy, Sentence Transformers, cosine similarity, MLflow |
| Delivery | Git, GitHub, Docker, Docker Compose, GitHub Actions, Pytest and frontend tests |

The verified Windows environment has Python 3.12.4, pip 26.2, Node.js v26.14.0, npm 11.21.3 and Git 2.56.1.windows.1. The local backend uses Django 5.2.20 and the frontend uses React 19.3.1 and Vite 8.4.5. Exact installed versions appear in the [backend lock](backend/requirements/dev.txt) and [frontend lock](frontend/package-lock.json). Use a current security patch of Python 3.12 for release. See the [environment plan](docs/deployment.md).

## Runnable source release

Extract the source archive into a new directory. Follow the Windows setup below with `requirements/runtime.txt` instead of `requirements/dev.txt` for a smaller installation. Use the demo command in a third terminal from `backend/` with the same virtual environment. The release needs Python, Node and access to the package registries or a populated package cache. The model is optional. For the separate HTTPS deployment configuration, see [production setup](docs/evidence/07-review-ship/release-notes.md).

Rebuild from a checked-out commit using `python scripts/release_archive.py`. Verify the ZIP with `Get-FileHash -Algorithm SHA256` against its sidecar in `.cache/release/`. The ZIP includes source, locks, synthetic fixtures and evidence. Install dependencies after extraction.

## Automation

[Development checks](.github/workflows/ci.yml) cover PostgreSQL, dependency audits, frontend tests and Chromium journeys. Pushes and pull requests also exercise the production containers. Successful main checks produce a source archive. The weekly run skips Docker and packaging. [Synthetic evaluation](.github/workflows/evaluation.yml) runs on manual dispatch from main. Locally, with the evaluation dependencies and verified model installed, run `python -m ml.evaluation.run` from backend. It migrates temporary SQLite, checks both synthetic datasets and verifies four local MLflow runs. See [monitoring](docs/evidence/08-automate/monitoring.md).

## Local Windows development

Prerequisites are Python 3.12, Node 26, npm and Git. SQLite supports the local development workflow and browser tests. PostgreSQL 17 and Docker with Compose are optional for local setup.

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

### Resume analyzer demonstration

1. Sign in and open **Resume Analyzer**. Select or drop a synthetic [DOCX](experiments/datasets/synthetic-resumes-v1/dev-data-science.docx) or [PDF](experiments/datasets/synthetic-resumes-v1/dev-full-stack.pdf). The default maximum is 5 MiB (`RESUME_MAX_BYTES` can lower it).
2. Select **Upload and analyze**. Inspect the document checks, extraction warnings and original supporting excerpts for canonical skills. Local extraction supports selectable PDF text and DOCX paragraphs/tables. Scanned documents need OCR, which is outside this phase.
3. Correct candidate information, select the records and skills to include, and save corrections. Select **Review selected import**, then **Confirm profile import**. My Profile shows imported records and resume-reported skills with provenance.
4. Use Resume history to open/reprocess a document or confirm deletion. Deletion removes the private file and its linked profile evidence while preserving independent data. If cleanup is pending, retry the resume deletion or use `python manage.py recover_resume_cleanup` as a local operator. Account deletion also cleans uploaded files; pending accounts remain disabled.

The [Phase 4.2 verification report](docs/evidence/04-build/phase-4.2-resume-analyzer/verification.md) records the parser budgets, known layout limitations, actual tests and measured synthetic fixture evaluation. There is no external AI data transfer in this phase.

### Explainable job matching demonstration

1. Record genuine skills, a professional summary and any relevant projects/work dates in **My Profile**. Select **Confirm reviewed profile**.
2. Open **Job Matching**, add a title/company and paste a job description. For a fictional example, use a job from the [synthetic matching fixtures](experiments/datasets/synthetic-job-matching-v1/fixtures.json).
3. Save and extract requirements. Review the required/preferred priorities, remove ambiguous or unrelated mentions, add canonical skills if needed and confirm the relevant experience context, responsibilities, education and certification fields.
4. Select **Calculate compatibility**. Auto mode uses the pinned local MiniLM model when available; the baseline remains fully functional without it. Inspect the score, weighted contributions, skill evidence, experience alignment and limitations. Editing the profile or job makes previous snapshots stale.
5. Add and confirm another job. Select up to ten confirmed jobs under **Rank saved jobs** and compare them using a common scoring mode. Filter results and open individual compatibility reports.

To provision the optional CPU model explicitly from `backend/` (network/model download authorization may be required):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements/matching.txt
.\.venv\Scripts\python.exe -m ml.embeddings.provision
```

The model cache is ignored by Git and verified against the pinned file digests. Runtime inference is local-only and loads lazily. Restart the API after provisioning. `SEMANTIC_ENABLED=false` selects the deterministic fallback even when the model is installed. Existing optional dependencies for later features remain separate.

For offline experiment tracking, use a separate evaluation environment with the core requirements and `python -m pip install -r requirements/evaluation.txt`. This adds MLflow and its vulnerable Pillow dependency. Keep that environment isolated from public services. Reproduce matching evaluation against the committed synthetic fixtures after applying migrations (from `backend/`):

```powershell
$env:DJANGO_SETTINGS_MODULE='config.settings.development'
.\.venv\Scripts\python.exe -m ml.evaluation.job_matching_metrics ..\experiments\datasets\synthetic-job-matching-v1\fixtures.json --output "$env:TEMP/careercompass-matching-recheck.json" --track
```

The [Phase 4.3 verification report](docs/evidence/04-build/phase-4.3-job-matching/verification.md) records actual local inference, comparison metrics and limitations, MLflow runs and tests. To view the local MLflow experiment, use `python -m mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5001` in the backend directory. Evaluation uses synthetic data only.

### PostgreSQL and Docker

For a fresh PostgreSQL environment, run `python scripts/init_env.py` without `--sqlite`, or edit the existing local `.env` to set `DATABASE_ENGINE=postgresql`, dedicated DB name/user/password and host/port. With an approved native PostgreSQL installation, provision the dedicated development role/database and separate test role/database described in [deployment.md](docs/deployment.md). Then apply migrations using the backend command above. SQLite data is independent and is not automatically transferred.

For development only, with Docker and Compose installed and running, from the root:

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

Pytest defaults to its independent in-memory SQLite test database. A PostgreSQL test run requires `TEST_DATABASE_ENGINE=postgresql` and separate `TEST_*` credentials. CI is configured with a disposable PostgreSQL service. For the full semantic regression suite, install the optional matching dependencies and provision MiniLM as described in the matching section. Without the model, the two live encoder cases skip and the baseline and fallback tests still run.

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

The browser suite uses deterministic baseline scoring, one worker and zero retries. The browser tests use separate synthetic accounts, a fresh ignored `phase43-e2e-*.sqlite3` database and isolated private upload directory on port 8001, with Vite on port 5174. Stop an already-running Vite server for the same project before launching the isolated suite, because Vite prevents competing dev-server instances. If automatic teardown hangs in a managed Windows environment, use the external-server commands in the [Phase 4.3 verification report](docs/evidence/04-build/phase-4.3-job-matching/verification.md). Actual PostgreSQL, Docker and remote CI runs remain pending.

From `backend/`, reproduce evaluation against the committed synthetic fixtures after applying migrations:

```powershell
$env:DJANGO_SETTINGS_MODULE='config.settings.development'
.\.venv\Scripts\python.exe -m ml.evaluation.resume_metrics ..\experiments\datasets\synthetic-resumes-v1
```

### Environment and optional ML foundation

The [.env.example](.env.example) lists the public development settings, private server keys, DB settings, separate test database settings, optional provider/model and MLflow configuration. Keep actual `.env` private. `DJANGO_SETTINGS_MODULE` selects development, production or test settings. `VITE_API_BASE_URL` is public, and `API_PROXY_TARGET` is the local proxy destination. PostgreSQL is the default unless SQLite is explicitly selected.

The [ML scoring config](backend/ml/scoring/weights.json) stores the approved 55/15/20/10 percent weights. [Matching runtime pins](backend/requirements/matching.txt) record the locally verified optional CPU Sentence Transformers dependencies. The pinned public safetensors model was downloaded and verified in the ignored model cache. [Other optional ML/AI dependencies](backend/requirements/ml.txt) remain future provisioning candidates. Evaluation uses only project-authored synthetic datasets; the local MLflow runs contain synthetic metrics and fixtures.

### Troubleshooting

- **API offline** — Start Django on `127.0.0.1:8000`, then use the dashboard refresh button. Check `API_PROXY_TARGET` if a different development port is selected.
- **Database unavailable** — Confirm the dedicated PostgreSQL service and credentials. For local development, explicitly set `DATABASE_ENGINE=sqlite` in `.env` and run migrations against the local SQLite file.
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

Each stage has evidence and completion criteria. See the [Phase 4.8 verification report](docs/evidence/04-build/phase-4.8-dashboard/verification.md). Further stages require owner approval.

## Known limitations

Scanned resumes require OCR outside this application. Layouts and ambiguous skills need human review. Short assessments measure question performance. Semantic inference depends on verified local weights and falls back to baseline when unavailable. Local SQLite is for development. Production PostgreSQL, Docker and public TLS still require runtime verification. The optional evaluation environment has an open Pillow advisory.

## Compatibility and privacy

Career compatibility compares demonstrated and reported capabilities with role requirements. Scores represent documented matching factors and are not hiring probabilities. Uploaded personal data must remain private, with user ownership checks, controlled deletion and optional AI processing subject to disclosed data handling.
