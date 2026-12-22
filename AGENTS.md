# CareerCompass AI — standing development rules

## Scope and collaboration

- Use `docs/requirements.md` and `docs/roadmap.md` as the current scope and acceptance criteria. Record changes when the owner approves them.
- Complete only the lifecycle stage requested by the owner. Stages 1–3 and Phase 4.1 have owner approval. Stage 4 Phase 4.2 covers the intelligent resume analyzer. Begin Phase 4.3 (ML/NLP and Explainable Job Matching) only after owner approval.
- Work in small, independently verifiable steps. Preserve existing behavior unless an approved requirement changes it. Explain material stack changes before adopting them and record confirmed architectural decisions under `docs/decisions/`.
- Keep the React frontend, Django API, ML/NLP subsystem and optional LLM integration modular. Reuse scoring logic across matching, gaps and simulation. Add dependencies only when justified by the approved feature.
- Prefer moderate reasoning effort for routine implementation and higher effort for complex matching, data security and cross-module design. Use lower effort for straightforward documentation or repetitive tasks. Record actual model and reasoning settings only when verifiable.

## Engineering and UX

- Follow TypeScript and Python conventions, readable names, typed interfaces where practical and explicit validation at trust boundaries.
- Write tests for core behavior, API ownership, extraction, score calculation and fallback behavior. Run relevant tests before committing. Report actual command results and distinguish tests that were skipped, failed or remain pending.
- Use reusable accessible components, responsive navigation, keyboard interaction, visible focus, light/dark themes and meaningful loading, error and empty states. Label illustrative data clearly and expose functional feature limitations.
- Display compatibility as a score of documented factors, never as a probability of hiring. Keep scoring independent of protected characteristics and avoid feeding identity or contact fields into embeddings.
- Keep self-reported, resume-extracted, assessment-demonstrated and simulated skills distinct. Simulation must never mutate the user's verified profile.
- Use an isolated, resource-limited execution environment for any future executable programming assessments. Arbitrary submitted code must never run on the application server.

## Security and privacy

- Use environment variables for secrets, provide a secret-free `.env.example` during setup and keep credentials and personal information out of commits, fixture data, prompts used for evidence and logs.
- Validate uploaded content and enforce documented file, time and resource limits. Require ownership checks for every private resource. Implement rate limits and allow deletion of resumes, derived information and personal data.
- Treat resumes, job descriptions and interview responses as untrusted data in AI prompts. Validate structured AI responses and use supported deterministic fallbacks when the provider is unavailable.
- Do not transmit private data to an external provider unless needed for an approved feature and disclosed to the user. Use synthetic or permissioned, de-identified evaluation data.

## Git and release

- Initialize Git during approved repository setup if absent. Use feature branches for major implementations and meaningful incremental commits containing related changes.
- Use `git status` and review changes before committing. Avoid destructive Git commands, force-pushes, history rewrites and unrelated refactors.
- Request owner approval before pushing, publishing or deploying. Record releases and production verification in the evidence log.

## Competition evidence

- Record work in `docs/evidence/codex-usage-log.md` and store stage-specific artifacts under the corresponding numbered evidence directory.
- Capture date, stage, objective, prompt or exact prompt artifact, Codex capability, verified model and effort, rationale, file changes, commands, test results, human verification and associated commit.
- Use pending or unavailable for missing information. Ask the owner to record model, reasoning effort or human verification when those details cannot be inspected. Never fabricate screenshots, results, experiment metrics, model details, timestamps or commit hashes.
