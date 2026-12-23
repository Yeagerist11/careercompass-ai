# System architecture — Stage 2 plan

**Status** — Phase 4.3 adds owned job description and requirements services, reusable candidate representation and compatibility scoring, local-only lazy MiniLM inference, persisted match snapshots and same-mode ranking. Existing account/profile/resume functionality is retained. Later complete gaps, assessments, roadmap and simulation remain planned. See [ADR 0007](decisions/0007-explainable-matching.md).

## System boundaries

One deployable Django backend contains ten domain apps and a shared Python ML/NLP package. React TypeScript consumes a versioned REST API. PostgreSQL is the system of record. Resume binaries live on a private filesystem volume, and offline MLflow records experiments using synthetic or de-identified evaluation fixtures. Development and production use a same-origin API proxy.

See the [system architecture diagram](diagrams/system-architecture.md), [ER diagram](diagrams/entity-relationships.md) and [application workflows](diagrams/application-workflows.md).

| Component | Responsibility and communication |
| --- | --- |
| React UI | React Router organizes routes. Axios sends JSON/multipart requests, coordinates in-memory access tokens, CSRF bootstrap and refresh. Recharts displays API values. Tailwind theme tokens unify layouts. |
| DRF views and serializers | Authenticate, validate input, select owner-scoped objects, call domain services and serialize DTOs. OpenAPI/Swagger derives from request/response serializers. |
| Accounts | Custom Django user and session records, Django password hashing, Simple JWT signatures, session revocation, CSRF and rate limits. |
| Profiles | Editable education, experience, projects, certifications and skill evidence. Changes increment profile revision. |
| Resumes | Validate and privately store PDF/DOCX, run bounded extraction, save analysis draft and apply confirmed changes. Parsing uses the ML package. |
| Jobs | Store manually entered descriptions and confirmed required/preferred skills, versioned on edits. |
| Matching | Assemble profile/job snapshots, call shared scorer, persist scores and gaps atomically, rank comparable results. Simulation calls the same calculation without writing results. |
| Skills | Versioned taxonomy, aliases and candidate evidence projection. Supplies normalized unique skills to matching and roadmaps. |
| Assessments | Curated question-bank reads, attempt creation, server-side answer marking and demonstrated evidence update in one transaction. |
| Roadmaps | Turn ordered gaps into templated tasks, maintain completion and replan using current revisions, preserving completed history. |
| Applications | Stretch tracker status, follow-up and interview dates, user-scoped CRUD. |
| Analytics | Read-only dashboard aggregation from profiles, valid scores, gaps, attempts, tasks and optional tracker. |
| ML/NLP package | Stateless preprocessing, skill extraction/normalization, embeddings, scoring, explanations and evaluation. Typed inputs/outputs independent of DRF and persistence. |
| AI adapter | Server-owned templates, minimal career-relevant inputs, validated JSON, optional OpenAI provider, deterministic fallback. External calls disabled by default. No tools or database writes. |
| PostgreSQL and volume | ORM transactions and migrations enforce relationships, provenance and uniqueness. File service maps random private keys to validated binaries. |
| Evaluation and MLflow | Offline CLI compares gold labels, logs configs, metrics, dataset digests and model revisions. No customer data. |
| CI/CD | GitHub Actions checks backend/frontend, migrations, evaluation smoke cases, builds and dependency/security review. Owner-approved deployment uses tested images, health checks and metadata-only logs. |

## Data flows and consistency

1. UI obtains CSRF bootstrap, signs in, receives access JWT and HttpOnly refresh cookie. Protected views verify access and session status, then filter by owner.
2. Upload creates a private file and Resume record. Extract action uses a bounded subprocess returning text/structured draft. User reviews before applying changes. Parse failure enables manual entry.
3. Job extraction uses taxonomy and context. User confirms requirements. Matching calculates outside a long database transaction from versioned snapshots of career-relevant input, then checks revisions within a short write transaction. Stale inputs yield a conflict.
4. The scorer yields component weights, scores, evidence, gaps and fallback metadata. Match and gap snapshots save together. Profile mutations, assessments and job edits invalidate older revisions. Simulator overlays hypothetical skills and uses one consistent scoring mode.
5. Roadmaps derive tasks from current gaps. Replanning preserves completed tasks and retires obsolete unfinished tasks. Dashboard marks outdated scores stale until recalculated.
6. The evaluation CLI imports the same pure functions and runs offline. MLflow is independent of web requests.

Views call public domain services/selectors instead of another app's views. Service layer owns transactions. ML and AI accept typed values without importing application models. Initial extraction uses a bounded subprocess per request with time and memory limits. The lifecycle is synchronous to the caller with persisted status and retry action. A durable background queue can be evaluated if measured workloads justify it.

## Final directory layout

```text
geek_for_geeks/
├── AGENTS.md
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml
├── .github/workflows/ci.yml
├── frontend/
│   ├── src/
│   │   ├── app/                 # Router, providers, layouts
│   │   ├── components/          # UI primitives, feedback, navigation, charts
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── landing/
│   │   │   ├── dashboard/
│   │   │   ├── profiles/
│   │   │   ├── resumes/
│   │   │   ├── jobs/
│   │   │   ├── gaps/
│   │   │   ├── assessments/
│   │   │   ├── roadmaps/
│   │   │   ├── simulator/
│   │   │   ├── applications/    # Stretch
│   │   │   └── settings/
│   │   ├── services/            # Axios, auth, typed API
│   │   └── styles/              # Theme tokens
│   ├── tests/
│   ├── e2e/
│   └── package.json
├── backend/
│   ├── manage.py
│   ├── config/                  # Settings, URLs, WSGI, logs
│   ├── apps/
│   │   ├── accounts/
│   │   ├── profiles/
│   │   ├── resumes/
│   │   ├── jobs/
│   │   ├── matching/
│   │   ├── skills/
│   │   ├── assessments/
│   │   ├── roadmaps/
│   │   ├── applications/        # Stretch
│   │   └── analytics/
│   ├── ml/
│   │   ├── preprocessing/       # Extraction and normalization
│   │   ├── skills/              # Taxonomy, spans, alias/classification
│   │   ├── embeddings/          # Encoder, chunking, cosine
│   │   ├── matching/            # Feature assembly, baseline/semantic
│   │   ├── scoring/             # Calculator and config
│   │   ├── evaluation/          # Metrics, fixture checks, runner
│   │   └── tracking/            # MLflow
│   ├── ai/                      # Provider interface, schemas, prompts
│   ├── tests/                   # Cross-app/API tests
│   └── requirements/            # Constraint files and resolved pins
├── experiments/
│   ├── datasets/                # Manifests and permitted synthetic fixtures
│   └── configs/                 # Versioned taxonomy and scoring/model config
└── docs/
    ├── diagrams/
    ├── decisions/
    ├── evidence/
    └── design documents
```

Within Django domain apps use models.py, serializers.py, views.py, urls.py, services.py, selectors.py and tests/ where responsibility exists. Migration files stay within each app. Setup creates code paths only once approved. Uploads, checkpoints, .venv, secrets, node_modules and private experiment artifacts remain outside version control.

## Technical trade-offs

| Choice | Trade-off |
| --- | --- |
| Modular monolith | Low deployment overhead. Expensive work needs bounded execution and explicit service boundaries. |
| PostgreSQL with relational data plus bounded JSONB snapshots | Relational integrity and flexible explanations, with schema validation required. |
| Private volume, no persisted embedding vectors | Simpler deletion, no vector service. Small batches compute embeddings in memory using a cached model. |
| Deterministic baseline plus semantic mode | Explainable scoring without a model, semantic ranking requires evaluation and comparable modes. |
| Same-origin API and refresh cookie | Minimizes cross-origin complexity, requires deliberate CSRF and refresh coordination. |
| Curated MCQ and template learning | Reviewable and deterministic, limited initial coverage. |

The [scoring design](scoring-design.md), [API contract](api-design.md), [security design](security.md) and [deployment plan](deployment.md) define proposed details. Dependency pins, performance and runtime behavior are verified in later stages.
