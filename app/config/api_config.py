"""Environment-first LLM configuration for FlowGuard."""

import os
import math
import sys
from pathlib import Path
from urllib.parse import urlparse
from dataclasses import dataclass
from enum import Enum

try:
    from dotenv import load_dotenv
except ImportError:  # The application still works with ordinary environment variables.
    load_dotenv = None


class LLMProvider(str, Enum):
    OPENAI = "openai"
    GEMINI = "gemini"


@dataclass(frozen=True)
class APISettings:
    provider: LLMProvider
    api_key: str
    model: str
    base_url: str
    timeout_seconds: float = 30.0
    max_dimension: int = 1024
    jpeg_quality: int = 85
    max_image_size_mb: int = 4

    def __post_init__(self) -> None:
        if (
            not math.isfinite(self.timeout_seconds)
            or not 1 <= self.timeout_seconds <= 120
        ):
            raise ValueError("Timeout must be between 1 and 120 seconds.")
        if not self.model.strip():
            raise ValueError("Model must not be empty.")
        url = urlparse(self.base_url)
        if (
            url.scheme != "https"
            or not url.netloc
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise ValueError(
                "API base URL must be an HTTPS address without credentials or query parameters."
            )
        if (
            self.max_dimension < 1
            or not 1 <= self.jpeg_quality <= 95
            or self.max_image_size_mb < 1
        ):
            raise ValueError("Invalid image limits.")

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key.strip())

    @classmethod
    def from_env(cls) -> "APISettings":
        """Read configuration without ever writing credentials to disk."""
        if load_dotenv:
            directory = (
                Path(sys.executable).parent
                if getattr(sys, "frozen", False)
                else Path(__file__).resolve().parents[2]
            )
            load_dotenv(directory / ".env", override=False)
        try:
            provider = LLMProvider(
                os.getenv("FLOWGUARD_LLM_PROVIDER", "openai").lower()
            )
        except ValueError as exc:
            raise ValueError(
                "FLOWGUARD_LLM_PROVIDER must be 'openai' or 'gemini'."
            ) from exc

        if provider is LLMProvider.OPENAI:
            return cls(
                provider=provider,
                api_key=os.getenv("OPENAI_API_KEY", ""),
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                base_url=os.getenv(
                    "OPENAI_BASE_URL", "https://api.openai.com/v1"
                ).rstrip("/"),
                timeout_seconds=float(os.getenv("FLOWGUARD_LLM_TIMEOUT", "30")),
            )

        return cls(
            provider=provider,
            api_key=os.getenv("GEMINI_API_KEY", ""),
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            base_url="https://generativelanguage.googleapis.com",
            timeout_seconds=float(os.getenv("FLOWGUARD_LLM_TIMEOUT", "30")),
        )
