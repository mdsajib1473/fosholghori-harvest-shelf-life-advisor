"""
Settings for the test suite: SQLite, blank API keys, high rate limit.

Use with: python manage.py test --settings=config.settings_test
"""

import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret-key")
# Placeholder so settings.py parses; DATABASES is replaced below.
os.environ.setdefault("DATABASE_URL", "sqlite:///unused.sqlite3")

from .settings import *  # noqa: E402,F401,F403
from .settings import BASE_DIR  # noqa: E402

DEBUG = False
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "test.sqlite3"}}

GROQ_API_KEY = ""
HF_TOKEN = ""
HF_SPACE_ID = ""
RATE_LIMIT_ADVICE_PER_HOUR = 100000

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Never reach Open-Meteo from tests: an unmocked call fails fast and falls back.
OPEN_METEO_FORECAST_URL = "http://127.0.0.1:9/forecast"
OPEN_METEO_ARCHIVE_URL = "http://127.0.0.1:9/archive"
OPEN_METEO_TIMEOUT = 0.5

# Never reach Groq or the Space from tests.
GROQ_URL = "http://127.0.0.1:9/groq"
EMBEDDER = "local"
