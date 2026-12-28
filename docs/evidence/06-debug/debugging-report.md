# Stage 6 — Debug

28 December 2026 (UTC+05:30). [Owner prompt](project-prompt.txt) · [Stage 5 baseline](../05-test/testing-report.md). Fix commit `f3fe9294199c98533e88508f7723d05ca2db437e`.

| Check | Stage 5 | Stage 6 final |
| --- | --- | --- |
| Backend | 81 passed, 1 failed | 88 passed |
| Frontend | 39 passed | 39 passed |
| Edge | 4 passed | 4 passed |
| Python advisory IDs | 8 distinct | 1 |
| npm advisories | 0 | 0 |
| Axe violations | 2 occurrences | 0 in nine states |

Final suites ran 131 tests with no failures or skips. SQLite migrations, Django checks, OpenAPI validation, Ruff, Prettier, ESLint, TypeScript, pip check and the production frontend build passed.

## Findings and fixes

- **Dependencies.** The initial pip-audit scan reproduced 14 records across three packages, including duplicates. The resolver accepted pypdf 7.2.0 and pip 26.2 on Python 3.12.4. Updated the input ranges, exact pins, virtual environment and Docker installer invocation. The new PDF version addresses excessive CMap memory usage. The installer update covers the six distinct pip advisories. Seventeen resume tests passed, including malformed, encrypted and scanned documents. The security suite checks the PDF version floor. [pypdf advisory](https://github.com/advisories/GHSA-vxwm-8m4v-3m2w) · [pip advisory](https://github.com/advisories/GHSA-qwm4-qh6w-59xr)
- **Remaining advisory.** pip-audit exited 1 for Pillow 13.0.0, pulled in by matplotlib. The registry offered no newer release and the ImageMath advisory lists no patched version. The resume parser uses pypdf and python-docx. No ImageMath call was found there. [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) · [Audit results](dependency-audit.json)
- **Scoring.** The configured-fallback case failed before changes. The simulator used batch ranking for a single job, replacing `semantic_disabled` with `ranking_common_baseline`. Apply the common fallback only to comparisons with multiple jobs. Four focused cases passed with exact factor comparisons. The mixed-mode ranking test now also checks the common reason. Scores and weights agree across matching, gap preview and simulation.
- **Accessibility.** Edge reproduced a focusable SVG with `tabindex="0"` inside the hidden dashboard chart. Disabled the Recharts keyboard layer on both charts. The adjacent text reports provide equivalent scores and factors. Browser assertions check the tab stops. Keyboard skip navigation, visible focus and mobile dialog focus return passed. [Axe results](accessibility.json)
- **Contrast.** Axe still marks SVG text inconclusive on the match and two dashboard views because of short labels and image backgrounds. Both charts use the same text and muted colors on the card surface. Computed dashboard label ratios were 6.17:1 and 14.33:1 in light mode, 8.89:1 and 14.50:1 in dark mode. These exceed 4.5:1 for normal text. The check covers axis labels only.
- **HSTS.** Production checks initially raised W005 and W021. Added separate opt-ins for subdomain coverage and preload, with a guard against preload alone. Both default off pending domain verification. With both enabled, Django reported zero issues. Six security tests passed covering the PDF floor, HTTPS headers, redirect policy, invalid configuration and development HTTP. [Production requirements](../../deployment.md)

## Verification notes

Ran `python -m pytest -q -ra --tb=short` with a fresh workspace `--basetemp` after the first resume run encountered temporary-directory permissions. Focused checks used `tests/test_phase42_resumes.py`, `tests/test_stage6_security.py` and the matching, simulation and Stage 5 integration tests. Ran `python -m pip check`, `python -m pip_audit --path .venv/Lib/site-packages --format json`, Django `check --deploy`, migration consistency and `spectacular --validate --fail-on-warn`.

Ran `npm.cmd audit --audit-level=low --json` after a DNS retry, `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run format:check`, `npm.cmd test`, `npm.cmd run build` and `npm.cmd run test:browser -- --workers=1` with isolated SQLite and Edge servers and axe-core 4.11.1. Earlier browser attempts encountered registration, inference and parser timeouts under concurrent load. The standalone rerun passed all four journeys. Timing sensitivity remains a limitation.

Docker CLI and engine pipe were absent. PostgreSQL tools were unavailable and the local port 5432 probe failed. Container builds, PostgreSQL runtime and production TLS remain unverified. No system software was installed.
