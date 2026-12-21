# ADR 0004 — Runtime and reproducible evaluation

**Status** — Proposed in Stage 2, pending owner approval.

## Decision proposed

Retain installed Node 26 LTS major subject to compatible packages and patch checks, use Django 5.2 LTS and PostgreSQL 17, patched Python 3.12 Linux container, Windows Docker/WSL development path. Select exact pins through approved Stage 3 resolution. Use local MiniLM embeddings as default evaluation candidate, compare to deterministic baseline and optionally MPNet. Primary synthetic authored evaluation with held-out role/template groups, optional licensed public data and MLflow tracking only offline.

## Rationale and consequences

Runtime families align with official support, but their specific package combination needs actual smoke checks. Windows Docker/WSL and model resource needs are open. Small manually reviewed fixtures allow measured and explainable comparisons with limited generalization. See [deployment](../deployment.md), [ML design](../ml-design.md) and [dataset strategy](../dataset-strategy.md).
