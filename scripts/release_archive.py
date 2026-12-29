"""Package only committed source and sanitized evidence, never the working directory."""

import hashlib
import subprocess
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "careercompass-ai/"


def main():
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    output = ROOT / ".cache" / "release"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"careercompass-ai-{revision[:12]}.zip"
    temporary = archive.with_suffix(".tmp")
    subprocess.run(
        [
            "git",
            "archive",
            "--format=zip",
            f"--prefix={PREFIX}",
            f"--output={temporary}",
            revision,
        ],
        cwd=ROOT,
        check=True,
    )
    with ZipFile(temporary) as package:
        if package.comment.decode() != revision or package.testzip() is not None:
            raise SystemExit("Archive revision or integrity mismatch.")
        required = [
            "README.md",
            "scripts/init_env.py",
            "backend/requirements/runtime.txt",
            "frontend/package-lock.json",
            "docs/evidence/08-automate/evidence-pack.md",
        ]
        if any(PREFIX + name not in package.namelist() for name in required):
            raise SystemExit("Required release files are missing.")
        for name in package.namelist():
            path = Path(name)
            if (
                path.name.startswith(".env")
                and path.name not in {".env.example", ".env.production.example"}
                or path.suffix
                in {".db", ".sqlite3", ".sqlite", ".key", ".pem", ".safetensors"}
                or set(path.parts)
                & {
                    "private_resumes",
                    "node_modules",
                    "model_cache",
                    ".venv",
                    ".cache",
                    "mlruns",
                }
            ):
                raise SystemExit("Private or generated files detected in release.")
    temporary.replace(archive)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    archive.with_suffix(".zip.sha256").write_text(
        f"{digest}  {archive.name}\n", encoding="ascii"
    )
    print(archive.name, digest)


if __name__ == "__main__":
    main()
