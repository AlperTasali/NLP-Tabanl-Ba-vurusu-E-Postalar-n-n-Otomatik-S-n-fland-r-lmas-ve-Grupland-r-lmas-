"""
Django settings for RecruitFlow AI.

Backend:
- Django REST Framework
- JWT Authentication
- PostgreSQL (Neon)
- Custom User Model
- Companies
"""

from pathlib import Path
from datetime import timedelta
import os
import sys

from django.core.exceptions import ImproperlyConfigured


# --------------------------------------------------
# BASE DIRECTORY
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent


# --------------------------------------------------
# SECURITY
# --------------------------------------------------

_DEFAULT_SECRET_KEY = "django-insecure-development-only-change-before-deployment"

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    _DEFAULT_SECRET_KEY
)

if len(sys.argv) > 1 and sys.argv[1] in ("test", "runserver"):
    os.environ.setdefault("DJANGO_DEBUG", "True")

DEBUG = os.environ.get(
    "DJANGO_DEBUG", "False"
).lower() == "true"

if not DEBUG and (
    SECRET_KEY == _DEFAULT_SECRET_KEY
    or SECRET_KEY.startswith("django-insecure")
    or len(SECRET_KEY) < 32
):
    raise ImproperlyConfigured(
        "DJANGO_DEBUG=False iken DJANGO_SECRET_KEY zorunludur: en az 32 karakterli, "
        "django-insecure ile başlamayan güçlü bir anahtar kullanın."
    )

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS",
        "localhost,127.0.0.1,.app.github.dev"
    ).split(",")
    if host.strip()
]


# --------------------------------------------------
# INSTALLED APPLICATIONS
# --------------------------------------------------

INSTALLED_APPS = [
    # Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",

    # Project applications
    "accounts",
    "companies",
    "applications",
    "mailbox",
]


# --------------------------------------------------
# MIDDLEWARE
# --------------------------------------------------

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# --------------------------------------------------
# URL AND TEMPLATES
# --------------------------------------------------

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --------------------------------------------------
# DATABASE - POSTGRESQL / NEON
# --------------------------------------------------

if os.environ.get("POSTGRES_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "neondb"),
            "USER": os.environ.get("POSTGRES_USER", "neondb_owner"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", ""),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
            "OPTIONS": {
                # Neon gibi bulut Postgres'lerde DJANGO_DB_SSLMODE=require verin.
                "sslmode": os.environ.get("DJANGO_DB_SSLMODE", "prefer"),
            },
        }
    }
else:
    # Yerel geliştirme/test kolaylığı: POSTGRES_HOST tanımlı değilse sqlite.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# --------------------------------------------------
# CUSTOM USER MODEL
# --------------------------------------------------

AUTH_USER_MODEL = "accounts.User"


# --------------------------------------------------
# DJANGO REST FRAMEWORK
# --------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "accounts.authentication.CompanyActiveJWTAuthentication",
    ),

    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),

    "DEFAULT_PAGINATION_CLASS": (
        "rest_framework.pagination.PageNumberPagination"
    ),
    "PAGE_SIZE": 20,

    # Caddy tek ters proxy'dir: istemci IP'si X-Forwarded-For'un SON girişidir.
    # NUM_PROXIES=1 olmadan istemcinin uydurabileceği XFF öneki ayrı kota açardı.
    "NUM_PROXIES": 1,

    # Kampüs NAT'ı (eduroam vb.) onlarca öğrenciyi aynı dış IP'de toplar;
    # sergide 429 yememek için anonim limitler cömert tutulur.
    "DEFAULT_THROTTLE_RATES": {
        "discover": "120/min",
        "stand": "60/min",
        "auth_login": "10/min",
        "auth_register": "5/min",
        "auth_refresh": "30/min",
        "auth_password": "10/min",
    },
}


# --------------------------------------------------
# JWT AUTHENTICATION
# --------------------------------------------------

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),

    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),

    "ROTATE_REFRESH_TOKENS": True,

    "BLACKLIST_AFTER_ROTATION": True,

    "UPDATE_LAST_LOGIN": True,

    "AUTH_HEADER_TYPES": ("Bearer",),
}


# --------------------------------------------------
# PASSWORD VALIDATION
# --------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# --------------------------------------------------
# INTERNATIONALIZATION
# --------------------------------------------------

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# --------------------------------------------------
# STATIC FILES
# --------------------------------------------------

STATIC_URL = "static/"

# Kullanıcı yüklemeleri (CV ekleri vb.)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


# --------------------------------------------------
# EMAIL
# --------------------------------------------------

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
)


# --------------------------------------------------
# CORS - SvelteKit (web) + Capacitor (yerel origin)
# --------------------------------------------------

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8081",
    "http://127.0.0.1:8081",
    "https://localhost",  # Capacitor Android/iOS varsayılan origin'i
]

# Ek originler virgülle: DJANGO_CORS_ORIGINS="https://ornek.com"
_extra_origins = os.environ.get("DJANGO_CORS_ORIGINS", "")
if _extra_origins.strip():
    CORS_ALLOWED_ORIGINS += [
        origin.strip() for origin in _extra_origins.split(",") if origin.strip()
    ]


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {
            "format": "{asctime} [{levelname}] {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO"),
    },
    "loggers": {
        "mailbox": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "applications": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}