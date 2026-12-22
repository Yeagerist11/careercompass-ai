# ML and NLP subsystem

**Status** — Phase 4.2 implements deterministic document extraction, preprocessing, section/contact extraction, canonical skill normalization and transparent document quality checks. Eight synthetic PDF/DOCX documents have measured canonical skill precision, recall and F1. See the [fixture manifest](../experiments/datasets/synthetic-resumes-v1/manifest.json) and [evaluation results](evidence/04-build/phase-4.2-resume-analyzer/evaluation-results.json). Optional ML runtime, embeddings and matching remain pending; no trained model was downloaded or evaluated.

## Phase 4.2 analyzer methodology

- `ml/preprocessing/documents.py` processes PDF pages via pypdf and DOCX body paragraphs and top-level table rows in document order. `worker.py` applies a 256 MiB process limit, separate sanitized environment and 10-second parent timeout. Raw text stays in the owner-scoped database; binary remains private. Scan/image-only, encrypted, malformed, empty and resource-limit errors are surfaced with retry/manual options.
- `ml/preprocessing/resume.py` normalizes Unicode NFKC, removes control characters, collapses intra-line whitespace, preserves line boundaries and technical punctuation, locates common headings and inline headings, extracts email/phone patterns and a review-required candidate name from the opening lines. Common sections and bullet blocks drive typed draft fields. Missing required values remain blank; unknown dates remain null. Review is required for layout or field ambiguity. Text from image objects, text boxes, headers/footers and complex multi-column documents may be omitted or misordered.
- `ml/skills/extraction.py` compares 72 active canonical skills and aliases with Unicode word and technical-character boundaries. It searches skills, summary, experience, projects and certifications, with contextual guards for ambiguous short tokens. Matching aliases are deduplicated by canonical slug. Each result retains a source excerpt and a qualitative match label. User-added selections are clearly attributed to review. Candidate confirmation yields resume-reported evidence, independent of assessment performance.
- Document quality is nine boolean checks: important sections, summary (8–100 words), email and phone presence, skills heading and recognized skills, project and experience descriptions (five or more words when relevant), complete qualification and institution, repeated long career text, and recognizable measurable outcomes. The displayed value is the count of passed checks out of nine, with prioritized actionable suggestions from unmet checks. Contact values and protected characteristics do not contribute to a skill score. These are document-review indicators, and optional career sections can legitimately be absent. Checks are recalculated on corrections using corrected structured fields and original section layout.
- No external AI provider is configured for resume processing. The deterministic pipeline handles the complete supported workflow. An external provider would need explicit approved data consent and structured validation through the existing optional provider boundary.

## Processing pipeline

```mermaid
flowchart LR
    A[Resume PDF / DOCX] --> B[Bounded text extraction]
    J[Manual job description] --> C[Preprocess and section]
    B --> C
    C --> D[Identify skills and evidence spans]
    D --> E[Normalize aliases to skill IDs]
    E --> F[Review and confirm profile / requirements]
    F --> G[Structured coverage and experience]
    F --> H[Career responsibility projection]
    H --> I[Local sentence embeddings]
    I --> K[Cosine similarity]
    G --> L[Shared compatibility scorer]
    K --> L
    L --> M[Score factors / gaps / explanations]
    M --> N[Learning tasks / simulator]
```

| Step | Implementation responsibility and output |
| --- | --- |
| Extraction | pypdf and python-docx in a bounded subprocess return text, source page/paragraph references and parser warnings. Reject unsupported/encrypted or unsafe input and constrain decompression/page/text size. Scanned-only PDFs trigger manual entry. |
| Preprocessing | Unicode NFKC on a matching copy, whitespace normalization, retain line boundaries, punctuation and offsets. Use spaCy tokenizer/sentence boundaries and heading regex to separate technical skills, soft skills, education, experience, projects and certifications. Preserve meaningful symbols C++, C#, .NET and case context. |
| Skill identification | Versioned spaCy PhraseMatcher patterns and context-sensitive regex for short tokens, with exact supporting spans and section/source. Detect negation (no experience with X, learning X) and distinguish mention from confirmed claim. Identify missing sections and format suggestions. |
| Normalization | Canonical skill IDs, case-insensitive aliases where unambiguous, longest-match spans and duplicate collapse per source. Return unmatched/ambiguous terms for human review. |
| Requirement classification | Split headings and clauses: required/must/minimum versus preferred/nice-to-have/bonus. Treat responsibility mentions without clear qualification as unspecified and surface for review. Conflicts default to required for a single canonical ID, with source evidence. Extract months from explicit positive duration phrases; human confirms scope. |
| Feature engineering | Reviewed profile evidence, distinct R/P lists, relevant confirmed work intervals, explicit experience minimum and career-responsibility residual text assembled from an allowlisted career action/object vocabulary. Build score inputs free of names, contact, employers, institutions and protected attributes. |
| Embeddings | Load one pinned English sentence-transformer offline from vetted safetensors files; disable remote custom code. Split safe residual text on sentence boundaries with tokenizer-aware chunk limits, at most 20 chunks per document, normalize embedding per chunk then normalized mean. Mark empty/overlimit projection with clear limitation; do not truncate silently. |
| Similarity | Compute cosine over finite nonzero vectors with scikit-learn or equivalent NumPy dot product of normalized arrays; clamp negatives to zero. No vector DB or persistent personal vectors. |
| Score and recommendations | The [shared compatibility engine](scoring-design.md) calculates baseline or semantic scores and explanations. Gap priority drives templated learning activities. Optional provider can enhance advice only after validation and consent. |

## Library responsibilities

| Library | Usage |
| --- | --- |
| spaCy | English tokenization, sentence segmentation, phrase matching, section/context rules. Start with a blank English pipeline and sentencizer; evaluate richer model only if beneficial. |
| Sentence Transformers | Local pretrained sentence embeddings, normalized vectors and versioned encoder. CPU first. |
| scikit-learn | Cosine similarity and extraction/ranking evaluation metrics including NDCG. No needless training. |
| NumPy | Finite vector and tensor checks, arithmetic, deterministic aggregation and score boundary validation. |
| Pandas | Offline dataset loading, grouped metric tables, error slices and results export. |
| MLflow | Offline run parameters, metrics, manifests, code/config/data/model versions, results and limitations. No raw user documents in logs/artifacts. |

## Initial skill taxonomy

Seed a small English catalog for frontend, backend and data analyst roles. Each entry has stable ID, canonical name, category, aliases, ambiguity rules, optional parent, description/source reference and taxonomy version. Review soft skills separately and avoid inferring personality traits from writing style. Parent links help navigation, do not automatically count toward coverage.

| Category | Example canonical skills |
| --- | --- |
| Languages | JavaScript, TypeScript, Python, SQL, HTML, CSS |
| Frameworks/libraries | React, Django, Django REST Framework, Pandas, NumPy, scikit-learn |
| Databases | PostgreSQL, MySQL |
| Tools/cloud | Git, Docker, GitHub Actions, AWS (explicit service skills where needed) |
| Methods/domains | REST API design, testing, statistics, Machine Learning, data visualization |
| Soft skills | Communication, teamwork (direct claims/evidence only) |

| Alias examples | Canonical handling |
| --- | --- |
| React.js, ReactJS, React | React (do not conflate React Native) |
| Postgres, PostgreSQL | PostgreSQL |
| ML, Machine Learning | Machine Learning when ML is a standalone technical phrase |
| JS, JavaScript | JavaScript, but Java stays separate |
| PyTorch, torch | PyTorch when context identifies the library |
| R, C, Go | Require case and programming context; ordinary words are ambiguous |
| REST, REST API, RESTful API | REST API design when qualification explicitly concerns that activity |

Normalize case/punctuation only using curated alias rules. Longest-match precedence prevents C inside C++ or Java inside JavaScript. Do not fuzzily assign an unknown skill with high embedding similarity. Provide a review path for unsupported terms and seed expansion through versioned changes.

## Baseline and semantic comparison

Baseline uses canonical skill evidence and relevant experience, with exact configuration from [scoring-design.md](scoring-design.md). Semantic mode adds residual responsibility alignment without duplicating recognized skills. Both calculate the same R/P/E and gap categories. Save mode and effective weights; compare rankings only using a common mode. All components are interpretation aids with imperfect coverage. An unreviewed profile or job is ineligible.

| Candidate pretrained model | Verified card metadata | Rationale |
| --- | --- | --- |
| sentence-transformers/all-MiniLM-L6-v2 | 384-dimensional vectors, Apache-2.0 | Proposed default, compact CPU-oriented model; evaluate token truncation and role-specific similarity. [Model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) |
| sentence-transformers/all-mpnet-base-v2 | 768-dimensional vectors, Apache-2.0 | Optional benchmark candidate with larger vectors and expected additional resource cost; measure rather than assume improvement. [Model card](https://huggingface.co/sentence-transformers/all-mpnet-base-v2) |

Pin exact model revision, tokenizer, library version and chunk/normalization settings in the experiment configuration after approved provisioning. Check model licenses, training-data limitations and model file integrity. Keep the initial evaluation in English, document vocabulary gaps and test out-of-coverage role behavior. Track warm and cold latency separately and use baseline fallback when resource bounds prevent encoding.

## AI provider abstraction and learning engine

Service accepts a typed advice request built only from canonical role and gap metadata/optional reviewed safe responsibility summary, with a fixed prompt and schema. Implement a deterministic template provider and optional OpenAI provider behind the same interface. Proposed response fields are skill_id, learning_objective, exercise, project_idea and estimated_minutes. Validate known skill IDs, allowed types, text/length/time limits, no external links from untrusted generated output, no tool calls or writes. Owner must approve external provider use and user must opt in before transmitting career data. On timeout, validation error, missing credentials or opt-out, return curated templates and source metadata. Advice cannot change score, assessment grade, profile evidence or requirement classification without user review.

Roadmap generator consumes ordered gaps and selected study hours per week, assigns reviewed templates with prerequisites and 1–240-minute tasks across days 1–7, then increments week. Preserve completed tasks on replan; never verify skills based solely on task completion. Assessments use a reviewed small bank per supported skill (proposed 5–10 questions/version initially), server-graded options and topic breakdown. No generated grading or executable code in MVP.

## Experiment reproducibility

Define dataset, taxonomy, preprocessing, scorer and model configs with IDs/digests. Record git commit when available, seed, split group IDs, metric definitions, package lock digest, CPU/runtime details and elapsed times. Log evaluation per role and aggregate to local/private MLflow tracking (separate from application PostgreSQL). Store synthetic/de-identified artifacts only. Run deterministic baseline first, semantic default, optional model comparison and ablations under identical splits. Keep failures and limits in results. See [dataset strategy](dataset-strategy.md).
