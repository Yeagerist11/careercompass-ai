# Phase 4.1 — Authentication and candidate profile verification

**Date:** 21–22 December 2026 (local time, UTC+05:30). Stage 3 was owner-approved. The clean `setup/stage-3` baseline was `d78b74c2d0cd24be5555dbabb15b17f4ff42d9fd`. Work took place on `feature/authentication-profiles`. Phase 4.2 awaits approval.

## Objective and Codex usage

Implement the approved authentication and profile module using the existing modular monolith, React design system, Django custom email user and SQLite development fallback. Exercise secure account and session lifecycle, owner-scoped profile CRUD, onboarding, real dashboard data and preservation of Stage 3 functionality.

- [Exact owner prompt](project-prompt.txt), SHA-256 `ecc70352a73d61cc0f2ea4808da2f52de1c4c6ac7e36437db15ba99c9e1c76ab`.
- Capabilities used include local source and Git inspection, architecture and security reasoning, reading official framework documentation, incremental Python and TypeScript implementation, migration application and schema validation, automated regression testing, local live-service integration, browser automation, real screenshots, documentation and local Git commits.
- Model and actual reasoning effort were unavailable from observable tool results. Owner confirmation is pending. Routine implementation and test fixes benefit from moderate reasoning, while session revocation, ownership and concurrency design benefit from higher reasoning. The recommendation does not establish the actual settings.
- [ADR 0005](../../../decisions/0005-auth-profile-phase.md) records contract refinements before implementation, including the password endpoint, display-name ownership, profile revision ETags, manual skill proficiency and later provenance relationships. No dependencies or system software were installed in this phase.

## Implementation and repository changes

| Area | Implemented | Principal paths |
| --- | --- | --- |
| Authentication | Registration, login, CSRF bootstrap, current account, token rotation and revocation, logout, password change, password-confirmed deletion, throttles | `backend/apps/accounts/`, `backend/config/settings/`, `backend/config/api.py` |
| Profile and catalog data | AuthSession, CandidateProfile, CandidateTargetRole, Education, WorkExperience, Project, Certification, JobRole, Skill, CandidateSkill. Six migrations add schema and seed 12 career roles and 44 canonical skills. | `backend/apps/{accounts,profiles,jobs,skills}/`, `backend/config/models.py`, `backend/config/catalogs.py` |
| REST API | 21 paths and 40 HTTP operations for auth, profile, education, experience, projects, certifications, skills and catalogs, counted from the generated validated schema | `backend/config/urls.py`, app serializers, URLs, services and views; [API contract and examples](../../../api-design.md) |
| Frontend | Memory-held access token, coordinated refresh, protected routing, login/registration, onboarding, editable profile, account settings, authenticated dashboard and responsive navigation | `frontend/src/services/auth.ts`, `frontend/src/features/auth/`, `frontend/src/features/profiles/`, `frontend/src/app/`, `frontend/src/features/Pages.tsx`, `frontend/src/styles/index.css` |
| Tests | API regression cases, component tests, browser journey and isolated browser test server | `backend/tests/test_phase41_api.py`, `backend/config/browser_test_server.py`, `frontend/tests/`, `frontend/e2e/`, `frontend/playwright.config.ts` |
| Project documentation | Lifecycle status, usage and demo, architecture, API, database, security, UI, roadmap, deployment and testing | `AGENTS.md`, `README.md`, `docs/`, this evidence directory |

Full implementation file manifests are in the two Git commits below. The existing user model and Stage 3 health routes are preserved. Confirmed resume and assessment provenance will become available with real source tables in later phases.

## Authentication and profile workflow

1. The browser fetches the masked CSRF token and registers or signs in with a normalized email and validated password. Django hashes the password and creates a revocable session. The access JWT remains in memory and the refresh JWT is issued as an HttpOnly cookie.
2. The protected app restores a session with one coordinated refresh. Rotation updates the stored hashed JTI and reuse revokes the session. The client retries expired-access requests at most once and checks that the recovered session belongs to the original account.
3. Onboarding saves personal and professional information, education, manual skills, experience/projects and career goals. Optional steps can be skipped. Saved milestones determine completion; review/confirmation is separate from completion. Manual skill claims have declared proficiency and self-reported provenance.
4. My Profile supports independent child CRUD and aggregate refresh. If-Match revision checks reject stale writes; private child lookups are filtered to the authenticated owner. Dashboard reads real saved profile and account data.
5. Logout revokes the session; password change revokes all sessions and prompts a fresh login. Password-confirmed account deletion removes owned profile and session database rows atomically. Other accounts are unaffected.

## Actual verification results

Commands below ran on the local Windows environment using the existing virtual environment, Python dependencies and Node installation. Final backend and frontend checks were run on 22 December 2026.

| Check | Command (from indicated directory) | Observed result |
| --- | --- | --- |
| Development migrations | Backend: `.\.venv\Scripts\python.exe manage.py migrate` | Six Phase 4.1 migrations applied successfully to existing development SQLite. Fresh isolated browser DB also migrated. |
| Django system check | Backend: `.\.venv\Scripts\python.exe manage.py check` | 0 issues. |
| Migration consistency | Backend: `.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run` | No changes detected. |
| Python lint | Backend: `.\.venv\Scripts\python.exe -m ruff check .` | All checks passed. |
| Python dependencies | Backend: `.\.venv\Scripts\python.exe -m pip check` | No broken requirements found. |
| Backend tests | Backend: `.\.venv\Scripts\python.exe -m pytest -q` | 24 passed in 2.18 s, 0 failed, 0 skipped. Includes original 8 smoke tests. |
| API schema | Backend: `.\.venv\Scripts\python.exe manage.py spectacular --validate --file "$env:TEMP/careercompass-phase41-schema.yaml"` | Exit 0, validated generated schema. 21 Phase 4.1 paths, 40 operations. |
| Frontend checks | Frontend: `npm.cmd run format:check`, `npm.cmd run typecheck`, `npm.cmd run lint` | All passed. |
| Frontend unit/component tests | Frontend: `npm.cmd test` | 3 files, 13 tests passed, 0 failed, 0 skipped (19.81 s). |
| Production frontend build | Frontend: `npm.cmd run build` | TypeScript and Vite build passed, 1,682 modules transformed, build 2.94 s. |
| Live browser verification | Frontend: `PLAYWRIGHT_CHANNEL=msedge`, `PLAYWRIGHT_EXTERNAL_SERVERS=true`, `npm.cmd run test:browser` (PowerShell environment syntax below) | 2 passed in 17.2 s, 0 failed, 0 skipped. Isolated migrated SQLite backend on 8001 and Vite on 5174. |
| Development preview | `curl.exe` loopback requests through port 5173 | `/`, `/api/v1/health/`, `/api/v1/health/ready/`, `/api/v1/auth/csrf/` all HTTP 200. |
| Documentation and prompt | Python pathlib/re/hashlib checks of `README.md`, `AGENTS.md`, and `docs/**/*.md` | 26 Markdown files, 101 relative links, balanced code fences and exact original prompt byte match. |
| Git check | `git diff --cached --check`, staged filename/stat review, `git grep --cached -Il -E` for common secret signatures | Backend and frontend staged checks passed; no matching common credential signatures or generated dependency/DB artifacts staged. |

**39 automated tests passed in total.** Backend coverage includes password/email validation, credentials, access and refresh expiry/type, replay rejection, CSRF/untrusted origin, logout and revocation, user/profile updates, stale or missing revision, ownership for all five child types and atomic deletion. Frontend covers required inputs, protected routes, auth success/error, refresh behavior, expired session and profile submission. The complete browser journey registered a synthetic account, signed in, entered legitimate synthetic profile data, reached 100% completion, verified persistence after reload, demonstrated protected routing/logout, changed password, signed in with the new password, deleted the account and observed subsequent login rejection. It checked refresh cookie HttpOnly, absence of stored tokens and mobile overflow. The second test exercised real health connections, navigation and theme behavior inherited from Stage 3.

### Browser reproduction in a managed Windows environment

The normal test configuration starts isolated servers automatically. The recorded run used externally controlled isolated servers after automatic teardown hung. Stop any Vite process for this project first. In three separate terminals run:

```powershell
# Terminal 1, backend directory
$env:DJANGO_SETTINGS_MODULE='config.settings.development'
$env:DATABASE_ENGINE='sqlite'
$env:SQLITE_DATABASE_PATH='phase41-e2e-' + [guid]::NewGuid().ToString('N') + '.sqlite3'
$env:ALLOWED_HOSTS='127.0.0.1,localhost'
$env:DJANGO_DEBUG='true'
$env:CSRF_TRUSTED_ORIGINS='http://127.0.0.1:5174'
$env:CORS_ALLOWED_ORIGINS='http://127.0.0.1:5174'
$env:DJANGO_SECRET_KEY=[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:JWT_SIGNING_KEY=[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
.\.venv\Scripts\python.exe -m config.browser_test_server
```

```powershell
# Terminal 2, frontend directory
$env:API_PROXY_TARGET='http://127.0.0.1:8001'
$env:VITE_API_BASE_URL='/api/v1/'
npm.cmd run dev -- --port 5174
```

```powershell
# Terminal 3, frontend directory
$env:PLAYWRIGHT_CHANNEL='msedge'
$env:PLAYWRIGHT_EXTERNAL_SERVERS='true'
npm.cmd run test:browser
```

Close the isolated test servers after the run. The successful recorded run stopped both servers and restarted the standard development frontend on 5173. The pre-existing development backend on 8000 remained running. The random DB files and test-run artifacts are ignored by Git.

## Errors, causes, and regression results

| Observed issue during implementation | Cause and correction | Verification |
| --- | --- | --- |
| TypeScript errors | Unused import, nested Promise type inference in Web Locks callback and invalid Testing Library option. Adjusted imports, async callback typing and query usage. | Final typecheck and build pass. |
| Conflicting Vite server and hanging browser runner teardown | Previous development instance occupied the project Vite lock; managed Windows runner did not exit cleanly. Stopped owned prior sessions and used isolated external-server mode. | Live browser run completed, both tests passed. |
| Registration success feedback vanished after navigation | Notice was scoped to an unmounted registration component. Moved it into the auth state so onboarding displays it. | Synthetic registration feedback confirmed by final browser test. |
| Browser assertions stopped early | Login correctly restored the previous protected onboarding route; a select query needed the accessible combobox role; a Testing Library matcher was used in Playwright. Corrected expected route, query and matcher. | Final browser tests completed all steps. |
| Initial PowerShell preview requests timed out while server started | Development server was warming up. Repeated with curl; all four routes returned 200. | Verified local proxy and auth bootstrap. |
| Git commit succeeded, following hash lookup failed | Escalated shell identity differed from repository owner; used project-specific command-local `safe.directory` for subsequent reads and writes. | Actual full commit hashes verified. |

## Security review and remaining verification

The [security review](../../../security.md) documents ownership, token handling, CSRF, password validation, input validation, caching, leakage, throttles and deletion. Reference material used includes [Django CSRF](https://docs.djangoproject.com/en/5.2/ref/csrf/), [Django password management](https://docs.djangoproject.com/en/5.2/topics/auth/passwords/), [Simple JWT](https://django-rest-framework-simplejwt.readthedocs.io/en/latest/rest_framework_simplejwt.html) and [DRF throttling](https://www.django-rest-framework.org/api-guide/throttling/).

Tests establish SQLite behavior. Real PostgreSQL row-lock/concurrent refresh and profile-write verification, Docker/remote CI, production HTTPS/proxy/cookie settings, database cache provisioning and production rate-limit testing, a dependency vulnerability audit, and a full accessibility audit remain unexecuted. Browsers without Web Locks can require reauthentication following simultaneous cross-tab refresh. The Django rate counters are approximate under bursts. Private-file deletion and restore suppression await actual upload/storage work. No ML evaluation or later career module has been implemented in this phase. Human review of UI, security and the evidence remains pending.

## Observed screenshots

Captured by the successful Playwright workflow using synthetic profile data on 22 December 2026, copied into this directory at approximately 08:42 local time. The account was deleted as the final browser scenario. Screenshots do not contain credentials or tokens.

- [Authenticated dashboard](authenticated-dashboard.png) — genuine saved role, five saved milestones, one recorded skill, backend health and planned modules.
- [Desktop profile](profile-desktop.png) — editable candidate profile and evidence sections.
- [Mobile profile](profile-mobile.png) — 375 px responsive layout showing completion and personal details.

## Local commits

| Commit | Scope |
| --- | --- |
| `45fb02cfcd24f4c2ca001acb334ba0233ba308b9` | Revocable sessions, candidate profile API, models, migrations, tests and ADR |
| `08dd21ab64846b11f0e4f1a5864d1202ee916d3f` | Protected frontend, onboarding, profile, dashboard and browser tests |

The final evidence and documentation commit follows the implementation commits on the same branch. Git permits inspection of its full hash in `git log`. No push, merge or publication was performed.
