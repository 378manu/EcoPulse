from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent / ".env"


class Settings(BaseSettings):
    database_url: str
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    profile_encryption_key: str | None = None
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def _clean_gemini_key(cls, value: object) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


def load_settings(env_file: Path = ENV_FILE) -> Settings:
    """Load settings explicitly from an absolute ``.env`` file path."""
    return Settings(_env_file=env_file)


settings = load_settings()
