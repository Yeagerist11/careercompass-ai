import json

import pytest

from ml.scoring.config import load_scoring_config


def test_approved_weights_total_100():
    config = load_scoring_config()
    assert config["weights"] == {"required": 55, "preferred": 15, "semantic": 20, "experience": 10}
    assert sum(config["weights"].values()) == 100


def test_invalid_total_rejected(tmp_path):
    config = load_scoring_config()
    config["weights"]["required"] = 54
    path = tmp_path / "weights.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match="totaling 100"):
        load_scoring_config(path)
