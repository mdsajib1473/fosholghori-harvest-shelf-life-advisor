"""
Django settings for FosholGhori.

Every deploy specific value comes from environment variables. A local .env
file is read when present. See .env.example for the full list.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    """Read a boolean environment variable such as DEBUG=true."""
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    """Read a comma separated environment variable into a list."""
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


DEBUG = env_bool("DEBUG")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set when DEBUG is off.")
    SECRET_KEY = "insecure-local-development-key"

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
# Render sets this to the service hostname, so the first deploy works before
# ALLOWED_HOSTS is edited.
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
    CSRF_TRUSTED_ORIGINS.append(f"https://{os.environ['RENDER_EXTERNAL_HOSTNAME']}")

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "apps.common",
    "apps.lots",
    "apps.accounts",
    "apps.weather",
    "apps.knowledge",
    "apps.market",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.common.context_processors.language",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Neon Postgres. Neon requires TLS, so SSL is always on.
# DATABASE_URL is the pooled (PgBouncer, transaction mode) string, which does
# not support server-side cursors. build.sh points migrations at
# DATABASE_URL_UNPOOLED instead.
DATABASES = {
    "default": dj_database_url.config(conn_max_age=60, conn_health_checks=True, ssl_require=True),
}
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "fg_cache",
    },
    # Failed login counters in their own table, so a flood of new usernames can
    # neither cull a lock (the default keeps 300 entries) nor push out cached answers.
    "throttle": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "fg_throttle",
        "OPTIONS": {"MAX_ENTRIES": 50000},
    },
}

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Django's own translation is used only by the admin. The public interface
# uses the dictionary in apps/common/i18n.py.
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Dhaka"
USE_I18N = True
USE_TZ = True

# Interface language cookie for the dictionary based i18n.
FG_LANG_COOKIE = "fg_lang"
FG_DEFAULT_LANG = "bn"

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Production hardening. Render terminates TLS at its proxy.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    # /healthz/ must answer UptimeRobot over plain HTTP checks too.
    SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # One year. Not for subdomains and not preloaded: the onrender.com parent
    # domain belongs to Render (check --deploy warnings W005 and W021 are expected).
    SECURE_HSTS_SECONDS = 31536000
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"

# External services, used from later phases. Read here so tests can blank them.
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
HF_TOKEN = os.environ.get("HF_TOKEN", "")
HF_SPACE_ID = os.environ.get("HF_SPACE_ID", "")
PROVIDER_ORDER = env_list("PROVIDER_ORDER", "groq,space")
DEMO_MODE = env_bool("DEMO_MODE")
RATE_LIMIT_ADVICE_PER_HOUR = int(os.environ.get("RATE_LIMIT_ADVICE_PER_HOUR", "20"))
# Failed logins per username (site and admin) before that username is refused
# for the rest of the window, counted in the shared cache table.
LOGIN_FAILURE_LIMIT = int(os.environ.get("LOGIN_FAILURE_LIMIT", "10"))
LOGIN_FAILURE_WINDOW_MINUTES = int(os.environ.get("LOGIN_FAILURE_WINDOW_MINUTES", "15"))
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_TIMEOUT = float(os.environ.get("GROQ_TIMEOUT", "20"))
GROQ_MAX_TOKENS = 1024
# Smaller, faster Groq model used only to translate Bangla questions for retrieval.
GROQ_TRANSLATE_MODEL = os.environ.get("GROQ_TRANSLATE_MODEL", "openai/gpt-oss-20b")
# On HTTP 429, wait Retry-After (default 2 s) and retry once, but only if the wait is at most this long.
GROQ_RETRY_MAX_WAIT = 20.0
# Each passage sent to a model is cut to about this many characters at a sentence boundary.
PROMPT_PASSAGE_CHARS = 1500
SPACE_TIMEOUT = float(os.environ.get("SPACE_TIMEOUT", "90"))
# "space" embeds queries through the Space /embed endpoint (production);
# "local" uses sentence-transformers on this machine (development, ingest).
EMBEDDER = os.environ.get("EMBEDDER", "space" if HF_SPACE_ID else "local")
QUESTION_MAX_CHARS = 500
ADVICE_CACHE_TTL = 7 * 24 * 60 * 60
TRANSLATION_CACHE_TTL = 30 * 24 * 60 * 60
RETRIEVAL_THRESHOLD = float(os.environ.get("RETRIEVAL_THRESHOLD", "0.855"))

# Shelf life engine. Storage offsets (C added to air temperature) are design
# assumptions, not sourced values, and the interface labels them as such.
STORAGE_CONDITION_OFFSETS = {"shade": 0.0, "open_sun": 5.0, "closed_vehicle": 8.0}
# Risk bands on the pessimistic fraction of life used: design choices.
RISK_TIGHT_FROM = 0.6
RISK_UNSAFE_ABOVE = 0.9
QUICK_MAX_HOURS_SINCE_HARVEST = 72
# Lot and rescue plan input bounds.
LOT_MAX_QUANTITY_KG = 50000
LOT_MAX_HOURS_SINCE_HARVEST = 72
PRICE_PER_KG_MIN = 1
PRICE_PER_KG_MAX = 1000
OPTION_COST_MAX = 200000
OPTION_MAX_HOURS = 72
# Prefilled rescue plan values, always labelled "sample" in the interface.
SAMPLE_SALE_OPTIONS = {
    "now": {"price_per_kg": 18, "transport_cost": 0, "other_cost": 0, "hours": 0, "condition": "shade"},
    "market": {"price_per_kg": 26, "transport_cost": 1200, "other_cost": 200, "hours": 3, "condition": "closed_vehicle"},
    "hold": {"price_per_kg": 22, "transport_cost": 0, "other_cost": 0, "hours": 12, "condition": "shade"},
}
# Crop slug to an i18n key shown as a caution with that crop's estimate.
CROP_RESULT_NOTES = {"cabbage": "note_cabbage"}

# Weather (Open-Meteo, no key). Free use is non commercial and needs attribution.
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
OPEN_METEO_TIMEOUT = float(os.environ.get("OPEN_METEO_TIMEOUT", "8"))
WEATHER_CACHE_TTL = 60 * 60
WEATHER_PAST_DAYS = 3
WEATHER_FORECAST_DAYS = 7
SEASONAL_TABLE_PATH = BASE_DIR / "data" / "seasonal_temperature.json"

# Source links shown on pages (footer, stats, method note).
SOURCE_LINKS = {
    "fao_151": "https://www.fao.org/4/y4893e/y4893e06.htm",
    "fao_152": "https://www.fao.org/4/y5431e/y5431e04.htm",
    "loss_tbs": "https://www.tbsnews.net/bangladesh/bangladesh-wastes-34-food-annually-experts-1249056",
    "loss_bau_fe": "https://today.thefinancialexpress.com.bd/print/post-harvest-wastage-costs-country-tk-3442b-a-year",
    "loss_bau_ds": "https://online91.thedailystar.net/news-detail-205621",
    "districts": "https://en.wikipedia.org/wiki/Districts_of_Bangladesh",
    "openmeteo": "https://open-meteo.com/",
    "openmeteo_licence": "https://open-meteo.com/en/licence",
}

# Home page photos are served from here when set, for example
# https://cdn.jsdelivr.net/gh/OWNER/REPO@COMMIT/static/img/home (no trailing slash).
# Empty: served by WhiteNoise. Each image falls back to the local copy if the CDN fails.
HOME_MEDIA_CDN = os.environ.get("HOME_MEDIA_CDN", "").rstrip("/")
# Crop photos (static/img/crops) work the same way, for example
# https://cdn.jsdelivr.net/gh/OWNER/REPO@COMMIT/static/img/crops (no trailing slash).
CROP_MEDIA_CDN = os.environ.get("CROP_MEDIA_CDN", "").rstrip("/")

# Knowledge: ingestion and retrieval (ARCHITECTURE section 7).
SOURCES_CSV = BASE_DIR / "data" / "sources.csv"
SOURCES_DIR = BASE_DIR / "data" / "sources"
EVAL_QUESTIONS_CSV = BASE_DIR / "data" / "eval" / "questions.csv"
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
CHUNK_WORDS = 350
CHUNK_OVERLAP_WORDS = 60
RETRIEVAL_TOP_K = 4
# Every source is displayed as a snippet of at most this many characters (rule 15).
SNIPPET_CHARS = 300
# Sources with this licence note: full text is stored for retrieval and the model,
# but the model must paraphrase them, quoting no more than PARAPHRASE_MAX_QUOTE_WORDS.
PARAPHRASE_ONLY_LICENCE_NOTE = "licence not stated; short cited snippets with link to original only"
PARAPHRASE_MAX_QUOTE_WORDS = 25
# Chemical filter: sentences naming a chemical treatment are removed; a chunk is
# dropped when they were more than this share of its words, or it falls below
# CHUNK_MIN_WORDS after removal.
CHEMICAL_MAX_SHARE = 0.3
CHUNK_MIN_WORDS = 60
# Crop keys (matching Crop names in lower case) and the words that tag a chunk.
# Mango is tagged only so mango-only passages are kept out of other crops' results.
CROP_KEYWORDS = {
    "tomato": ["tomato", "tomatoes", "টমেটো"],
    "brinjal": ["brinjal", "eggplant", "aubergine", "বেগুন"],
    "cauliflower": ["cauliflower", "ফুলকপি"],
    "cabbage": ["cabbage", "বাঁধাকপি"],
    "banana": ["banana", "bananas", "plantain", "কলা"],
    "papaya": ["papaya", "papayas", "pawpaw", "পেঁপে"],
    "mango": ["mango", "mangoes", "আম"],
}
# Topics in English and Bangla. Used to tag chunks and, in the lexical
# fallback, to turn a Bangla question into English search words.
TOPIC_KEYWORDS = {
    "harvest": ["harvest", "harvesting", "maturity", "mature", "picking", "ফসল তোলা", "সংগ্রহ", "পরিপক্ব"],
    "handling": ["handling", "bruise", "bruising", "damage", "injury", "drop", "নাড়াচাড়া", "আঘাত", "থেঁতলে"],
    "cooling": ["cooling", "precooling", "pre-cooling", "cool", "shade", "evaporative", "ঠান্ডা", "ছায়া"],
    "storage": ["storage", "store", "stored", "shelf life", "keeping quality", "সংরক্ষণ", "রাখা", "রাখব", "রাখবো", "রাখতে"],
    "temperature": ["temperature", "heat", "hot", "chilling", "তাপমাত্রা", "গরম", "রোদ"],
    "packaging": ["packaging", "package", "crate", "crates", "carton", "box", "sack", "basket", "প্যাকেট", "ঝুড়ি", "বস্তা", "ক্রেট"],
    "transport": ["transport", "transportation", "vehicle", "truck", "loading", "market", "পরিবহন", "গাড়ি", "বাজার"],
    "ripening": ["ripening", "ripen", "ripe", "ethylene", "পাকা", "পাকানো", "পাকে"],
    "hygiene": ["wash", "washing", "clean", "hygiene", "sanitation", "ধোয়া", "পরিষ্কার"],
    "sorting": ["sort", "sorting", "grade", "grading", "cull", "বাছাই"],
    "humidity": ["humidity", "moisture", "water loss", "shrivel", "wilting", "আর্দ্রতা", "শুকিয়ে"],
    "processing": ["drying", "dried", "pickle", "jam", "processing", "শুকানো", "আচার"],
}
# A chunk mentioning any of these is about chemical treatment and is not ingested (rule 18).
CHEMICAL_EXCLUDE_KEYWORDS = [
    "fungicide", "fungicides", "pesticide", "pesticides", "insecticide", "insecticides",
    "chlorine", "hypochlorite", "bleach", "ppm", "carbide", "ethephon", "ethrel",
    "benomyl", "thiabendazole", "imazalil", "carbendazim", "prochloraz", "sulphur dioxide",
    "sulfur dioxide", "fumigat", "formalin", "formaldehyde", "1-mcp", "methylcyclopropene",
    "calcium", "cca", "sanitiz", "sanitis", "disinfect", "permanganate", "kmno4", "peroxide",
    "sodium", "potassium", "salicylic", "chitosan", "gibberellic", "ga3", "alum", "acid",
    "preservative", "sorbate", "benzoate", "metabisulphite", "metabisulfite", "sulphite", "sulfite",
    "chemical", "chemicals",
    "কীটনাশক", "ছত্রাকনাশক", "কার্বাইড", "ফরমালিন", "রাসায়নিক",
]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}

JAZZMIN_SETTINGS = {
    "site_title": "FosholGhori Admin",
    "site_header": "FosholGhori",
    "site_brand": "FosholGhori",
    "site_logo": "img/logo-80.png",
    "site_logo_classes": "",
    "login_logo": "img/logo-80.png",
    "site_icon": "img/icon-192.png",
    "welcome_sign": "FosholGhori owner admin",
    "copyright": "FosholGhori",
    "search_model": ["lots.Lot", "market.BuyRequest", "accounts.User"],
    "topmenu_links": [
        {"name": "View site", "url": "home"},
        {"name": "Buyer board", "url": "market_board"},
    ],
    "order_with_respect_to": [
        "lots",
        "lots.Lot",
        "market",
        "knowledge",
        "knowledge.AdviceLog",
        "knowledge.SourceDocument",
        "accounts",
        "lots.Crop",
        "lots.District",
        "auth",
    ],
    "icons": {
        "accounts.User": "fas fa-user",
        "auth.Group": "fas fa-users",
        "lots.District": "fas fa-map-marker-alt",
        "lots.Crop": "fas fa-seedling",
        "lots.Lot": "fas fa-boxes",
        "market.BuyRequest": "fas fa-handshake",
        "knowledge.SourceDocument": "fas fa-book",
        "knowledge.AdviceLog": "fas fa-comments",
    },
    "default_icon_parents": "fas fa-folder",
    "default_icon_children": "fas fa-circle",
    "related_modal_active": False,
    "changeform_format": "horizontal_tabs",
}
JAZZMIN_UI_TWEAKS = {
    "theme": "flatly",
    "navbar": "navbar-white navbar-light",
    "sidebar": "sidebar-dark-success",
    "accent": "accent-success",
}
