# config/settings.py

import os
from dotenv import load_dotenv


APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(APP_ROOT)

load_dotenv(os.path.join(APP_ROOT, '.env'))


def _parse_origins(raw_value):
    if not raw_value:
        return ['http://localhost:5173', 'http://127.0.0.1:5173']
    return [origin.strip() for origin in raw_value.split(',') if origin.strip()]


def _parse_csv(raw_value):
    if not raw_value:
        return []
    return [item.strip() for item in raw_value.split(',') if item.strip()]


def _merge_api_keys(primary_key, extra_keys):
    merged = []
    for candidate in [primary_key, *(extra_keys or [])]:
        value = str(candidate or '').strip()
        if not value or value in merged:
            continue
        merged.append(value)
    return merged


def _parse_bool(raw_value, default=False):
    if raw_value is None:
        return default
    return str(raw_value).strip().lower() == 'true'


class Config:
    """Base configuration."""

    APP_ROOT = APP_ROOT
    REPO_ROOT = REPO_ROOT
    PROJECTS_ROOT = os.getenv('PROJECTS_ROOT', os.path.join(APP_ROOT, 'Projects'))
    STUBS_ROOT = os.getenv('STUBS_ROOT', os.path.join(APP_ROOT, 'stubs'))

    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'change-me-in-env')
    DATABASE_URL = os.getenv(
        'DATABASE_URL',
        'sqlite:///nocode_engine.db',
    )

    SESSION_TYPE = 'cachelib'
    SESSION_FILE_DIR = os.getenv('SESSION_FILE_DIR', os.path.join(APP_ROOT, '.flask_sessions'))
    SESSION_FILE_THRESHOLD = int(os.getenv('SESSION_FILE_THRESHOLD', '500'))
    SESSION_FILE_MODE = int(os.getenv('SESSION_FILE_MODE', '384'))
    SESSION_PERMANENT = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'false').lower() == 'true'

    FRONTEND_ORIGINS = _parse_origins(os.getenv('FRONTEND_ORIGINS'))

    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    GEMINI_API_KEYS = _merge_api_keys(
        os.getenv('GEMINI_API_KEY', ''),
        _parse_csv(os.getenv('GEMINI_API_KEYS', '')),
    )
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')
    GEMINI_FALLBACK_MODELS = _parse_csv(os.getenv('GEMINI_FALLBACK_MODELS', 'gemini-2.5-flash'))
    GEMINI_AUTO_GENERATE = _parse_bool(os.getenv('GEMINI_AUTO_GENERATE'), default=False)
    GEMINI_REVIEW_GENERATION = _parse_bool(os.getenv('GEMINI_REVIEW_GENERATION'), default=True)
    GEMINI_REVIEW_MODEL = os.getenv('GEMINI_REVIEW_MODEL', '').strip()
    GEMINI_MAX_FILES = int(os.getenv('GEMINI_MAX_FILES', '64'))
    GEMINI_MAX_FILE_BYTES = int(os.getenv('GEMINI_MAX_FILE_BYTES', '120000'))
    GEMINI_USAGE_DASHBOARD_KEY = os.getenv('GEMINI_USAGE_DASHBOARD_KEY', 'gemini-usage-dashboard')


class DevelopmentConfig(Config):
    DEBUG = True
    ENV = 'development'


class ProductionConfig(Config):
    DEBUG = False
    ENV = 'production'


flask_env = os.getenv('FLASK_ENV', 'development')

if flask_env == 'production':
    active_config = ProductionConfig()
else:
    active_config = DevelopmentConfig()
