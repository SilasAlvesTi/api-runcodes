import os
from pathlib import Path

from corsheaders.defaults import default_headers


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "local-dev-secret-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "corsheaders",
    "rest_framework",
    "core",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "runcodes_api.urls"
TEMPLATES = []
WSGI_APPLICATION = "runcodes_api.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("RUNCODES_DB_DATABASE", "runcodes"),
        "USER": os.environ.get("RUNCODES_DB_USERNAME", "runcodes"),
        "PASSWORD": os.environ.get("RUNCODES_DB_PASSWORD", "asdasd33"),
        "HOST": os.environ.get("RUNCODES_DB_HOST", "database"),
        "PORT": os.environ.get("RUNCODES_DB_PORT", "5432"),
        "OPTIONS": {
            "options": "-c search_path={}".format(os.environ.get("RUNCODES_DB_SCHEMA", "public"))
        },
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
LANGUAGE_CODE = "pt-br"
TIME_ZONE = os.environ.get("TZ", "America/Sao_Paulo")
USE_I18N = True
USE_TZ = False

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["core.auth.HasApiKey", "core.auth.HasTeacherToken"],
    "DEFAULT_THROTTLE_CLASSES": ["core.throttles.ClientRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {
        "client": os.environ.get("RUNCODES_RATE_LIMIT_CLIENT", "120/min"),
        "submissions": os.environ.get("RUNCODES_RATE_LIMIT_SUBMISSIONS", "20/min"),
    },
    "EXCEPTION_HANDLER": "core.exceptions.api_exception_handler",
    "UNAUTHENTICATED_USER": None,
}

CORS_ALLOW_ALL_ORIGINS = os.environ.get("CORS_ALLOW_ALL_ORIGINS", "1") == "1"
CORS_ALLOW_HEADERS = list(default_headers) + [
    "x-api-key",
    "x-teacher-token",
]

RUNCODES_S3_ENDPOINT = os.environ.get("RUNCODES_S3_ENDPOINT", "http://seaweed:8333")
RUNCODES_S3_REGION = os.environ.get("RUNCODES_S3_REGION", "sa-east-1")
RUNCODES_S3_CREDENTIALS_KEY = os.environ.get("RUNCODES_S3_CREDENTIALS_KEY", "test_key")
RUNCODES_S3_CREDENTIALS_SECRET = os.environ.get("RUNCODES_S3_CREDENTIALS_SECRET", "test_secret")
RUNCODES_S3_BUCKET_PREFIX = os.environ.get("RUNCODES_S3_BUCKET_PREFIX", "runcodes")
RUNCODES_OUTPUT_ZIP_MAX_BYTES = int(os.environ.get("RUNCODES_OUTPUT_ZIP_MAX_BYTES", 50 * 1024 * 1024))
RUNCODES_OUTPUT_MAX_BYTES = int(os.environ.get("RUNCODES_OUTPUT_MAX_BYTES", 2 * 1024 * 1024))

RUNCODES_COMMIT_STATUS_IN_QUEUE = 0
RUNCODES_COMMIT_STATUS_ERROR = 6
RUNCODES_COMMIT_STATUS_WAITING_MANUAL_FEEDBACK = 7
