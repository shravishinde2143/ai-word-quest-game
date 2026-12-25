from typing import Literal

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: object | None = None


class ErrorResponse(BaseModel):
    success: Literal[False] = False
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    app: str
    version: str
    environment: str
    database: Literal["ok", "error"]
    vocabulary_words: int
    gemini_configured: bool


class GameConfigResponse(BaseModel):
    """Public game configuration the frontend uses to build its selectors."""

    max_attempts: int
    supported_word_lengths: list[int]
    default_word_length: int
    difficulties: list[str]
    categories: list[str]
    max_hints_per_game: int
