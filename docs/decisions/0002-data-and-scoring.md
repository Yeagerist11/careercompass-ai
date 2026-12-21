# ADR 0002 — Versioned data, evidence and shared scorer

**Status** — Accepted by owner with Stage 2 approval, 21 December 2026. Stage 3 records the approved weights and validates their total. Remaining model/scorer implementation is planned.

## Decision proposed

Use relational PostgreSQL tables and bounded JSONB match snapshots. Provenance rows identify independent claims, resume drafts/confirmed entries and assessment attempts. Match and gap explanations are immutable by input revisions and configuration. Simulation overlays hypothetical evidence only in memory. Compute normalized 55/15/20/10 required/preferred/semantic/experience weights with unavailable-factor handling, and integrate demonstrated knowledge into skill strength rather than a separate correlated factor. Baseline excludes semantic and renormalizes; compare common modes. No persisted private embedding vectors.

## Rationale and consequences

This supports reproducibility, data deletion and consistent simulation. Semantic inference costs and uncertain evidence weights require evaluation. Scores from different modes have distinct scales. The user reviews uncertain extractions, and current results are invalidated when data changes. Stage 5 compares approaches and records actual findings. See [scoring design](../scoring-design.md) and [database design](../database-design.md).
