"""Application settings, loaded from environment variables and backend/.env."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    app_name: str = "AI WORD QUEST API"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_prefix: str = "/api"

    # Database
    database_url: str = "sqlite:///./ai_word_quest.db"
    seed_on_startup: bool = True

    # CORS – stored as a comma-separated string so it works cleanly from .env
    cors_origins: str = "http://localhost:8081,http://localhost:19006"

    # Gemini (server-side only, never sent to the client)
    gemini_api_key: str = Field(default="", repr=False)
    gemini_model: str = "gemini-3.5-flash-lite"

    # Gameplay
    max_attempts: int = Field(default=6, ge=1, le=10)
    min_word_length: int = Field(default=4, ge=2)
    max_word_length: int = Field(default=10, le=20)
    default_word_length: int = 5
    max_hints_per_game: int = Field(default=1, ge=0)
    gemini_timeout_seconds: float = Field(default=10.0, gt=0)

    # Rate limiting
    ai_rate_limit_per_minute: int = Field(default=10, ge=1)

    @field_validator("api_prefix")
    @classmethod
    def _normalise_prefix(cls, value: str) -> str:
        value = "/" + value.strip("/")
        return "" if value == "/" else value

    @model_validator(mode="after")
    def _check_lengths(self) -> "Settings":
        if self.min_word_length > self.max_word_length:
            raise ValueError("MIN_WORD_LENGTH must be <= MAX_WORD_LENGTH")
        if not self.min_word_length <= self.default_word_length <= self.max_word_length:
            raise ValueError("DEFAULT_WORD_LENGTH must lie between MIN and MAX word length")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def supported_word_lengths(self) -> list[int]:
        return list(range(self.min_word_length, self.max_word_length + 1))

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
