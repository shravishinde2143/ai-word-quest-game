import datetime as dt
from datetime import datetime

from sqlalchemy import (JSON, CheckConstraint, Date, DateTime, Enum as SAEnum, ForeignKey, Integer,
                        String, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.daily_challenge import DailyChallenge
from app.models.enums import Difficulty, GameMode, GameStatus
from app.models.vocabulary import Vocabulary, utcnow


def _enum(enum_cls):
    return SAEnum(enum_cls, native_enum=False, length=20,
                  values_callable=lambda e: [m.value for m in e])


class Game(Base):
    """A single puzzle session. The answer lives only here (via vocabulary_word_id) and
    is never serialised to the client while the game is in progress."""

    __tablename__ = "games"
    __table_args__ = (
        CheckConstraint("user_id IS NOT NULL OR anonymous_session_id IS NOT NULL",
                        name="ck_game_has_player"),
        # NULLs are distinct in SQLite and PostgreSQL, so these only bite for daily games:
        # a player can have at most one game per daily challenge.
        UniqueConstraint("user_id", "daily_challenge_id", name="uq_game_user_daily"),
        UniqueConstraint("anonymous_session_id", "daily_challenge_id", name="uq_game_anon_daily"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID4 string
    user_id: Mapped[str | None] = mapped_column(String(64), index=True)
    anonymous_session_id: Mapped[str | None] = mapped_column(String(64), index=True)

    game_mode: Mapped[GameMode] = mapped_column(_enum(GameMode), nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(_enum(Difficulty), nullable=False)
    word_length: Mapped[int] = mapped_column(Integer, nullable=False)

    vocabulary_word_id: Mapped[int] = mapped_column(
        ForeignKey("vocabulary.id", ondelete="RESTRICT"), nullable=False)
    daily_challenge_id: Mapped[int | None] = mapped_column(
        ForeignKey("daily_challenges.id", ondelete="SET NULL"))

    # List of {"guess": "TOKEN", "result": ["correct", "absent", ...]}
    guesses: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hints_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[GameStatus] = mapped_column(_enum(GameStatus), default=GameStatus.IN_PROGRESS,
                                               nullable=False, index=True)

    # UTC date the game began (DB column "date"; attribute renamed to avoid shadowing datetime.date)
    game_date: Mapped[dt.date] = mapped_column("date", Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    vocabulary_word: Mapped[Vocabulary] = relationship()
    daily_challenge: Mapped[DailyChallenge | None] = relationship()
    # String target: GameHint imports Vocabulary helpers, so avoid a circular import.
    hints: Mapped[list["GameHint"]] = relationship(  # noqa: F821
        "GameHint", order_by="GameHint.id", cascade="all, delete-orphan")
