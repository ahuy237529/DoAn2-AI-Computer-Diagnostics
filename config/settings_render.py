import os
from pathlib import Path

import dj_database_url

from .settings import *


# 1. Production
DEBUG = False

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
SECRET_KEY_FALLBACKS = []


# 2. Allowed hosts
RENDER_HOST = os.environ.get(
    "RENDER_EXTERNAL_HOSTNAME"
) or os.environ["DJANGO_ALLOWED_HOST"]

ALLOWED_HOSTS = [RENDER_HOST]

CSRF_TRUSTED_ORIGINS = [
    f"https://{RENDER_HOST}"
]


# 3. Database
DATABASES = {
    "default": dj_database_url.parse(
        os.environ["DATABASE_URL"],
        conn_max_age=60,
        conn_health_checks=True,
    )
}

if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
        raise RuntimeError("Render requires PostgreSQL")


# 4. WhiteNoise
MIDDLEWARE = list(MIDDLEWARE)

whitenoise_middleware = (
    "whitenoise.middleware.WhiteNoiseMiddleware"
)

if whitenoise_middleware not in MIDDLEWARE:
    index = MIDDLEWARE.index(
        "django.middleware.security.SecurityMiddleware"
    )
    MIDDLEWARE.insert(index + 1, whitenoise_middleware)


# 5. Static files
STATIC_URL = "/static/"

STATIC_ROOT = Path(BASE_DIR) / "staticfiles"

STORAGES = {
    **globals().get("STORAGES", {
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        }
    }),
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedStaticFilesStorage"
        ),
    },
}


# 6. HTTPS and security
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https"
    )

SECURE_SSL_REDIRECT = True

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = 3600

X_FRAME_OPTIONS = "DENY"

# 7. Online demo configuration

DOAN2_ONLINE_DEMO = True

DOAN2_LOCAL_DIAGNOSTICS_ENABLED = False

os.environ.setdefault("DOAN2_CHAT_MODE", "search")