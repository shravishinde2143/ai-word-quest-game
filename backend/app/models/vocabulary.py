from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum as SAEnum, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base
from app.models.enums import Difficulty


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Vocabulary(Base):
    """Approved AI/tech terms. Only rows with approved=True may be guesses or answers."""

    __tablename__ = "vocabulary"
    __table_args__ = (
        CheckConstraint("word_length BETWEEN 2 AND 20", name="ck_vocabulary_word_length"),
        Index("ix_vocabulary_lookup", "word_length", "difficulty", "approved"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    word: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    word_length: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    difficulty: Mapped[Difficulty] = mapped_column(
        SAEnum(Difficulty, native_enum=False, length=20,
               values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    hint: Mapped[str] = mapped_column(Text, nullable=False)
    example_sentence: Mapped[str] = mapped_column(Text, nullable=False)
    approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Vocabulary {self.word} ({self.difficulty.value}, {self.word_length})>"
