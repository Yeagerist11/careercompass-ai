import os
from datetime import timedelta

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

from .base import *  # noqa: F403
from .base import postgres_database

DEBUG = False
REFRESH_COOKIE_SECURE = False
SECRET_KEY = get_random_secret_key()
SIMPLE_JWT = {"SIGNING_KEY": get_random_secret_key(), "ACCESS_TOKEN_LIFETIME": timedelta(minutes=5)}
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
engine = os.getenv("TEST_DATABASE_ENGINE", "sqlite")
if engine == "postgresql":
    test_connection = postgres_database("TEST_")
    test_db_name = os.getenv("TEST_POSTGRES_DB", "careercompass_test")
    if not test_db_name.endswith("_test") or test_db_name == os.getenv("POSTGRES_DB", "careercompass"):
        raise ImproperlyConfigured("TEST_POSTGRES_DB must be an isolated database ending in _test.")
    test_connection["NAME"] = test_db_name
    test_connection["TEST"] = {"NAME": f"test_{test_db_name}"}
    DATABASES = {"default": test_connection}
elif engine == "sqlite":
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
else:
    raise ImproperlyConfigured("Unsupported test database engine.")
