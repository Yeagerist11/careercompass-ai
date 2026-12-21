# Offline evaluation foundation

The approved scoring percentages are versioned in [backend/ml/scoring/weights.json](../backend/ml/scoring/weights.json). The optional Python dependencies in [backend/requirements/ml.txt](../backend/requirements/ml.txt) have published Python 3.12-compatible direct pins. Resolve and install their transitive dependencies in a separate evaluation environment when preparing Stage 4/5 work.

The MLflow helper in [backend/ml/tracking/config.py](../backend/ml/tracking/config.py) initializes an offline experiment only when explicitly invoked. With no configured URI, it uses a local ignored SQLite tracking database under backend. No models or datasets were downloaded and no experiment runs or metrics have been produced during setup.

Use the approved [dataset strategy](../docs/dataset-strategy.md) and the source/measurement requirements in [ML design](../docs/ml-design.md) before creating actual evaluation fixtures. Do not place private resume content or unauthorized datasets here.
