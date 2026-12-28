# Phase 4.6 — Personalized Learning Roadmap

28 December 2026 (UTC+05:30). [Owner request](project-prompt.txt). Implementation `d032b904e0cfcb45fd69acba22ef3556196df8f6`.

- The two approved models store one active plan per job and its tasks. Five authenticated endpoints support generation, retrieval, progress and status changes. The React page uses existing matching and profile services, with a baseline match when no current match exists.
- The local catalog has 16 skill-specific practice briefs. Other gaps use labeled general practice. Current required and weaker gaps come first unless a prerequisite gap must precede them. Three estimated 30-minute activities per gap cover study, practice and a project. Preferred weeks are bounded by the number of sessions and weekly capacity.
- Regeneration preserves completed history, retires obsolete unfinished tasks and reschedules remaining work. Activity updates have no effect on skill evidence. Supported skills link to targeted assessments.
- Local SQLite `python manage.py migrate --noinput` applied `roadmaps.0001_initial`. Django shell confirmed 16 active taxonomy mappings for 16 briefs. Ruff, Django check, migration consistency and OpenAPI validation passed.
- `python -m pytest -q` passed 70 tests, including five new roadmap tests. The initial progress fixture assumed configured hours. Corrected it to check the five-hour default and added a separate profile preference test. The scheduling fixture placed 18 sessions across nine weeks at one hour per week.
- `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd test` and `npm.cmd run build` passed. All 32 tests passed, including three new roadmap tests and a targeted assessment filter test. Corrected the filter initialization order after the initial checks failed.
- Estimates describe practice time only. Browser testing, PostgreSQL concurrency and human content review remain pending.
