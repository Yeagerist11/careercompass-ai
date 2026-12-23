"""Lazy, local-only CPU Sentence Transformer with bounded safe inputs."""

import json
import math
import os
from functools import lru_cache
from threading import RLock

from .config import MODEL_ID, MODEL_REVISION, model_path, valid_model

_lock = RLock()
MAX_CHUNKS = 20


def cosine_similarity(left, right):
    if not left or len(left) != len(right) or not all(math.isfinite(value) for value in (*left, *right)):
        raise ValueError("Invalid embedding vectors.")
    norm_left, norm_right = (
        math.sqrt(math.fsum(value * value for value in left)),
        math.sqrt(math.fsum(value * value for value in right)),
    )
    if not norm_left or not norm_right:
        raise ValueError("Zero embedding vector.")
    return max(0.0, min(1.0, math.fsum(a * b for a, b in zip(left, right, strict=True)) / norm_left / norm_right))


@lru_cache(maxsize=1)
def load_encoder():
    root = model_path()
    if os.getenv("SEMANTIC_ENABLED", "true").lower() in {"0", "false", "no"}:
        return None, "semantic_disabled"
    if not valid_model(root):
        return None, "model_unavailable_or_unverified"
    try:
        modules = json.loads((root / "modules.json").read_text(encoding="utf-8"))
        if not all(
            module.get("type")
            in {
                "sentence_transformers.models.Transformer",
                "sentence_transformers.models.Pooling",
                "sentence_transformers.models.Normalize",
            }
            for module in modules
        ):
            return None, "model_configuration_unverified"
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        import torch
        from sentence_transformers import SentenceTransformer

        torch.set_num_threads(2)
        model = SentenceTransformer(
            str(root),
            device="cpu",
            local_files_only=True,
            trust_remote_code=False,
            model_kwargs={"use_safetensors": True},
            token=False,
        )
        model.max_seq_length = 256
        return model, "available"
    except Exception:
        return None, "model_runtime_unavailable"


@lru_cache(maxsize=256)
def embed(phrases):
    if not phrases or len(phrases) > MAX_CHUNKS:
        raise ValueError("Empty or excessive safe projection.")
    model, reason = load_encoder()
    if model is None:
        raise RuntimeError(reason)
    # Each fixed-vocabulary phrase is far shorter than the model tokenizer limit.
    vectors = model.encode(list(phrases), batch_size=8, normalize_embeddings=True, show_progress_bar=False)
    mean = tuple(float(value) for value in vectors.mean(axis=0))
    if len(mean) != 384 or not all(math.isfinite(value) for value in mean) or not any(mean):
        raise ValueError("Invalid pooled embedding.")
    return mean


def semantic_similarity(candidate_phrases, job_phrases):
    if not candidate_phrases or not job_phrases:
        return None, "safe_projection_empty"
    if len(candidate_phrases) > MAX_CHUNKS or len(job_phrases) > MAX_CHUNKS:
        return None, "safe_projection_limit"
    with _lock:
        model, reason = load_encoder()
        if model is None:
            return None, reason
        try:
            return cosine_similarity(embed(candidate_phrases), embed(job_phrases)), "available"
        except Exception:
            return None, "semantic_inference_failed"


def model_identity():
    return {"model": MODEL_ID, "revision": MODEL_REVISION}
