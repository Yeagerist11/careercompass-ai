import os
from datetime import timedelta

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

from .base import *  # noqa: F403
from .base import BASE_DIR, JWT_SIGNING_KEY, SECRET_KEY, env_flag, env_list, postgres_database

DEBUG = env_flag("DJANGO_DEBUG", True)
REFRESH_COOKIE_SECURE = False  # Loopback HTTP development only.
SECRET_KEY = SECRET_KEY or get_random_secret_key()
JWT_SIGNING_KEY = JWT_SIGNING_KEY or get_random_secret_key()
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=5),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "SIGNING_KEY": JWT_SIGNING_KEY,
    "ALGORITHM": "HS256",
    "ISSUER": "careercompass-api",
    "AUDIENCE": "careercompass-web",
}
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
CORS_ALLOW_CREDENTIALS = bool(CORS_ALLOWED_ORIGINS)
engine = os.getenv("DATABASE_ENGINE", "postgresql")
if engine == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.getenv("SQLITE_DATABASE_PATH", str(BASE_DIR / "development.sqlite3")),
        }
    }
elif engine == "postgresql":
    DATABASES = {"default": postgres_database()}
else:
    raise ImproperlyConfigured("DATABASE_ENGINE must be postgresql or sqlite in development.")
