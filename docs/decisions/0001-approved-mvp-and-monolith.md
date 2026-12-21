# ADR 0001 — MVP scope, stack and architecture

**Status** — Accepted by owner in Stage 2 request (21 December 2026).

## Context

One developer must deliver and evaluate an end-to-end career preparation journey within a one-month competition timeline. The initial requirements include ten modules and honest lifecycle evidence.

## Decision

Retain approved Stage 1 MVP scope (account/profile, text-based resume analysis, manual job matching and gaps, curated MCQs, roadmap, simulator and dashboard), stack (React TypeScript/Vite/Tailwind, Django/DRF/PostgreSQL, requested local ML libraries, optional OpenAI and MLflow), modular monolith. Application tracker remains stretch, full mock interview and coding execution later. Share scoring and evidence across core modules.

## Consequences

Single deployment with clear app/services boundaries reduces integration cost. Real extraction correction and fallback are required. Detailed design remains subject to Stage 2 review.

Related proposed decisions: [0002 data and scoring](0002-data-and-scoring.md), [0003 authentication and privacy](0003-auth-and-privacy.md), [0004 runtime and evaluation](0004-runtime-and-evaluation.md).
