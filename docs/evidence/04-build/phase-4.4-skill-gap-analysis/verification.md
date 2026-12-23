# Phase 4.4 — Skill-Gap Analysis

23 December 2026 (UTC+05:30). [Owner prompt](project-prompt.txt).

## Implementation

- Four owner-scoped gap endpoints provide classified snapshot evidence, ordered priorities, read-only hypothetical improvements and common gaps across confirmed saved jobs.
- Existing canonical skill evidence and scoring weights are reused. Preview sets selected missing/unverified skills to 0.75, holds semantic and experience factors fixed and rejects outdated matches. Existing `partial` status is preserved with the `unverified` classification.
- The React skill-gap workspace includes job selection, category counts, requirement filters, evidence explanations, potential points, a selected-skill preview and aggregate job frequencies. No dependencies or database models added.

## Verification

- Backend `python -m pytest -q` — 59 passed, including three new focused tests. Baseline fixture gains 31.25 points (17.1875 to 48.4375); candidate evidence and saved match count are unchanged. Tests also cover stale matches, ownership, invalid/duplicate selections, unverified resume evidence and common-gap frequency.
- Ruff check and format, Django system check, migration consistency and OpenAPI schema generation/validation completed successfully under the local test settings.
- Frontend `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd test`, `npm.cmd run build` — all passed, 25 tests across six files, no lint warnings. The new component test covers selection, unverified labels and read-only preview response.
- Initial frontend lint emitted a missing hook dependency warning, corrected by stabilizing callbacks. PowerShell blocked the npm script shim during the rerun; Windows `.cmd` commands used successfully.

## Limitations and review

Only confirmed canonical job requirements are analyzed. Preview assumes confirmed reported evidence and a fixed semantic/experience contribution; actual future compatibility can differ. Assessment-demonstrated skills are pending. SQLite test environment; PostgreSQL, Docker and live browser verification for this phase remain pending. Human review and exact Codex model/reasoning settings await owner confirmation. Baseline commit `c42857d8d57d1aa7ed1da843783d8225a9af5eed`; the Phase 4.4 local commit contains this record.
