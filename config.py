
import logging
import os
import secrets
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
logger = logging.getLogger("talenthub")

def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}

def _build_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    password = os.getenv("DB_PASSWORD")
    if not password:
        raise RuntimeError(
            "Database is not configured. Copy .env.example to .env and set "
            "DB_PASSWORD (or set DATABASE_URL)."
        )
    user = quote_plus(os.getenv("DB_USER", "job"))
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    name = os.getenv("DB_NAME", "jobportal")
    return f"mysql+mysqlconnector://{user}:{quote_plus(password)}@{host}:{port}/{name}"

DATABASE_URL = _build_database_url()
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_urlsafe(48)
    logger.warning(
        "SECRET_KEY is not set - using a random one. Everyone will be logged "
        "out on every restart. Set SECRET_KEY in .env (see .env.example)."
    )
SESSION_HTTPS_ONLY = _env_bool("SESSION_HTTPS_ONLY", False)
SESSION_MAX_AGE = int(os.getenv("SESSION_MAX_AGE", str(7 * 24 * 3600)))
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER or "no-reply@talenthub.local")

AUTO_CREATE_TABLES = _env_bool("AUTO_CREATE_TABLES", True)
