"""Run both synthetic evaluations in a fresh, isolated SQLite database."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    backend = Path(__file__).resolve().parents[2]
    datasets = backend.parent / "experiments" / "datasets"
    output = backend.parent / ".cache" / "evaluation"
    output.mkdir(parents=True, exist_ok=True)
    matching = output / "matching-results.json"
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "config.settings.development",
        "DATABASE_ENGINE": "sqlite",
        "SEMANTIC_ENABLED": "true",
        "MLFLOW_DISABLE_TELEMETRY": "true",
    }

    def run(*args):
        subprocess.run([sys.executable, *args], cwd=backend, env=env, check=True)

    with tempfile.TemporaryDirectory(dir=output) as temp:
        env["SQLITE_DATABASE_PATH"] = str(Path(temp) / "evaluation.sqlite3")
        run("manage.py", "migrate", "--noinput", "--verbosity", "0")
        run(
            "-m",
            "ml.evaluation.resume_metrics",
            datasets / "synthetic-resumes-v1",
            "--output",
            output / "resume-results.json",
        )
        run(
            "-m",
            "ml.evaluation.job_matching_metrics",
            datasets / "synthetic-job-matching-v1" / "fixtures.json",
            "--output",
            matching,
            "--track",
        )

    result = json.loads(matching.read_text(encoding="utf-8"))
    if result["encoder_status"] != "available" or any(s["fallback_query_count"] for s in result["splits"].values()):
        raise SystemExit("Full evaluation requires the verified MiniLM encoder and no fallback queries.")
    tracking = result["tracking"]
    expected = {(split, mode) for split in result["splits"] for mode in ("baseline", "hybrid")}
    runs = tracking.get("runs", [])
    if (
        tracking["status"] != "recorded"
        or len(runs) != len(expected)
        or {(r["split"], r["approach"]) for r in runs} != expected
    ):
        raise SystemExit("MLflow did not record every split and mode.")

    from mlflow import MlflowClient

    client = MlflowClient(tracking_uri=f"sqlite:///{(backend / 'mlflow.db').as_posix()}")
    for run_info in runs:
        run_id = run_info["run_id"]
        recorded = client.get_run(run_id)
        metrics = result["splits"][run_info["split"]][run_info["approach"]]["metrics"]
        if recorded.info.status != "FINISHED" or any(
            recorded.data.metrics.get(key) != value for key, value in metrics.items() if value is not None
        ):
            raise SystemExit("MLflow verification failed.")
    print(f"Verified {len(runs)} finished MLflow runs.")


if __name__ == "__main__":
    main()
