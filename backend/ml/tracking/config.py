import os
from pathlib import Path


def configure_tracking(experiment_name="careercompass-evaluation", *, local_only=False):
    """Initialize offline tracking only when explicitly requested by evaluation code."""
    import mlflow

    local_store = Path(__file__).resolve().parents[2] / "mlflow.db"
    uri = f"sqlite:///{local_store.as_posix()}"
    mlflow.set_tracking_uri(uri if local_only else os.getenv("MLFLOW_TRACKING_URI") or uri)
    if local_only:
        if mlflow.get_experiment_by_name(experiment_name) is None:
            artifacts = Path(__file__).resolve().parents[3] / "mlartifacts" / experiment_name
            mlflow.create_experiment(experiment_name, artifact_location=artifacts.as_uri())
    mlflow.set_experiment(experiment_name)
    return mlflow
