# Phase 4.7 — Career Readiness Simulator

28 December 2026 (UTC+05:30). [Owner request](project-prompt.txt). Implementation `113d638abd6f010bdbc7396c3507a715bc89e999`.

- The authenticated simulator compares up to five confirmed jobs and 20 selected skills. Current and simulated scores use the same scoring configuration, mode and applicability. Combined evidence is recalculated with shared coverage and weighting functions. Semantic and experience inputs stay fixed.
- Default reported strength is 0.75. The optional hypothetical pass sets 1.00 for eligible skills with active assessments. The roadmap link selects the job and highlights relevant learning activities and assessment links. No scenario, match or evidence is saved.
- Focused backend tests passed 8/8. In the baseline fixture, Django and Docker together raised compatibility from 17.1875 to 48.4375, matching the existing preview. Tests checked unchanged database rows, unauthorized access, invalid selections, revision conflicts, job-specific gains and common fallback. Semantic comparison fixtures used controlled values.
- Focused frontend tests passed 7/7, covering scenario clearing, comparisons, retry and roadmap handoff. Full `python -m pytest -q` passed 75 tests, including five new simulator tests. Full `npm.cmd test` passed 36 tests, including four new UI tests.
- Ruff, Django system check, migration consistency, OpenAPI validation, frontend lint, type checking and production build passed. No new dependencies or database models. Live browser and PostgreSQL concurrency verification remain pending.
