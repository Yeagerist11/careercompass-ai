"""Run with manage.py shell or DJANGO_SETTINGS_MODULE configured. No private data."""

import argparse
import json
from pathlib import Path

import django

from ml.preprocessing.documents import DOCX_TYPE, PDF_TYPE, extract_document
from ml.preprocessing.resume import VERSION, analyze


def evaluate(root, taxonomy):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    slug_by_id = {str(item["id"]): item["slug"] for item in taxonomy}
    rows = []
    for entry in manifest:
        path = root / entry["file"]
        text, warnings = extract_document(path, PDF_TYPE if path.suffix == ".pdf" else DOCX_TYPE)
        actual = {slug_by_id[item["skill_id"]] for item in analyze(text, taxonomy, warnings)["skills"]}
        expected = set(entry["skills"])
        rows.append(
            {
                "file": entry["file"],
                "split": entry["split"],
                "expected": sorted(expected),
                "extracted": sorted(actual),
                "true_positive": len(actual & expected),
                "false_positive": len(actual - expected),
                "false_negative": len(expected - actual),
            }
        )
    splits = {}
    for split in sorted({row["split"] for row in rows}):
        data = [row for row in rows if row["split"] == split]
        tp, fp, fn = (sum(row[key] for row in data) for key in ("true_positive", "false_positive", "false_negative"))
        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0
        splits[split] = {
            "documents": len(data),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": precision,
            "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0,
        }
    return {
        "methodology": VERSION,
        "dataset": "synthetic-resumes-v1",
        "taxonomy_size": len(taxonomy),
        "splits": splits,
        "documents": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    django.setup()
    from apps.resumes.services import taxonomy

    result = evaluate(args.dataset, taxonomy())
    body = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(body, encoding="utf-8")
    print(body)


if __name__ == "__main__":
    main()
