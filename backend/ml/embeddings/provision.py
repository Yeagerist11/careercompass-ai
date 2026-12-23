"""Explicit pinned, safetensors-only public model provisioning command."""

import urllib.request
from pathlib import Path

from .config import MODEL_FILES, MODEL_ID, MODEL_REVISION, model_path, valid_file, valid_model


def provision(root: Path):
    for name, digest in MODEL_FILES.items():
        destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        if valid_file(destination, digest):
            continue
        temporary = destination.with_suffix(destination.suffix + ".part")
        url = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/{name}"
        maximum = 100 * 1024 * 1024 if name == "model.safetensors" else 2 * 1024 * 1024
        received = 0
        with urllib.request.urlopen(url, timeout=30) as response, temporary.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                received += len(chunk)
                if received > maximum:
                    raise RuntimeError("Model file exceeded its allowed size.")
                output.write(chunk)
        if not valid_file(temporary, digest):
            raise RuntimeError(f"Model file checksum verification failed for {name}.")
        temporary.replace(destination)
        print(f"Downloaded {name}: {received} bytes", flush=True)
    if not valid_model(root):
        raise RuntimeError("Model SHA-256 verification failed.")
    print(f"Verified {MODEL_ID}@{MODEL_REVISION} SHA-256 for {len(MODEL_FILES)} files.")


if __name__ == "__main__":
    provision(model_path())
