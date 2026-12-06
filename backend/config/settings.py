import os
from decimal import Decimal
from celery.schedules import crontab

env = os.environ.get
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-insecure-key")
DEBUG = env("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "*" if DEBUG else "").split(",") if h.strip()]

if not DEBUG:
    # Production must not start on development defaults.
    from django.core.exceptions import ImproperlyConfigured
    _bad = [name for name, bad in (
        ("DJANGO_SECRET_KEY", SECRET_KEY in ("dev-insecure-key", "change-me")),
        ("DJANGO_ALLOWED_HOSTS", not ALLOWED_HOSTS),
        ("KEYCLOAK_ADMIN_CLIENT_SECRET", env("KEYCLOAK_ADMIN_CLIENT_SECRET", "lms-backend-secret") == "lms-backend-secret"),
    ) if bad]
    if _bad:
        raise ImproperlyConfigured(f"Set these before running with DJANGO_DEBUG=0: {', '.join(_bad)}")
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # TLS is terminated in front of nginx, so the redirect is left to that layer.
    SECURE_HSTS_SECONDS = int(env("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    X_FRAME_OPTIONS = "DENY"

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "django.contrib.postgres",
    "rest_framework", "corsheaders", "django_filters",
    "accounts", "catalog", "circulation", "notifications",
]
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if not DEBUG:  # static files are only collected in the production image
    MIDDLEWARE.insert(2, "whitenoise.middleware.WhiteNoiseMiddleware")
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": env("POSTGRES_DB", "lms"), "USER": env("POSTGRES_USER", "lms"),
    "PASSWORD": env("POSTGRES_PASSWORD", "lms"),
    "HOST": env("POSTGRES_HOST", "postgres"), "PORT": "5432",
}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
if not DEBUG:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }

# One JSON object per line on stdout: easy for any log shipper to parse.
LOGGING = {
    "version": 1, "disable_existing_loggers": False,
    "formatters": {"json": {"()": "config.logging.JsonFormatter"}, "plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain" if DEBUG else "json"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
    "loggers": {"django.server": {"level": "WARNING"}},
}

if env("SENTRY_DSN"):
    import sentry_sdk
    sentry_sdk.init(dsn=env("SENTRY_DSN"), environment=env("SENTRY_ENVIRONMENT", "production"),
                    traces_sample_rate=float(env("SENTRY_TRACES_SAMPLE_RATE", "0")), send_default_pii=False)

REDIS_URL = env("REDIS_URL", "redis://redis:6379/0")
CACHES = {"default": {
    "BACKEND": "django_redis.cache.RedisCache",
    "LOCATION": REDIS_URL,
    "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
}}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.KeycloakJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_RATES": {"auth": "20/min", "search": "120/min"},
    "NUM_PROXIES": int(env("NUM_PROXIES", "1")),
}
CORS_ALLOWED_ORIGINS = [o.strip() for o in env("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

FRONTEND_URL = env("FRONTEND_URL", "http://localhost:5173")
REFRESH_COOKIE_NAME = "lms_refresh"
PASSWORD_RESET_TTL_MINUTES = 60

# Keycloak
KEYCLOAK_URL = env("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_PUBLIC_URL = env("KEYCLOAK_PUBLIC_URL", "http://localhost:8080")
KEYCLOAK_REALM = env("KEYCLOAK_REALM", "lms")
KEYCLOAK_AUDIENCE = env("KEYCLOAK_AUDIENCE", "lms-backend")
# Set to the exact `iss` your tokens carry (e.g. https://id.example.org/realms/lms) to enforce the issuer check.
KEYCLOAK_ISSUER = env("KEYCLOAK_ISSUER", "")
KEYCLOAK_ADMIN_CLIENT_ID = env("KEYCLOAK_ADMIN_CLIENT_ID", "lms-backend")
KEYCLOAK_ADMIN_CLIENT_SECRET = env("KEYCLOAK_ADMIN_CLIENT_SECRET", "lms-backend-secret")

# Email
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST", "mailpit")
EMAIL_PORT = int(env("EMAIL_PORT", "1025"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env("EMAIL_USE_TLS", "0") == "1"
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "library@ichangunarayan.local")

# Library rules
LOAN_PERIOD_DAYS = int(env("LOAN_PERIOD_DAYS", "14"))
FINE_PER_DAY = Decimal(env("FINE_PER_DAY", "0.50"))
MAX_FINE_PER_LOAN = Decimal(env("MAX_FINE_PER_LOAN", "25.00"))
MAX_FINE_BEFORE_BLOCK = Decimal(env("MAX_FINE_BEFORE_BLOCK", "10.00"))
SEARCH_CACHE_TTL = 600
MAX_RENEWALS = int(env("MAX_RENEWALS", "2"))
RENEWAL_DAYS = int(env("RENEWAL_DAYS", "14"))
RESERVATION_HOLD_DAYS = int(env("RESERVATION_HOLD_DAYS", "3"))
MAX_ACTIVE_RESERVATIONS = int(env("MAX_ACTIVE_RESERVATIONS", "3"))

# Celery
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_IGNORE_RESULT = True
CELERY_BEAT_SCHEDULE = {
    "due-reminders": {"task": "circulation.tasks.send_due_reminders", "schedule": crontab(hour=8, minute=0)},
    "overdue-fines": {"task": "circulation.tasks.mark_overdue_and_assess_fines", "schedule": crontab(hour=0, minute=0)},
    "expire-reservations": {"task": "circulation.tasks.expire_reservations", "schedule": crontab(hour=0, minute=5)},
}
