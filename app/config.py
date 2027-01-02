"""
Centralized application configuration.

Everything that used to be scattered `os.getenv()` calls now lives here,
loaded once from environment variables (and a local .env file for
development). This makes it obvious what the app depends on and makes
each setting testable/overridable in one place.
"""
import os
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _get_list(name: str, default: List[str]) -> List[str]:
    val = os.getenv(name)
    if not val:
        return default
    return [item.strip() for item in val.split(",") if item.strip()]


class Settings:
    # --- Gemini / LLM extraction ---
    GOOGLE_API_KEY: Optional[str] = os.getenv("GOOGLE_API_KEY")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # --- CORS ---
    # Comma-separated list, e.g. "https://cpcl-portal.example.com,https://localhost:3000"
    # Defaults to a permissive-but-credential-safe local dev setup rather than "*".
    ALLOWED_ORIGINS: List[str] = _get_list(
        "ALLOWED_ORIGINS",
        ["http://localhost:3000", "http://localhost:8000", "http://127.0.0.1:8000"],
    )

    # --- API key protection ---
    # If set, every /verify/* and /mock-records/* request must send this value
    # in the `X-API-Key` header. Leave unset to keep the API open (e.g. for a
    # local demo) — the app will log a warning on startup if so.
    API_KEY: Optional[str] = os.getenv("API_KEY")
    REQUIRE_API_KEY: bool = _get_bool("REQUIRE_API_KEY", bool(os.getenv("API_KEY")))

    # --- Upload limits ---
    MAX_FILE_SIZE_MB: float = float(os.getenv("MAX_FILE_SIZE_MB", "10"))

    # --- Misc ---
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def max_file_size_bytes(self) -> int:
        return int(self.MAX_FILE_SIZE_MB * 1024 * 1024)

    def is_api_key_valid(self) -> bool:
        """Checks if GOOGLE_API_KEY looks like a real key (not empty/placeholder)."""
        key = self.GOOGLE_API_KEY
        if not key or "your-gemini-api-key" in key or len(key) < 10:
            return False
        return True


settings = Settings()
