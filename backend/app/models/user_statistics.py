from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base
from app.models.vocabulary import utcnow


class UserStatistics(Base):
    """Aggregate stats for registered users (anonymous players keep stats in AsyncStorage)."""

    __tablename__ = "user_statistics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    games_played: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    games_won: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    games_lost: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    maximum_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    win_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # {"1": 0, "2": 3, ...}, {"beginner": {"played": 4, "won": 3}, ...}, {"5": {...}}
    guess_distribution: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    by_difficulty: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    by_word_length: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow,
                                                 onupdate=utcnow, nullable=False)
