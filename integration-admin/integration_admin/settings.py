import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
FORCE_SCRIPT_NAME = "/runcodes/admin-integracoes"

SECRET_KEY = os.environ.get("DASHBOARD_SECRET_KEY", "local-dashboard-secret-key")
DEBUG = os.environ.get("DASHBOARD_DEBUG", "1") == "1"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DASHBOARD_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0,integration-admin").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "integrations",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "integration_admin.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    }
]
WSGI_APPLICATION = "integration_admin.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("RUNCODES_DB_DATABASE", "runcodes"),
        "USER": os.environ.get("RUNCODES_DB_USERNAME", "runcodes"),
        "PASSWORD": os.environ.get("RUNCODES_DB_PASSWORD", "asdasd33"),
        "HOST": os.environ.get("RUNCODES_DB_HOST", "database"),
        "PORT": os.environ.get("RUNCODES_DB_PORT", "5432"),
        "OPTIONS": {"options": "-c search_path={}".format(os.environ.get("RUNCODES_DB_SCHEMA", "public"))},
    }
}

AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = "pt-br"
TIME_ZONE = os.environ.get("TZ", "America/Sao_Paulo")
USE_I18N = True
USE_TZ = False
#STATIC_URL = "static/"
STATIC_URL = "/runcodes/admin-integracoes/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATICFILES_STORAGE = (
    "whitenoise.storage.CompressedManifestStaticFilesStorage"
)
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "login"

DASHBOARD_ADMIN_USERNAME = os.environ.get("DASHBOARD_ADMIN_USERNAME", "admin")
DASHBOARD_ADMIN_PASSWORD = os.environ.get("DASHBOARD_ADMIN_PASSWORD", "Admin123!")


CSRF_TRUSTED_ORIGINS = [
    "https://nupreds.ifce.edu.br",
]

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

SESSION_COOKIE_PATH = "/runcodes/admin-integracoes/"
CSRF_COOKIE_PATH = "/runcodes/admin-integracoes/"

SECURE_CONTENT_TYPE_NOSNIFF = True

