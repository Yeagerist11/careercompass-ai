import json
from pathlib import Path

FACTORS = {"required", "preferred", "semantic", "experience"}


def load_scoring_config(path: Path | None = None) -> dict:
    """Read the approved factor percentages without starting an ML runtime."""
    config = json.loads((path or Path(__file__).with_name("weights.json")).read_text(encoding="utf-8"))
    weights = config.get("weights", {})
    if not isinstance(weights, dict) or set(weights) != FACTORS:
        raise ValueError("Scoring configuration must specify all four factors.")
    if any(type(weight) is not int or weight <= 0 for weight in weights.values()) or sum(weights.values()) != 100:
        raise ValueError("Scoring weights must be positive integer percentages totaling 100.")
    if not isinstance(config.get("version"), str) or not config["version"]:
        raise ValueError("A scoring configuration version is required.")
    return config
