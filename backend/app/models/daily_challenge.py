from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum as SAEnum, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import Difficulty
from app.models.vocabulary import Vocabulary, utcnow


class DailyChallenge(Base):
    """One fixed answer per (UTC date, difficulty, word length) – identical for every player."""

    __tablename__ = "daily_challenges"
    __table_args__ = (
        UniqueConstraint("challenge_date", "difficulty", "word_length",
                         name="uq_daily_challenge_config"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    challenge_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    difficulty: Mapped[Difficulty] = mapped_column(
        SAEnum(Difficulty, native_enum=False, length=20,
               values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    word_length: Mapped[int] = mapped_column(Integer, nullable=False)
    vocabulary_word_id: Mapped[int] = mapped_column(
        ForeignKey("vocabulary.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    vocabulary_word: Mapped[Vocabulary] = relationship()
