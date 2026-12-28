"""Shared deterministic compatibility scorer. No ORM, API, or identity fields."""

import math
from decimal import ROUND_HALF_UP, Decimal

from ml.matching.representation import canonical_requirements, experience_alignment, merge_evidence
from ml.scoring.config import load_scoring_config

SCORER_VERSION = "compatibility-v1"
TAXONOMY_VERSION = "phase-4.3-v1"
REQUIRED_GAP_LIMITATION = "Some required skills have missing or partial recorded evidence."


def weighted_factors(values, reasons, weights):
    denominator = sum(weights[key] for key, value in values.items() if value is not None)
    factors = [
        {
            "key": key,
            "value": value,
            "base_weight": weights[key] / 100,
            "active_weight": weights[key] / denominator if value is not None else 0,
            "contribution": 100 * weights[key] * value / denominator if value is not None else 0,
            "reason_code": reasons[key],
        }
        for key, value in values.items()
    ]
    score = Decimal(str(max(0, min(100, math.fsum(item["contribution"] for item in factors))))).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )
    return score, factors


def gap_status(strength):
    return "missing" if strength == 0 else "partial" if strength < 0.75 else "matched"


def skill_coverage(gaps):
    groups = {"required": [], "preferred": []}
    for row in gaps:
        groups[row["priority"]].append(row["strength"])
    return {key: math.fsum(items) / len(items) if items else None for key, items in groups.items()}


def simulate(gaps, factors, improvements):
    """Recompute all coverage from a copy, keeping the original non-skill factors fixed."""
    rows = []
    for original in gaps:
        row = original.copy()
        strength = improvements.get(row["skill_id"], 0)
        if strength > row["strength"]:
            row.update(
                strength=strength,
                status=gap_status(strength),
                evidence_types=[*row["evidence_types"], "hypothetical"],
                reason_code="hypothetical_evidence",
            )
        rows.append(row)
    values = {f["key"]: f["value"] for f in factors}
    values.update(skill_coverage(rows))
    reasons = {f["key"]: f["reason_code"] for f in factors}
    weights = {f["key"]: round(f["base_weight"] * 100) for f in factors}
    score, updated = weighted_factors(values, reasons, weights)
    return score, updated, rows


def score_match(
    candidate, job, as_of_month, taxonomy, semantic_value=None, semantic_reason="baseline_requested", config=None
):
    config = config or load_scoring_config()
    weights = config["weights"]
    if (
        set(weights) != {"required", "preferred", "semantic", "experience"}
        or any(type(x) is not int or x <= 0 for x in weights.values())
        or sum(weights.values()) != 100
    ):
        raise ValueError("Invalid scoring weights.")
    requirements = canonical_requirements(job.requirements)
    if not requirements:
        raise ValueError("Confirm at least one job skill before matching.")
    if any(not math.isfinite(item.strength) or not 0 <= item.strength <= 1 for item in candidate.evidence):
        raise ValueError("Invalid evidence strength.")
    if job.minimum_months is not None and (type(job.minimum_months) is not int or not 0 <= job.minimum_months <= 600):
        raise ValueError("Invalid minimum experience requirement.")
    evidence = merge_evidence(candidate.evidence)
    gaps = []
    for requirement in requirements:
        found = evidence.get(requirement.skill_id)
        strength = found.strength if found else 0.0
        status = gap_status(strength)
        gaps.append(
            {
                "skill_id": requirement.skill_id,
                "name": requirement.name,
                "priority": requirement.priority,
                "status": status,
                "strength": strength,
                "evidence_types": list(found.sources) if found else [],
                "reason_code": "no_evidence"
                if not strength
                else "limited_evidence"
                if status == "partial"
                else "reported_or_demonstrated_evidence",
            }
        )
    experience = experience_alignment(candidate, job, as_of_month, taxonomy)
    if semantic_value is not None and (not math.isfinite(semantic_value) or not 0 <= semantic_value <= 1):
        semantic_value, semantic_reason = None, "semantic_invalid_vector"
    values = skill_coverage(gaps)
    values.update(semantic=semantic_value, experience=experience["value"])
    reasons = {
        "required": "distinct_required_evidence" if values["required"] is not None else "no_required_skills",
        "preferred": "distinct_preferred_evidence" if values["preferred"] is not None else "no_preferred_skills",
        "semantic": semantic_reason,
        "experience": experience["reason"],
    }
    score, factors = weighted_factors(values, reasons, weights)
    limitations = [
        "Compatibility reflects recorded evidence; it is not a hiring probability.",
        "Education, certification text, location and employment preferences are informational.",
        "Assessment evidence covers only the tested topics and does not certify professional competence.",
    ]
    if semantic_value is None:
        limitations.append(
            f"Semantic factor unavailable in baseline mode ({semantic_reason}); remaining weights are normalized."
        )
    if experience["incomplete"]:
        limitations.append(
            "Relevant experience is incomplete or unknown; only supported recorded months receive credit."
        )
    if any(row["status"] != "matched" and row["priority"] == "required" for row in gaps):
        limitations.append(REQUIRED_GAP_LIMITATION)
    gaps.sort(
        key=lambda item: (item["priority"] != "required", item["strength"], item["name"].casefold(), item["skill_id"])
    )
    return {
        "score": score,
        "mode": "semantic" if semantic_value is not None else "baseline",
        "factors": factors,
        "gaps": gaps,
        "experience": experience,
        "limitations": limitations,
        "semantic_reason": semantic_reason,
        "config_version": config["version"],
        "taxonomy_version": TAXONOMY_VERSION,
    }
