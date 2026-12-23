# Phase 4.3 — ML/NLP and Explainable Job Matching verification

**Date** — 22–23 December 2026, UTC+05:30. The owner approved Phase 4.2. The clean baseline was `2f8be784e049800c784cc2767aa48a07eae7eb43` on `feature/resume-analyzer`. Work takes place on `feature/explainable-job-matching`. Phase 4.4 awaits owner approval.

## Objective, prompt and Codex usage

Implement private job description management, reviewable requirement extraction, structured candidate representation, deterministic evidence coverage and experience scoring, genuine local semantic inference with explicit fallback, weighted explanations, consistent job ranking and a reproducible synthetic model evaluation. Preserve prior authentication, profiles and resume synchronization. The complete skill-gap, assessment, learning and simulation modules remain future phases.

- [Exact supplied Phase 4.3 prompt](project-prompt.txt), SHA-256 `bff189cfe68292bf275c5ee9186642da44fe2c494245bafb6bf94f49e356d0f1`. Owner subsequently directed continuation.
- Actual Codex capabilities used include repository/design inspection, official model/library reference research, architecture/privacy reasoning, public dependency and model provisioning with environment approval, Django/DRF and React/TypeScript implementation, migrations, shared Python scoring, manually authored synthetic evaluation fixtures, real CPU inference, MLflow experiment tracking, API/unit/browser testing, error recovery, screenshots, Git commits and evidence authoring.
- Exact Codex interface model and reasoning effort were unavailable from observable results. Owner confirmation remains pending. Higher reasoning is appropriate for scoring, privacy, semantic representation and transactional snapshot consistency; moderate effort for implementation and tests. This is a recommendation, not a claimed actual setting.
- [ADR 0007](../../../decisions/0007-explainable-matching.md) recorded the model and contract refinements before implementation. Job description file upload was optional; the approved pasted-text workflow and resume-specific private file parser were retained. The optional Sentence Transformers and MLflow runtime was installed in the existing project virtual environment, with no system-level installation or external customer-data transfer.

## Implemented features

| Area | Implementation | Principal source paths |
| --- | --- | --- |
| Job CRUD | Owned saved descriptions, role/title/company, full/part-time/contract/internship metadata, workplace/location preferences, revision ETags, create/edit/delete and history | `backend/apps/jobs/{models,serializers,services,views,urls}.py` |
| Job extraction | Required/preferred/unspecified heading and clause rules; alias normalization, longest-span priority, deduplication, negation handling, source excerpts; explicit duration/context, title, education/certifications, responsibilities and domain labels | `backend/ml/preprocessing/jobs.py`, `backend/ml/skills/extraction.py`, `backend/apps/skills/migrations/0005_job_taxonomy.py` |
| Candidate representation | Reviewed skills with max-strength provenance, work/internship titles/descriptions and dates, summary/projects, qualification and certification text; allowlisted career phrases and role context; exclude account identity and organizations | `backend/ml/matching/representation.py`, `backend/apps/matching/services.py` |
| Semantic engine | Pinned local MiniLM CPU model, verified safetensors and config/tokenizer file hashes, lazy model load, bounded memory cache and phrase chunks, finite cosine clamped to [0,1], explicit availability reasons | `backend/ml/embeddings/{config,provision,encoder}.py`, `backend/requirements/matching.txt` |
| Scoring and explainability | Reusable independent weighted scorer, missing factor normalization, matching evidence strengths, required/preferred evidence and partial/missing reasons, distinct relevant months, immutable snapshots and staleness, common-mode ranking | `backend/ml/scoring/engine.py`, `backend/apps/matching/`, `backend/apps/resumes/services.py` |
| Frontend | Job entry and history, editing and deletion, extracted requirement review, experience/context sections, score/mode, Recharts bar visualization and accessible text breakdown, evidence, filtered/sorted ranking and detail reports. Job page lazy-loaded | `frontend/src/features/jobs/`, app routing, profile review, dashboard and stylesheet |
| Evaluation | 13 synthetic profiles, 12 synthetic jobs, 88 within-split pairs, independently authored 0–3 relevance grades and canonical skill/priority labels, actual baseline/hybrid evaluation, measured latency, four local MLflow runs | `experiments/datasets/synthetic-job-matching-v1/`, `backend/ml/evaluation/job_matching_metrics.py`, `backend/ml/tracking/config.py` |

Database adds JobDescription, JobRequiredSkill and MatchResult, and reuses JobRole. Three schema/seed migrations applied on SQLite: `skills.0005_job_taxonomy` (14 new canonical skills, 86 active total), `jobs.0003_jobdescription_jobrequiredskill_and_more`, `matching.0001_initial`. Provenance and ownership relationships remain real FKs. Match snapshots store revision/month/config/taxonomy/model versions and reason rather than raw private career text. Profile/job updates mark snapshots stale; resume deletion purges affected profile match history and job/account deletion cascades.

The implemented [API design and examples](../../../api-design.md) include nine paths and twelve HTTP operations, counted from the validated OpenAPI schema: GET/POST `jobs/`, GET/PATCH/DELETE `jobs/{id}/`, POST `jobs/{id}/extract/`, PUT `jobs/{id}/requirements/`, POST `jobs/{id}/match/`, GET `matches/`, POST `matches/rank/`, GET `matches/{id}/`, GET `matches/{id}/explanation/`. The shared scoring engine exposes ordered matched/partial/missing evidence within the result, preparing Phase 4.4 without separate gap routes or state. The API refuses unreviewed profiles and unconfirmed/empty jobs with 422.

## Actual model provisioning and runtime

Native unprivileged model connectivity initially failed (`curl: (7)`), and default pip index probes found no available distribution. Environment-approved connectivity/research and pip dry run resolved the optional packages. Installation of `sentence-transformers==5.7.0` and `mlflow==3.19.0` succeeded, with the Windows PyTorch wheel and supporting packages. `pip check` found no broken requirements. No system software was installed.

| Field | Verified value |
| --- | --- |
| Model | `sentence-transformers/all-MiniLM-L6-v2` |
| Immutable revision | `c9745ed1d9f207416be6d2e6f8de32d1f16199bf` |
| Publisher license | Apache-2.0 ([model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/c9745ed1d9f207416be6d2e6f8de32d1f16199bf)) |
| Model weights | 90,868,376 bytes; SHA-256 `53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db` matches the [publisher's pinned safetensors digest](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/c9745ed1d9f207416be6d2e6f8de32d1f16199bf/model.safetensors) |
| Configuration | 11 downloaded immutable model/config/tokenizer/card files; all digest checks pass with `python -m ml.embeddings.provision`. Runtime loads known module classes only, `local_files_only=True`, `trust_remote_code=False`, `use_safetensors=True`, token disabled. |
| Local runtime | Windows, Python 3.12.4, 8 logical CPUs, CPU inference using 2 Torch threads; PyTorch 2.16.0, Sentence Transformers 5.7.0, Transformers 5.27.1, NumPy 2.5.5, MLflow 3.19.0. |
| Genuine smoke | CPU encoder loaded; `semantic_similarity(('build predictive models','clean datasets'),('train predictive models','evaluate model metrics'))` returned `0.5591044955157766`, reason `available` (initial load 25.28 s). |
| Evaluation cold load | 16.3225 seconds; model was genuinely available for all 13 query pools. |

The model is lazy-loaded into one process memory cache. Fixed action/object phrases derived from reviewed career records are deduplicated, sorted, screened against covered skill aliases and limited to 20 short chunks per side. No arbitrary language, names, contact or employer/institution tokens are passed to the model. Each phrase is encoded as a normalized 384-component vector; mean-pool and use normalized dot product. `max(0,min(1,cosine))` is the semantic factor. No raw personal embedding persists. Empty/over-limit projection or unavailable runtime yields an explicit baseline. A ranking batch uses common baseline if any selected job cannot support semantic inference. Model weights, venv and MLflow DB/artifacts remain ignored by Git.

## Scoring methodology and executed examples

The approved 55/15/20/10 weights apply to distinct required skills, preferred skills, semantic and relevant experience respectively. Candidate manual/confirmed resume evidence strength is .75, retained unconfirmed resume .50, absent evidence 0; use strongest applicable claim without repeated keyword credit. Positive experience minimum uses explicitly relevant reviewed work title/role/canonical skill context, inclusive unique full calendar months and current incomplete month excluded. Unknown experience yields lower available-evidence credit and a limitation. Empty required/preferred sets or absent positive experience minimum are N/A; missing candidate evidence is zero. Unavailable semantic factor is N/A. Normalize base weights over available factors and persist score to four decimals. Education/certifications/employment metadata are informational. Assessment-demonstrated strength is reserved for real assessment evidence. [Approved scoring design](../../../scoring-design.md).

| Executed fixture | Required | Preferred | Semantic | Experience | Stored result |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unit test approved scenario B (Python .75 / Django 0 / PostgreSQL .50; Docker missing; six months unknown) | .4166667 | 0 | N/A | 0 | 28.6458 baseline |
| API fixture with only Python .75, same other required/preferred and unknown duration | .25 | 0 | N/A | 0 | 17.1875 baseline |
| Required-only confirmed skill | .75 | N/A | N/A | N/A | 75.0000 baseline |

The first row uses denominator .80, required contribution `100 × .55 × .4166667 / .80 = 28.645833...`; missing preferred and experience are active zero factors. Duplicate Python claims and duplicate priority entries collapsed to one canonical skill. Tests also verify 13 distinct relevant complete months from overlapping and current work entries, invalid strengths/weights, bounds, unavailable semantic inference, consistent ranking and stable ties. Positive contributors are derived from actual factors; missing/partial skill recommendations and evidence source types are deterministic, never generated by an LLM.

The **actual 23 December browser fixture** for Synthetic Backend Developer stored **37.1417** semantic compatibility points. The confirmed candidate had Python as a manual .75 claim, Django/PostgreSQL/Docker absent, six reviewed backend-relevant months out of the job's 12 requested. The four contributions from the isolated persisted snapshot were required 13.75, preferred 0, genuine MiniLM semantic cosine factor .9195873182 contributing 18.3917463642, and experience 5.00. The actual second Synthetic Interface Developer job stored 9.7937 semantic points (no skill evidence for its required/preferred sets, no duration requirement, true cosine .4407159264 and normalized semantic weight .2222222). The rank response used semantic mode for both and ordered backend first. See [report](compatibility-report.png), [factor chart](factor-contributions.png) and [ranked jobs](ranked-jobs.png).

## Actual evaluation dataset and model comparison

[Synthetic fixture dataset](../../../../experiments/datasets/synthetic-job-matching-v1/README.md) has 4 development candidates/4 jobs (16 pairs), 9 held-out synthetic candidates/8 different jobs (72 pairs), all fictional. Ground truth skill/priority labels and relevance grades are defined manually in the [fixture JSON](../../../../experiments/datasets/synthetic-job-matching-v1/fixtures.json) before evaluation, with reviewable rationale and split-specific IDs. Distinct role/job/profile texts, fixed weights, fixed as-of month 2026-12-01; no held-out weight tuning. No independent human label adjudication, external corpus or real-world sample.

Exact `(job, canonical skill slug, priority)` extraction counts:

| Split | Jobs | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 4 | 20 | 1 | 0 | 95.24% | 100% | 97.56% |
| Held-out synthetic | 8 | 46 | 3 | 0 | 93.88% | 100% | 96.84% |

The extra predicted draft mentions were role/experience context terms Data Science, Machine Learning and MLOps. The original measured errors remain visible (including one required classification of a context phrase); review and explicit confirmation remain necessary. All matching comparisons use manually confirmed canonical requirement labels, evaluating scoring independently of draft extraction errors. No labels altered to inflate metrics.

| Split and method | P@1 | R@1 | NDCG@1 | P@3 | R@3 | NDCG@3 | P@5 | R@5 | NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development baseline | 1.0000 | .8750 | 1.0000 | .4167 | 1.0000 | .9867 | .3125 | 1.0000 | .9982 |
| Development hybrid | 1.0000 | .8750 | 1.0000 | .4167 | 1.0000 | .9867 | .3125 | 1.0000 | .9982 |
| Held-out baseline | .8889 | .3646 | 1.0000 | .6296 | .7604 | .9209 | .4667 | .9167 | .9482 |
| Held-out hybrid | .8889 | .3646 | 1.0000 | .6667 | .8021 | .9361 | .5111 | 1.0000 | .9707 |

Macro metrics over identical pools. Precision@K = relevant retrieved/min(K,pool size); recall = relevant retrieved/all relevant; NDCG uses 0–3 gains `2^grade-1` and log2 discounts. Grade >=2 defines binary relevance. Development K=5 clipped to four available jobs; one held-out query has no relevant jobs, contributes zero precision and is excluded from recall/NDCG (8 eligible held-out queries). All 13 query pools supported genuine hybrid inference, zero fallback queries. Hybrid improved held-out NDCG@3 and NDCG@5 in this run, with unchanged top-1 and development metrics. Small synthetic corpus and same-author labels do not establish general superiority or real-world performance.

| Timing | Development | Held-out synthetic |
| --- | ---: | ---: |
| Mean baseline pair calculation | 2.92 ms | 2.18 ms |
| Mean hybrid pair calculation, including safe projection/cache | 15.59 ms | 8.63 ms |

Actual timings from the offline evaluation (not API end-to-end or production latency). [Complete results with per-query rankings, raw metrics, version settings and limitations](evaluation-results.json). [Observed rendered metrics](evaluation-results.png).

### Actual MLflow experiment

MLflow 3.19.0 installed and recorded four real runs in local SQLite `backend/mlflow.db`, experiment `careercompass-phase43-job-matching-v1` (ID 1). The local artifact store records synthetic fixture JSON and results, parameters, metrics and versioned model/config. No private resume, job or personal content enters tracking. The supervised local UI captured [actual experiment runs](mlflow-experiments.png).

| Split | Approach | Actual run ID |
| --- | --- | --- |
| Development | Baseline | `25894f2e82084b76b5903c7d25d2b543` |
| Development | Hybrid | `220871895d2f4629a475254d55818cc1` |
| Held-out synthetic | Baseline | `b53b9238e8104b5fa4f80e309eae27df` |
| Held-out synthetic | Hybrid | `771cabbb77224438b84f7597916a26b1` |

## Verification commands and results

| Check | Actual command/method | Observed result |
| --- | --- | --- |
| Git | `git status --short --branch`, `git log`, `git switch -c feature/explainable-job-matching` | Clean approved baseline, branch created. |
| Dependency and connectivity | `curl.exe -I` pinned public URL; `pip index versions`; escalated `pip install --dry-run --report`, `pip install sentence-transformers==5.7.0 mlflow==3.19.0` | Environment-approved public provisioning succeeded after default network failure; `pip check` no broken requirements. |
| Model provisioning | Backend `.venv\Scripts\python.exe -m ml.embeddings.provision` | Downloaded pinned files, published weight SHA-256 verified; final all 11 file digests rechecked. |
| Migrations and checks | Backend `manage.py makemigrations jobs matching`, `manage.py migrate`, `manage.py check`, `makemigrations --check --dry-run` | Three new migrations applied; zero issues; no unapplied model changes. |
| Python lint | Backend `.venv\Scripts\python.exe -m ruff check .` | Passed. |
| Backend tests | Backend `.venv\Scripts\python.exe -m pytest -q` | 56 passed in 43.85 s, 0 failed, 0 skipped. Actual provisioned semantic encoder smoke and all previous backend regressions included. |
| OpenAPI | Backend `manage.py spectacular --validate --file "$env:TEMP/careercompass-43-schema.yaml"` | Final schema validation passed without warnings/errors after enum naming overrides. |
| Frontend checks | `npm.cmd run format:check`, `npm.cmd run typecheck`, `npm.cmd run lint` | Passed; subsequent 23 December E2E source check also passed. |
| Frontend tests | `npm.cmd test` | 24 passed across 5 files, 15.86 s, 0 failed, 0 skipped. |
| Production build | `npm.cmd run build` | Passed; 2,286 modules. Lazy-split initial 387.42 kB and JobPage 440.38 kB, 4.83 s build. |
| Actual ML evaluation | `python -m ml.evaluation.job_matching_metrics ... --track` | Actual metrics above; model available and four MLflow runs recorded. |
| Edge end-to-end | `npm.cmd run test:browser` with Edge and isolated environment below | 4 passed in 2.0 minutes on 23 December, 0 failed, 0 skipped. Original auth/profile, live health/theme, resume import/deletion and actual hybrid matching workflow. |
| Local development preview | Loopback `curl.exe` for Django/Vite routes on 23 December | `/`, health, readiness and auth CSRF through Vite 5173 HTTP 200; unauthenticated jobs and matches HTTP 401. Existing Django service on 8000 preserved. Local MLflow UI on 5001 returned HTTP 200. |
| Documentation and evidence checks | Python pathlib/re/hashlib and JSON inspection | 33 Markdown files, 180 relative links, balanced fences, exact original prompt byte match, 9 PNG captures and four recorded MLflow runs with actual encoder available. |

**84 automated tests passed across all final suites.** The real E2E matching flow signed in, reviewed a synthetic candidate profile with a manual skill and six months of work, created and extracted two jobs, confirmed priorities, computed a real MiniLM result, inspected charts and evidence, ranked both in the same hybrid mode and opened the saved report. The 375 px width assertion passed. The original auth, resume and live journeys passed on the same isolated environment.

### Reproduce evaluation and live browser checks

From backend after migrated core dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements/matching.txt
.\.venv\Scripts\python.exe -m ml.embeddings.provision
$env:DJANGO_SETTINGS_MODULE='config.settings.development'
.\.venv\Scripts\python.exe -m ml.evaluation.job_matching_metrics ..\experiments\datasets\synthetic-job-matching-v1\fixtures.json --output ..\docs\evidence\04-build\phase-4.3-job-matching\evaluation-results.json --track
.\.venv\Scripts\python.exe -m mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5001
```

For recorded browser runner use separate isolated processes rather than the managed Windows auto-teardown path. Stop the existing Vite server for this project first.

```powershell
# Backend terminal
$env:DJANGO_SETTINGS_MODULE='config.settings.development'
$env:DATABASE_ENGINE='sqlite'
$env:SQLITE_DATABASE_PATH='phase43-e2e-' + [guid]::NewGuid().ToString('N') + '.sqlite3'
$env:ALLOWED_HOSTS='127.0.0.1,localhost'
$env:DJANGO_DEBUG='true'
$env:CSRF_TRUSTED_ORIGINS='http://127.0.0.1:5174'
$env:CORS_ALLOWED_ORIGINS='http://127.0.0.1:5174'
$env:DJANGO_SECRET_KEY=[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:JWT_SIGNING_KEY=[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:SEMANTIC_ENABLED='true'
.\.venv\Scripts\python.exe -m config.browser_test_server
```

```powershell
# Frontend terminal
$env:API_PROXY_TARGET='http://127.0.0.1:8001'
$env:VITE_API_BASE_URL='/api/v1/'
npm.cmd run dev -- --host 127.0.0.1 --port 5174
```

```powershell
# Separate frontend test terminal
$env:PLAYWRIGHT_CHANNEL='msedge'
$env:PLAYWRIGHT_EXTERNAL_SERVERS='true'
npm.cmd run test:browser
```

The isolated helper uses a phase-specific DB and private resume directory, and adjusts the register throttle only for its synthetic test server to accommodate four independent accounts on one loopback IP. Ordinary app/test settings retain the production registration limit. Model data is public and the ignored local verified model cache is shared.

## Errors and fixes

| Observed issue | Cause and correction | Verification |
| --- | --- | --- |
| Default network access unavailable | Sandbox blocked direct Hugging Face connectivity and pip index lookup. Used approved public network provisioning, dry-run dependency resolution and verified bytes. | Install/provision, pip check and genuine semantic inference succeeded. |
| Initial lint and frontend type errors | Unformatted fixture statements/imports; Testing Library first result may be undefined. Formatted/sorted and checked the element exists. | Final Ruff/typecheck pass. |
| Initial OpenAPI enum warnings | Request/result modes differ and employment preference choice sets match. Added explicit enum names. | Final schema validation passes. |
| Component test ambiguous fallback text | Both factor row and result banner disclose the same reason. Used banner-specific query. | Final 24 component tests passed. |
| Bundle over 500 kB | Recharts increased initial bundle size; lazy-loaded matching workspace. | Initial and job chunk each under 500 kB. |
| First browser suite partially failed | Controlled work-review checkbox waits for API save; immediate `.check()` expected a synchronous native change. Fourth synthetic registration hit 3/hour loopback limit. Used click plus checked-state wait, scoped registration capacity to isolated browser helper. | Final 23 December full browser suite passed all four cases. |
| Initial MLflow UI capture went to GenAI overview | Current UI defaults to GenAI. Switched to Model training Runs view. | Actual four recorded runs captured. |

## Security, fairness and known limitations

[Phase 4.3 security review](../../../security.md) describes ownership, strict inputs, model isolation/integrity, safe projection, limits, stale snapshots and deletion. Paired tests vary synthetic name, email, age/religion wording and employer name while preserving technical evidence and projection, producing identical score inputs/results. The actual encoder smoke and evaluation separately exercise genuine local inference. This checks selected invariants rather than comprehensive demographic fairness. No protected or contact fields enter scoring, and no private input is sent externally. Dependency/model network use fetched only public packages and pinned model files.

Remaining limitations: English rules and fixed vocabulary miss unusual layouts, implicit qualifications, context, ambiguity and negation; extracted role/experience mentions can be surplus draft suggestions. Career relation judgment remains approximate; education/certifications are informational. Manual pasted job descriptions are implemented; optional job file imports await a separate safe job-file lifecycle. No assessment-demonstrated skill evidence yet. PostgreSQL multi-worker locking, production proxy/TLS/security/dependency audit, inference worker hard time/memory isolation, broader accessibility, workload and real-world fairness/accuracy checks remain pending. CPU cold start is visible and fallback occurs when the model/runtime/safe text is unavailable. No full skill-gap or simulation implementation.

## Observed screenshots

The application captures below come from the actual passing Edge browser test on 23 December using an isolated synthetic profile and job descriptions. The evaluation results are rendered directly from measured JSON, and the MLflow experiment capture is from the actual local experiment Runs view with the workstation source-path column outside the captured viewport. No private or real candidate data is used.

- [Job description submission](job-submission.png)
- [Extracted requirements](extracted-requirements.png)
- [Compatibility report](compatibility-report.png)
- [Factor contribution chart](factor-contributions.png)
- [Matched and missing skills](matched-missing-skills.png)
- [Ranked jobs](ranked-jobs.png)
- [Responsive mobile matching](job-matching-mobile.png)
- [Actual evaluation results](evaluation-results.png)
- [Actual MLflow experiment runs](mlflow-experiments.png)

## Local commits

| Actual commit | Scope |
| --- | --- |
| `6f678c99f554624fb4a7740989f607be4d3efe86` | Job/requirement/match models and API; shared scoring, model provisioning/inference, taxonomy, synthetic fixtures/evaluation and regression tests |
| `33f228c2dfb792d6983b3924cdf1bd101ba3ec85` | Job matching frontend, charts, review/ranking and frontend/E2E tests |

Staged `git diff --cached --check`, filename/stat and common credential signature checks passed for both implementation commits. Optional virtual environment, public model cache, local MLflow DB/artifacts, development/E2E databases and private file roots remain ignored. The documentation and evidence commit follows on `feature/explainable-job-matching`; its full hash is available in `git log`. All commits are local. Owner review pending; no push, merge or publication performed.
