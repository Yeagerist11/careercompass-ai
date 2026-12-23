import os
from pathlib import Path

from corsheaders.defaults import default_headers
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BASE_DIR.parent
load_dotenv(PROJECT_DIR / ".env")


def env_list(name, default=""):
    return [value.strip() for value in os.getenv(name, default).split(",") if value.strip()]


def env_flag(name, default=False):
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes"}


def postgres_database(prefix=""):
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv(f"{prefix}POSTGRES_DB", "careercompass"),
        "USER": os.getenv(f"{prefix}POSTGRES_USER", "careercompass"),
        "PASSWORD": os.getenv(f"{prefix}POSTGRES_PASSWORD", ""),
        "HOST": os.getenv(f"{prefix}DATABASE_HOST", "127.0.0.1"),
        "PORT": os.getenv(f"{prefix}DATABASE_PORT", "5432"),
        "OPTIONS": {"connect_timeout": 3},
    }


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
JWT_SIGNING_KEY = os.getenv("JWT_SIGNING_KEY", "")
DEBUG = False
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = bool(CORS_ALLOWED_ORIGINS)
CORS_EXPOSE_HEADERS = ["ETag"]
CORS_ALLOW_HEADERS = (*default_headers, "if-match")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "apps.accounts",
    "apps.profiles",
    "apps.resumes",
    "apps.jobs",
    "apps.matching",
    "apps.skills",
    "apps.assessments",
    "apps.roadmaps",
    "apps.applications",
    "apps.analytics",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "config.api.PrivateApiCacheMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
DATABASES = {"default": postgres_database()}
AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Private uploads are deliberately not routed through Django's public media URL.
MEDIA_ROOT = PROJECT_DIR / os.getenv("PRIVATE_RESUME_ROOT", "private_resumes")
MEDIA_URL = "/private-media/"
FILE_UPLOAD_PERMISSIONS = 0o600
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o700
DATA_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
RESUME_MAX_BYTES = min(5 * 1024 * 1024, max(1, int(os.getenv("RESUME_MAX_BYTES", "5242880"))))
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
REFRESH_COOKIE_SECURE = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.SessionJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": "120/min",
        "register": "3/hour",
        "login_ip": "20/min",
        "login_account": "5/min",
        "refresh": "30/min",
        "refresh_session": "30/min",
        "sensitive": "5/min",
        "resume_upload": "10/hour",
        "resume_extract": "20/hour",
        "job_extract": "30/hour",
        "job_match": "30/hour",
    },
    "EXCEPTION_HANDLER": "config.api.structured_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "config.api.StandardPagination",
    "PAGE_SIZE": 20,
    "NUM_PROXIES": 0,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "CareerCompass API",
    "DESCRIPTION": "Phase 4.3 health, authentication, profiles, resume analysis and explainable job matching API.",
    "VERSION": "0.4.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "MatchingRequestModeEnum": [("auto", "auto"), ("baseline", "baseline")],
        "MatchingResultModeEnum": "apps.matching.models.MatchMode",
        "WorkplacePreferenceEnum": "apps.profiles.models.EmploymentPreference",
    },
}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"standard": {"format": "{levelname} {name}: {message}", "style": "{"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "standard"},
        "discard": {"class": "logging.NullHandler"},
    },
    "root": {"handlers": ["console"], "level": "WARNING"},
    # Default request logs can carry query strings and user-supplied paths.
    "loggers": {
        "django.server": {"handlers": ["discard"], "propagate": False},
        "django.request": {"handlers": ["discard"], "propagate": False},
    },
}
