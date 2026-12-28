# Career compatibility scoring — implemented v1

**Purpose** — A bounded index of how the available career evidence aligns with a particular confirmed job description. It represents requirement alignment, never an estimate of job offers or employer decisions. The numbers below are design parameters and hypothetical examples, subject to evaluation.

**Phase 4.3 implementation** — `backend/ml/scoring/engine.py` implements the approved weights from `weights.json` and source-specific maximum strength, missing-factor normalization, the shared reusable scorer and structured per-skill evidence summaries. The version binding includes the weights/config digest, scorer and safe-projection versions, taxonomy version, exact model revision and month. Stored MatchResult snapshots include factors, contributions, reported skill strengths, relevant months, mode and availability reason. They become stale when profile/job revisions, scoring version or month changes. The API ranks with the same mode for all selected jobs and has no skill-gap persistence or simulator mutation in this phase.

## Normalized input

- Confirmed job requirements form disjoint sets R (required) and P (preferred) of canonical skill IDs. Collapse duplicates and aliases before scoring. Required wins when both classifications occur. Do not infer that a related framework, parent taxonomy category or semantic text match satisfies another skill. Unspecified requirements must be resolved before matching.
- For each candidate skill, use the strongest applicable evidence. Independent manual and confirmed resume claims have equal strength. Multiple mentions or assessment attempts cannot add together. Assessment evidence reflects the exact reviewed skill/topic coverage. Failed attempts remain visible and do not erase other evidence.
- Calculate relevant months only from reviewed work entries whose title/role alias or reviewed responsibility tags align with confirmed experience context. Use explicitly entered dates, merge overlapping calendar months, use a recorded as-of UTC month (first day) for current work; count month intervals from start month through the end month inclusive, capped before the current incomplete month, cap at required months. Education dates, employer and university prestige, name, age, location, gender, disability, nationality and other identity attributes are excluded. Unknown dates or relevance cannot be counted as known months. Projects appear as skill/project evidence, never fabricated work duration.
- Build local semantic text from reviewed career responsibility and project action/object phrases recognized by an allowlisted career vocabulary. Exclude identity, named organizations, contact details, dates, disallowed descriptors and normalized skill aliases already covered by R/P. Unrecognized phrases are omitted or reviewed. If safe residual text cannot be assembled or model unavailable, semantic factor is unavailable. Salary, hiring outcomes and personal preferences are outside the compatibility formula.

| Evidence | Strength e(s) |
| --- | ---: |
| No evidence | 0.00 |
| Retained unconfirmed resume skill or reviewed assessment result 50–79.99% | 0.50 |
| Confirmed manual or resume skill | 0.75 |
| Reviewed assessment score >= 80% | 1.00 |
| Hypothetical acquired skill | max(actual strength, 0.75) for reported evidence or 1.00 for a hypothetical pass on a supported assessment |

An assessment below 50% creates attempt history with no new positive strength. A pass is knowledge evidence for the reviewed questions, not a certificate or broad professional qualification. The maximum prior evidence for that skill is used until explicitly removed by data deletion. This design gives verified evidence additional weight within coverage. No separate demonstrated-proficiency factor is added because it would count the same skill twice.

Phase 4.5 stores the partial and pass thresholds on each published assessment version. The first banks use 50% and 80%. With five equally weighted questions, three correct answers earn partial evidence and four earn a pass. Positive attempts add a distinct evidence row and advance the profile revision, making prior matches stale. Failed attempts remain in history. The profile and matching services share the same evidence strength calculation.

## Factor definitions and initial weights

| Factor | Definition (0–1) | Initial weight |
| --- | --- | ---: |
| Required R | Mean evidence strength across distinct required skills | 0.55 |
| Preferred P | Mean evidence strength across distinct preferred skills | 0.15 |
| Semantic S | max(0, min(1, cosine(candidate residual vector, job residual vector))) | 0.20 |
| Experience E | min(1, relevant confirmed months / required minimum months) | 0.10 |

Required coverage has the largest base weight. Preferred skills matter but cannot contribute twice through a duplicate required entry. Semantic similarity captures responsibilities and transferable language, while skill names are masked to reduce correlation with coverage. E measures duration only when the job explicitly requires a positive relevant experience minimum. Check overlap with semantic factor using ablations and document residual correlation. No hard hiring qualification or rejection rule is implied by missing requirements.

Let A be the set of applicable factors. Score = 100 × sum(w_i × f_i for i in A) / sum(w_i for i in A). Active weight a_i = w_i / sum_A(w). Contribution = 100 × a_i × f_i. Display score out of 100 and factors with active weights, contributions and evidence. Compute with full precision, store score to four decimals and display two decimals. Rank stored precision descending with job title then UUID as ties.

### Applicability, missing information and modes

| Situation | Behavior |
| --- | --- |
| R or P empty | Exclude its factor and show N/A. Confirm at least one skill in either list, otherwise no score. |
| Candidate claim absent | e=0, labelled no evidence rather than known inability. Reviewed profile required before matching. |
| No explicit positive experience minimum | E unavailable/N/A and weight excluded. Zero requirement has no penalty. |
| Positive experience minimum with unknown candidate experience | E=0 as available-evidence lower credit, report experience_unknown/provisional. Known zero work experience is E=0 with known_zero label. Incomplete periods count known months only and mark limitation. |
| Semantic model unavailable, invalid vector, empty safe residual text | Omit S, report baseline mode and reason, normalize remaining weights. Scores can change scale across modes and must not be ranked together. |
| Baseline requested | Always exclude S. Same R/P/E definitions and weight renormalization. |

The engine refuses unreviewed/empty profiles and unconfirmed or skill-less jobs with a useful validation error. A reviewed profile must have at least some recorded skill, relevant project or employment evidence. Unknown candidate fields remain visible as limitations. For ranking batches and multi-role simulator, if any selected job cannot use semantic mode, use baseline across the entire comparison. For simulation both current and hypothetical snapshots must use the same configuration, as-of month, mode and applicability denominator. Simulating an acquired skill changes e(s) only, leaving S and E fixed, so improvements cannot come from duplicate skill terms or assumed work experience.

## Gap ordering and learning

For each requirement, e=0 → missing, 0<e<0.75 → partial, e>=0.75 → matched. Each matched skill still identifies whether claimed or demonstrated. For remediation, required missing/partial precede preferred missing/partial, then lower strength, then canonical name/ID. Contribution of an acquisition is 100 × active group weight × (new e − current e) / number of skills in that group. The gap reason shows the job priority, original evidence and concrete skill title. Roadmap uses this ordered list and curated prerequisite/learning templates. A completion records activity, not new proficiency until the user adds evidence or succeeds on an assessment.

Phase 4.4 labels partial evidence as unverified in the gap workspace while preserving the existing match status. Preview uses the shared weighted factor calculation on the current match snapshot, raising selected skill strengths to 0.75 and holding semantic and experience factors fixed. It is read-only. Common gaps use current canonical evidence and confirmed saved-job requirements, ordered by required frequency, total frequency and evidence strength.

Phase 4.7 uses the same coverage and weighting functions for gap previews and multi-job scenarios. Each job applies only its relevant selections. The simulator recomputes both skill groups from copied rows and keeps the original semantic and experience inputs, including unavailable factors. The optional pass scenario applies only to skills with an active question bank and evidence below 1.00. The simulator writes no match, profile, assessment or roadmap data. Roadmap links highlight relevant activities and assessments.

## Worked examples (hypothetical)

### A — Frontend candidate, semantic mode

Requirements React (confirmed 0.75) and TypeScript (demonstrated 1.00), preferred Git (confirmed 0.75). Residual cosine 0.60, 6 of 12 relevant months known. R=(0.75+1)/2=0.875, P=0.75, S=0.60, E=0.50.

| Component | Calculation | Points |
| --- | --- | ---: |
| Required | 100 × 0.55 × 0.875 | 48.125 |
| Preferred | 100 × 0.15 × 0.75 | 11.250 |
| Semantic | 100 × 0.20 × 0.60 | 12.000 |
| Experience | 100 × 0.10 × 0.50 | 5.000 |
| Total | | **76.375 → 76.38** |

Coverage is matched for both required skills, but React and Git are claims, and relevant duration is partial. Baseline on the same evidence has 64.375 raw weighted points (48.125+11.25+5), denominator 0.80, yielding 80.46875 → 80.47. The modes must be labelled because their denominators differ.

### B — Backend beginner, baseline fallback and simulation

Required Python (confirmed 0.75), Django (missing 0) and PostgreSQL (retained unconfirmed 0.50). Preferred Docker (missing 0). The job asks for six months, and candidate experience is unknown. The semantic encoder is unavailable. R=(0.75+0+0.50)/3=0.416666…, P=0, E=0 and denominator=0.80. Score=100×(0.55×0.416666…)/0.80=**28.6458 → 28.65**, provisional.

Simulate acquiring Django and Docker at claim strength 0.75. R becomes (0.75+0.75+0.50)/3=0.666666…, P=0.75, E remains 0. Score=100×(0.55×0.666666…+0.15×0.75)/0.80=**59.8958 → 59.90**. Delta=31.25 points. PostgreSQL remains partial; the job's experience minimum remains unresolved. The real profile and assessment evidence remain untouched.

### C — Data analyst, no preferred skills or duration requirement

Required SQL (demonstrated 1), Pandas (confirmed 0.75), Statistics (assessment 60%, strength 0.50). Residual cosine 0.50. P and E are N/A. R=0.75, S=0.50. Active weights are 0.55/0.75 and 0.20/0.75. Score=100×(0.55×0.75+0.20×0.50)/0.75=**68.3333 → 68.33**. Baseline uses only R and gives 75.00. A statistics gap is partial and first on the learning plan.

## Evaluation and version control

Phase 4.3 exercised the approved example with Python .75, missing Django, retained PostgreSQL .50, missing preferred Docker and unknown six-month experience. The actual unit result was **28.6458** baseline points, with the semantic factor unavailable and the 0.80 available-weight denominator. The API fixture with only Python .75, missing Django/PostgreSQL/Docker and unknown experience scored **17.1875**. Both tests use the same shared calculation. For confirmed claims, a matched skill still contributes 0.75; this is the approved evidence-strength convention. No assessment scores are manufactured. The real model factor is clamped cosine and its weight is omitted from a baseline result.

See [measured matching metrics](evidence/04-build/phase-4.3-job-matching/evaluation-results.json) for the actual synthetic baseline/hybrid comparison, held-out labels, latency and limitations. The weights were kept fixed throughout the evaluation.

Treat initial weights/evidence thresholds as hypotheses. Evaluate baseline versus semantic mode on identical labeled groups using Precision@K, Recall@K, NDCG@K, per-role breakdown, error analysis and latency. Compare fixed ablations (remove S, remove E, evidence strengths all binary) on development labels. Keep a separate untouched test split, choose parameters on development only and report when semantic fails to improve baseline. Validate bounds, duplicates, unknown values, comparable modes, monotonic hypothetical increases, evidence source changes, privacy invariance and deterministic tie ordering. Version weights, threshold, taxonomy, preprocessing, model revision, missing-data rules and rounding in configuration. See [dataset strategy](dataset-strategy.md).
