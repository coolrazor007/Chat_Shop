from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict

try:
    from dotenv import load_dotenv  # type: ignore
except Exception:  # pragma: no cover
    load_dotenv = None  # type: ignore

class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False)

    app_env: str = Field(default="local", validation_alias=AliasChoices("APP_ENV"))
    log_level: str = Field(default="INFO", validation_alias=AliasChoices("LOG_LEVEL"))
    api_host: str = Field(default="127.0.0.1", validation_alias=AliasChoices("API_HOST"))
    api_port: int = Field(default=8000, validation_alias=AliasChoices("API_PORT"))
    db_url: Optional[str] = Field(default=None, validation_alias=AliasChoices("DB_URL"))
    openai_api_key: Optional[str] = Field(default=None, validation_alias=AliasChoices("OPENAI_API_KEY"))
    cors_origins_raw: Optional[str] = Field(default=None, validation_alias=AliasChoices("CORS_ORIGINS"))

    @property
    def cors_origins(self) -> List[str]:
        raw = self.cors_origins_raw
        if not raw:
            return []
        parts = [s.strip() for s in raw.split(",")]
        return [p for p in parts if p]


@lru_cache
def load_settings(env_file: Optional[str] = None) -> AppSettings:
    """
    Load settings with optional dotenv override.
    Pre-load env vars from the provided .env (or CWD '.env') with override=True
    so test-local .env can supersede process-level env populated by pytest-dotenv.
    """
    env_path = env_file or ".env"
    if load_dotenv is not None:
        try:
            load_dotenv(env_path, override=True)
        except Exception:
            # If dotenv fails, proceed with pydantic-settings sources
            pass
    return AppSettings(_env_file=env_path)


def get_settings() -> AppSettings:
    return load_settings()