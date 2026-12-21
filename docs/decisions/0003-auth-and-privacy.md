# ADR 0003 — Session and privacy boundaries

**Status** — Proposed in Stage 2, pending owner approval.

## Decision proposed

Same-origin browser/API, short-lived in-memory JWT access and HttpOnly rotating refresh cookie with CSRF; session authority stored in PostgreSQL. Private resume volume, bounded subprocess parsing, owner-scoped reads and retryable deletion. Optional provider disabled by default, user consent and owner configuration required. Keep raw customer data out of experiments and evidence.

## Rationale and consequences

One origin simplifies CORS and explicit session revocation protects privacy after logout. Refresh rotation needs concurrency coordination and integration checks. Private storage and resource constraints require real container validation, and retention/restore suppression must be approved before deployment. See [security](../security.md) and [API design](../api-design.md).
