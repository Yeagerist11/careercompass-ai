import os
from datetime import timedelta

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import ALLOWED_HOSTS, JWT_SIGNING_KEY, SECRET_KEY, SPECTACULAR_SETTINGS, env_flag, postgres_database

if len(SECRET_KEY) < 50 or len(JWT_SIGNING_KEY) < 50 or SECRET_KEY == JWT_SIGNING_KEY:
    raise ImproperlyConfigured("Production requires independent, strong Django and JWT signing keys.")
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS or not os.getenv("POSTGRES_PASSWORD"):
    raise ImproperlyConfigured("Production requires explicit allowed hosts and PostgreSQL credentials.")
if os.getenv("DATABASE_ENGINE", "postgresql") != "postgresql":
    raise ImproperlyConfigured("Production requires PostgreSQL.")

DEBUG = False
if env_flag("TRUST_HTTPS_PROXY"):
    # Only for a private upstream whose proxy overwrites this header.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    REST_FRAMEWORK = {**REST_FRAMEWORK, "NUM_PROXIES": 1}  # noqa: F405
DATABASES = {"default": postgres_database()}
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "careercompass_cache"}}
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_flag("HSTS_INCLUDE_SUBDOMAINS")
SECURE_HSTS_PRELOAD = env_flag("HSTS_PRELOAD")
if SECURE_HSTS_PRELOAD and not SECURE_HSTS_INCLUDE_SUBDOMAINS:
    raise ImproperlyConfigured("HSTS preload requires HTTPS on all subdomains and HSTS_INCLUDE_SUBDOMAINS=true.")
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=5),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "SIGNING_KEY": JWT_SIGNING_KEY,
    "ALGORITHM": "HS256",
    "ISSUER": "careercompass-api",
    "AUDIENCE": "careercompass-web",
}
SPECTACULAR_SETTINGS = {
    **SPECTACULAR_SETTINGS,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAdminUser"],
}
