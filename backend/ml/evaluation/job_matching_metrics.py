"""Reproducible evaluation on committed fictional fixtures, without real profile data."""

import argparse
import importlib.metadata
import json
import math
import os
import platform
import statistics
import time
from datetime import date
from pathlib import Path

import django

from ml.embeddings.config import MODEL_ID, MODEL_REVISION, MODEL_SHA256
from ml.embeddings.encoder import load_encoder
from ml.matching.representation import Candidate, Evidence, Job, Requirement, Work
from ml.preprocessing.jobs import analyze_job
from ml.scoring.config import load_scoring_config
from ml.scoring.engine import SCORER_VERSION, TAXONOMY_VERSION, score_match

KS = (1, 3, 5)


def parse_date(value):
    return date.fromisoformat(value) if value else None


def candidate_from_fixture(data, catalog):
    return Candidate(
        evidence=tuple(
            Evidence(str(catalog[slug]["id"]), 0.5 if source == "resume_draft" else 0.75, (source,))
            for slug, source in data["skills"].items()
        ),
        work=tuple(
            Work(
                row["title"],
                row["description"],
                parse_date(row.get("start")),
                parse_date(row.get("end")),
                row.get("current", False),
            )
            for row in data["work"]
        ),
        experience_known=data["experience_known"],
        summary=data["summary"],
        projects=tuple(data["projects"]),
    )


def job_from_fixture(data, catalog):
    return Job(
        tuple(
            Requirement(str(catalog[slug]["id"]), catalog[slug]["name"], priority)
            for priority in ("required", "preferred")
            for slug in data[priority]
        ),
        data["minimum_months"],
        data["context"],
        data["responsibilities"],
    )


def extraction_metrics(jobs, taxonomy):
    by_id = {str(row["id"]): row["slug"] for row in taxonomy}
    results = []
    for row in jobs:
        expected = {(slug, priority) for priority in ("required", "preferred", "unspecified") for slug in row[priority]}
        actual = {
            (by_id[item["skill_id"]], item["priority"]) for item in analyze_job(row["body"], taxonomy)["requirements"]
        }
        results.append(
            {
                "job_id": row["id"],
                "expected": sorted(expected),
                "predicted": sorted(actual),
                "tp": len(expected & actual),
                "fp": len(actual - expected),
                "fn": len(expected - actual),
            }
        )
    tp, fp, fn = (sum(row[key] for row in results) for key in ("tp", "fp", "fn"))
    precision, recall = tp / (tp + fp) if tp + fp else 0, tp / (tp + fn) if tp + fn else 0
    return {
        "jobs": len(jobs),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0,
        "per_job": results,
    }


def ranking_metrics(ranked, labels):
    relevant = sum(grade >= 2 for grade in labels.values())
    values = {}
    for k in KS:
        k_actual = min(k, len(ranked))
        retrieved = [labels[item] for item in ranked[:k_actual]]
        hit = sum(grade >= 2 for grade in retrieved)
        dcg = sum((2**grade - 1) / math.log2(index + 2) for index, grade in enumerate(retrieved))
        ideal = sorted(labels.values(), reverse=True)[:k_actual]
        idcg = sum((2**grade - 1) / math.log2(index + 2) for index, grade in enumerate(ideal))
        values[f"precision_at_{k}"] = hit / k_actual if k_actual else None
        values[f"recall_at_{k}"] = hit / relevant if relevant else None
        values[f"ndcg_at_{k}"] = dcg / idcg if relevant and idcg else None
    return values


def aggregate(queries, approach):
    valid = [query for query in queries if query.get(approach)]
    keys = [f"{metric}_at_{k}" for k in KS for metric in ("precision", "recall", "ndcg")]
    return {
        "queries": len(valid),
        "metrics": {
            key: statistics.mean(values)
            if (
                values := [
                    query[approach]["metrics"][key] for query in valid if query[approach]["metrics"][key] is not None
                ]
            )
            else None
            for key in keys
        },
        "eligible_counts": {key: sum(query[approach]["metrics"][key] is not None for query in valid) for key in keys},
    }


def evaluate(dataset, taxonomy, *, include_semantic=True):
    from apps.matching.services import compute_semantic

    catalog = {row["slug"]: row for row in taxonomy}
    as_of = date.fromisoformat(dataset["as_of_month"])
    start = time.perf_counter()
    _, load_reason = load_encoder() if include_semantic else (None, "evaluation_baseline_only")
    load_seconds = time.perf_counter() - start
    config = load_scoring_config()
    splits = {}
    for split in dataset["splits"]:
        jobs = {data["id"]: (data, job_from_fixture(data, catalog)) for data in split["jobs"]}
        queries, baseline_times, hybrid_times = [], [], []
        for data in split["candidates"]:
            candidate = candidate_from_fixture(data, catalog)
            base, hybrid, unavailable = [], [], []
            for job_id, (raw, job) in jobs.items():
                started = time.perf_counter()
                base_score = score_match(candidate, job, as_of, taxonomy)
                baseline_times.append(time.perf_counter() - started)
                base.append({"job_id": job_id, "score": float(base_score["score"]), "title": raw["title"]})
                if include_semantic and load_reason == "available":
                    started = time.perf_counter()
                    value, reason, left, right = compute_semantic(candidate, job, taxonomy)
                    if value is None:
                        unavailable.append({"job_id": job_id, "reason": reason})
                    else:
                        result = score_match(candidate, job, as_of, taxonomy, value, reason)
                        hybrid.append(
                            {
                                "job_id": job_id,
                                "score": float(result["score"]),
                                "title": raw["title"],
                                "semantic_factor": value,
                                "candidate_phrases": left,
                                "job_phrases": right,
                            }
                        )
                    hybrid_times.append(time.perf_counter() - started)
                else:
                    unavailable.append({"job_id": job_id, "reason": load_reason})
            base.sort(key=lambda row: (-row["score"], row["title"].casefold(), row["job_id"]))
            query = {
                "candidate_id": data["id"],
                "relevance": data["grades"],
                "rationale": data["rationale"],
                "baseline": {
                    "ranking": base,
                    "metrics": ranking_metrics([row["job_id"] for row in base], data["grades"]),
                },
                "hybrid": None,
                "fallback_reasons": unavailable,
            }
            if not unavailable and len(hybrid) == len(jobs):
                hybrid.sort(key=lambda row: (-row["score"], row["title"].casefold(), row["job_id"]))
                query["hybrid"] = {
                    "ranking": hybrid,
                    "metrics": ranking_metrics([row["job_id"] for row in hybrid], data["grades"]),
                }
            queries.append(query)
        comparable = [query for query in queries if query["hybrid"]]
        splits[split["name"]] = {
            "candidates": len(queries),
            "jobs": len(jobs),
            "pairs": len(queries) * len(jobs),
            "no_relevant_queries": sum(
                not any(grade >= 2 for grade in query["relevance"].values()) for query in queries
            ),
            "skill_classification": extraction_metrics(split["jobs"], taxonomy),
            "baseline": aggregate(queries, "baseline"),
            "baseline_comparable": aggregate(comparable, "baseline"),
            "hybrid": aggregate(comparable, "hybrid"),
            "fallback_query_count": len(queries) - len(comparable),
            "baseline_mean_pair_ms": statistics.mean(baseline_times) * 1000,
            "hybrid_mean_pair_ms": statistics.mean(hybrid_times) * 1000 if hybrid_times else None,
            "per_query": queries,
        }
    versions = {}
    for name in ("sentence-transformers", "torch", "transformers", "numpy", "mlflow"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return {
        "dataset_version": dataset["version"],
        "as_of_month": str(as_of),
        "scoring": config,
        "scorer_version": SCORER_VERSION,
        "taxonomy_version": TAXONOMY_VERSION,
        "taxonomy_size": len(taxonomy),
        "model": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "model_sha256": MODEL_SHA256,
        "encoder_status": load_reason,
        "cold_load_seconds": load_seconds,
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.system(),
            "cpu_count": os.cpu_count(),
            "device": "cpu",
            "torch_threads": 2,
            "versions": versions,
        },
        "splits": splits,
        "tracking": {"status": "not_requested"},
    }


def track(result, output, dataset_path):
    from ml.tracking.config import configure_tracking

    os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
    os.environ.setdefault("MLFLOW_ENABLE_SYSTEM_METRICS_LOGGING", "false")
    mlflow = configure_tracking("careercompass-phase43-job-matching-v1", local_only=True)
    ids = []
    for split, data in result["splits"].items():
        for approach in ("baseline", "hybrid"):
            if not data[approach]["queries"]:
                continue
            with mlflow.start_run(run_name=f"{split}-{approach}") as run:
                mlflow.log_params(
                    {
                        "approach": approach,
                        "split": split,
                        "dataset_version": result["dataset_version"],
                        "scorer_version": result["scorer_version"],
                        "taxonomy_version": result["taxonomy_version"],
                        "model": result["model"] if approach == "hybrid" else "deterministic-rule-based",
                        "model_revision": result["model_revision"] if approach == "hybrid" else "none",
                        "device": "cpu",
                        "torch_threads": 2,
                        "as_of_month": result["as_of_month"],
                        **{f"weight_{k}": v for k, v in result["scoring"]["weights"].items()},
                    }
                )
                mlflow.log_metrics(
                    {key: value for key, value in data[approach]["metrics"].items() if value is not None}
                )
                mlflow.log_metrics(
                    {
                        "queries": data[approach]["queries"],
                        "job_pool": data["jobs"],
                        "skill_extraction_precision": data["skill_classification"]["precision"],
                        "skill_extraction_recall": data["skill_classification"]["recall"],
                        "skill_extraction_f1": data["skill_classification"]["f1"],
                        "mean_pair_ms": data[f"{approach}_mean_pair_ms"] or 0,
                    }
                )
                mlflow.log_artifact(str(output))
                mlflow.log_artifact(str(dataset_path))
                ids.append(
                    {
                        "split": split,
                        "approach": approach,
                        "run_id": run.info.run_id,
                        "experiment_id": run.info.experiment_id,
                    }
                )
    return {"status": "recorded", "experiment": "careercompass-phase43-job-matching-v1", "runs": ids}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--track", action="store_true")
    args = parser.parse_args()
    django.setup()
    from apps.jobs.services import taxonomy

    result = evaluate(json.loads(args.dataset.read_text(encoding="utf-8")), taxonomy())
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.track:
        try:
            result["tracking"] = track(result, args.output, args.dataset)
        except Exception as error:
            result["tracking"] = {"status": "unavailable", "error_type": type(error).__name__}
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "encoder": result["encoder_status"],
                "cold_load_seconds": result["cold_load_seconds"],
                "splits": {
                    name: {
                        key: value
                        for key, value in data.items()
                        if key
                        in {
                            "candidates",
                            "jobs",
                            "pairs",
                            "baseline",
                            "baseline_comparable",
                            "hybrid",
                            "fallback_query_count",
                            "baseline_mean_pair_ms",
                            "hybrid_mean_pair_ms",
                        }
                    }
                    for name, data in result["splits"].items()
                },
                "tracking": result["tracking"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
