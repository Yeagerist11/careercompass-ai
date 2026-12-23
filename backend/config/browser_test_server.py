"""Run the browser suite against a dedicated synthetic SQLite database."""

import os
from pathlib import Path

from django.conf import settings
from django.core.management import execute_from_command_line


def main():
    database = Path(os.getenv("SQLITE_DATABASE_PATH", ""))
    if os.getenv("DATABASE_ENGINE") != "sqlite" or not database.name.startswith(
        ("phase41-e2e-", "phase42-e2e-", "phase43-e2e-")
    ):
        raise RuntimeError("Browser tests require an isolated phase-specific SQLite database.")
    os.environ["PRIVATE_RESUME_ROOT"] = f"private_resumes/{database.stem}"
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
    # Four independent synthetic journeys register from one loopback IP. The
    # production registration limit remains covered by the isolated API tests.
    settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["register"] = "20/hour"
    execute_from_command_line(["manage.py", "migrate", "--noinput"])
    execute_from_command_line(["manage.py", "runserver", "127.0.0.1:8001", "--noreload"])


if __name__ == "__main__":
    main()
