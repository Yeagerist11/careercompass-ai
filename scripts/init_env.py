"""Create an ignored local environment file without displaying its secrets."""

import argparse
import secrets
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqlite", action="store_true", help="Opt into temporary local SQLite development.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    replacements = {name: secrets.token_urlsafe(64) for name in (
        "DJANGO_SECRET_KEY", "JWT_SIGNING_KEY", "POSTGRES_PASSWORD", "TEST_POSTGRES_PASSWORD"
    )}
    if args.sqlite:
        replacements["DATABASE_ENGINE"] = "sqlite"
    lines = []
    for line in (root / ".env.example").read_text(encoding="utf-8").splitlines():
        name, separator, _ = line.partition("=")
        lines.append(f"{name}={replacements[name]}" if separator and name in replacements else line)
    try:
        with (root / ".env").open("x", encoding="utf-8") as env_file:
            env_file.write("\n".join(lines) + "\n")
    except FileExistsError:
        print("Existing .env preserved. Edit it locally to change database settings.")
    else:
        print("Created local .env with generated keys. No secrets displayed.")


if __name__ == "__main__":
    main()
