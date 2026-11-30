"""Environment-backed application settings."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Validated settings needed to contact Gemini."""

    api_key: str = field(repr=False)
    model: str = "gemini-3.8-flash"
    timeout_seconds: float = 30.0
    max_retries: int = 2

    def __post_init__(self) -> None:
        """Validate configuration created by code as well as by the CLI."""
        if not 1 <= self.timeout_seconds <= 180 or not 0 <= self.max_retries <= 5:
            raise ValueError("Timeout must be 1–180 seconds and retries must be 0–5.")
        if not self.model.strip() or len(self.model.strip()) > 100:
            raise ValueError("GEMINI_MODEL must be between 1 and 100 characters.")

    @classmethod
    def from_env(cls, require_api_key: bool = True) -> "Settings":
        """Load settings without printing or logging credentials."""
        load_dotenv()
        api_key = os.getenv("GOOGLE_API_KEY", "").strip()
        if require_api_key and (
            not api_key or api_key == "replace_with_your_gemini_api_key"
        ):
            raise ValueError(
                "GOOGLE_API_KEY is missing. Copy .env.example to .env and add your key."
            )
        model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
        try:
            timeout = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))
            retries = int(os.getenv("GEMINI_MAX_RETRIES", "2"))
        except ValueError as exc:
            raise ValueError(
                "Timeout and retry settings must be valid numbers."
            ) from exc
        return cls(api_key, model, timeout, retries)
