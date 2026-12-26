"""Application configuration for CareerPilot AI."""

from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_dotenv_if_available() -> None:
    """Load variables from .env without requiring python-dotenv at runtime."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(env_path)
    except ImportError:
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


_load_dotenv_if_available()


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Base configuration shared across environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    FLASK_ENV = os.environ.get("FLASK_ENV", "development")

    # Session & Cookie Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(os.environ.get("SESSION_COOKIE_SECURE"), False)
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # CSRF Protection
    CSRF_ENABLED = True

    # Database Configuration ("mysql" or "sqlite")
    DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite").strip().lower()
    SQLITE_PATH = str(BASE_DIR / os.environ.get("SQLITE_PATH", "instance/careerpilot.db"))

    MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "careerpilot_ai")

    # Upload Configuration (5 MB max PDF)
    UPLOAD_FOLDER = str(BASE_DIR / os.environ.get("UPLOAD_FOLDER", "instance/uploads"))
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", str(5 * 1024 * 1024)))
    ALLOWED_EXTENSIONS = {"pdf"}

    # Configurable AI Provider
    AI_PROVIDER = os.environ.get("AI_PROVIDER", "auto").strip().lower()
    AI_API_KEY = (
        os.environ.get("AI_API_KEY")
        or os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    ).strip()
    AI_MODEL = os.environ.get("AI_MODEL", "").strip()
    AI_BASE_URL = os.environ.get("AI_BASE_URL", "").strip()


class TestingConfig(Config):
    """Isolated test configuration using a temporary SQLite database."""

    TESTING = True
    DB_ENGINE = "sqlite"
    SECRET_KEY = "test-secret-key-not-for-production"
    SESSION_COOKIE_SECURE = False
    AI_PROVIDER = "none"
    AI_API_KEY = ""
