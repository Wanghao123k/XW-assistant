import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
REDIS_URL = os.getenv("REDIS_URL", "").strip()
APP_ORIGIN = os.getenv("APP_ORIGIN", "").strip().rstrip("/")
SESSION_COOKIE_SECURE = (
    os.getenv("SESSION_COOKIE_SECURE", "true").strip().lower() != "false"
)
SESSION_KEY_PREFIX = os.getenv("SESSION_KEY_PREFIX") or "xw-assistant:session:"
SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS") or "86400")
if SESSION_TTL_SECONDS <= 0:
    raise ValueError("SESSION_TTL_SECONDS 必须为正整数")
