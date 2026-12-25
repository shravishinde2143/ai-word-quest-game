import logging

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models import Category, Difficulty, Vocabulary
from app.schemas.common import GameConfigResponse, HealthResponse

router = APIRouter(tags=["system"])
logger = logging.getLogger("ai_word_quest")


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Liveness + readiness: checks the database and reports whether Gemini is configured
    (never the key itself)."""
    db_status, words = "ok", 0
    try:
        words = db.scalar(
            select(func.count()).select_from(Vocabulary).where(Vocabulary.approved.is_(True))
        ) or 0
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        db_status = "error"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        database=db_status,
        vocabulary_words=words,
        gemini_configured=settings.gemini_configured,
    )


@router.get("/config", response_model=GameConfigResponse)
def game_config(settings: Settings = Depends(get_settings)) -> GameConfigResponse:
    return GameConfigResponse(
        max_attempts=settings.max_attempts,
        supported_word_lengths=settings.supported_word_lengths,
        default_word_length=settings.default_word_length,
        difficulties=[d.value for d in Difficulty],
        categories=[c.value for c in Category],
        max_hints_per_game=settings.max_hints_per_game,
    )
