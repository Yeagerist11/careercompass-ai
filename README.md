# CareerCompass AI

**Intelligent Career and Skill-Gap Analysis Platform**

*Understand your skills. Discover your gaps. Build your career.*

CareerCompass AI is a proposed career development platform for students, fresh graduates and job seekers. It turns a resume and job requirements into an editable candidate profile, explains role compatibility, identifies skill gaps and recommends practical ways to improve readiness. Its skill evidence and simulator are intended to help users evaluate progress over time.

This is a solo project for the OpenAI x GeeksforGeeks Build with Codex competition. The development plan records authentic Codex contributions across the software development lifecycle.

## Project status

Stage 1 (Understand) is owner-approved. Stage 2 (Plan) is complete for owner review, including detailed architecture, database and API contracts, scoring, evaluation, wireframes and security/environment plans. The workspace contains documentation and evidence only. Implementation and environment setup begin after Stage 2 approval.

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
| Web | React, Vite, TypeScript, Tailwind CSS, React Router, Recharts, Axios |
| API | Python, Django, Django REST Framework, JWT, OpenAPI documentation |
| Data | PostgreSQL and private resume storage |
| ML/NLP | Scikit-learn, Pandas, NumPy, spaCy, Sentence Transformers, cosine similarity, MLflow |
| AI | Provider-independent service with optional OpenAI integration, structured responses and supported deterministic fallbacks |
| Delivery | Git, GitHub, Docker, Docker Compose, GitHub Actions, Pytest and frontend tests |

The observed environment has Python 3.12.4, pip 24.0 (Stage 1), Node.js v26.14.0, npm 11.21.3 and Git 2.56.1.windows.1. Docker and `psql` were not on PATH. Node 26 is an Active LTS major and the proposed frontend runtime. Django 5.2 LTS and PostgreSQL 17 are proposed backend targets. Package resolution, patches and actual compatibility smoke checks are scheduled for Stage 3. See the [environment plan](docs/deployment.md).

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

Each stage has evidence and completion criteria. The environment plan describes proposed setup commands to verify during Stage 3. Git initialization, local dependency setup and startup instructions depend on that approval.

## Compatibility and privacy

Career compatibility compares demonstrated and reported capabilities with role requirements. Scores represent documented matching factors and are not hiring probabilities. Uploaded personal data must remain private, with user ownership checks, controlled deletion and optional AI processing subject to disclosed data handling.
