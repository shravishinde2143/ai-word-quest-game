from datetime import datetime

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base
from app.models.enums import HintSource
from app.models.vocabulary import utcnow


class GameHint(Base):
    """A hint given during a game. Kept in its own table so databases created before hints
    existed gain it through create_all, with no migration of the games table."""

    __tablename__ = "game_hints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("games.id", ondelete="CASCADE"), index=True, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[HintSource] = mapped_column(
        SAEnum(HintSource, native_enum=False, length=20,
               values_callable=lambda e: [m.value for m in e]),
        nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow,
                                                 nullable=False)
