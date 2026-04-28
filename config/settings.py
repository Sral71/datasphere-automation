"""
Central configuration – loaded once from .env at import time.
All modules import from here instead of reading os.environ directly.
"""
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (two levels up from this file)
_root = Path(__file__).resolve().parent.parent
load_dotenv(_root / ".env")


def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(f"Required environment variable '{key}' is not set. Check your .env file.")
    return value


# ── Instance ──────────────────────────────────────────────────────────────────
BASE_URL: str = _require("DATASPHERE_BASE_URL").rstrip("/")
AUTH_URL: str = os.getenv("DATASPHERE_AUTH_URL", "").rstrip("/")
TOKEN_URL: str = _require("DATASPHERE_TOKEN_URL").rstrip("/")

# ── OAuth2 ────────────────────────────────────────────────────────────────────
CLIENT_ID: str = _require("DATASPHERE_CLIENT_ID")
CLIENT_SECRET: str = _require("DATASPHERE_CLIENT_SECRET")

# ── Defaults ──────────────────────────────────────────────────────────────────
DEFAULT_SPACE: str = os.getenv("DATASPHERE_DEFAULT_SPACE", "")

# ── HTTP ──────────────────────────────────────────────────────────────────────
REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))
MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
RETRY_BACKOFF: float = float(os.getenv("RETRY_BACKOFF_SECONDS", "2"))

PROXIES: dict = {}
if os.getenv("HTTP_PROXY"):
    PROXIES["http"] = os.environ["HTTP_PROXY"]
if os.getenv("HTTPS_PROXY"):
    PROXIES["https"] = os.environ["HTTPS_PROXY"]

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FILE: str = os.getenv("LOG_FILE", "")

def configure_logging() -> logging.Logger:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if LOG_FILE:
        Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(LOG_FILE))
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )
    return logging.getLogger("datasphere")
