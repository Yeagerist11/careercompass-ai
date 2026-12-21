import os
from pathlib import Path


def configure_tracking():
    """Initialize offline tracking only when explicitly requested by evaluation code."""
    import mlflow

    local_store = Path(__file__).resolve().parents[2] / "mlflow.db"
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI") or f"sqlite:///{local_store.as_posix()}")
    mlflow.set_experiment("careercompass-evaluation")
    return mlflow
